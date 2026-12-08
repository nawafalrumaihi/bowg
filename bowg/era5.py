"""ERA5 2 m temperature at a single 0.25° grid point, cached one file per summer.

Two download routes give identical values (checked 2026-12-08: max difference
0.001 K over 22,080 hours):

* ``source="cds"``: ECMWF's ERA5 time-series dataset on the Climate Data Store.
  A decade for one point in ~25 s. Needs a free CDS account (key in
  ``~/.cdsapirc``) and the ``cdsapi`` package (``pip install bowg[cds]``).
* ``source="arco"``: Google's public ARCO-ERA5 Zarr store, no account. Stored one
  hour per chunk over the whole globe, so a point series downloads the planet for
  every hour (~2.5 min and several GB per summer).

Cache files are NetCDF DataArrays named ``t2m_era5_K`` with a ``time`` dimension,
named ``era5_cell_<LAT>N_<LON>E_jja_<YEAR>.nc``.
"""

from __future__ import annotations

import pathlib
import tempfile
import time
import zipfile
from collections.abc import Iterable

import numpy as np
import pandas as pd
import xarray as xr

from bowg._cache import default_cache

ARCO_URL = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
CDS_DATASET = "reanalysis-era5-single-levels-timeseries"
GRID = 0.25
SEASON_MONTHS = (6, 7, 8)   # June-August: every BOWG result so far is summer-only


def nearest_cell(lat: float, lon: float) -> tuple[float, float]:
    """The ERA5 0.25° grid point nearest to (lat, lon), longitude in -180..180."""
    return (float(np.round(lat / GRID) * GRID), float(np.round(lon / GRID) * GRID))


def cache_path(year: int, lat: float, lon: float,
               cache: pathlib.Path | None = None) -> pathlib.Path:
    cache = default_cache() if cache is None else pathlib.Path(cache)
    return cache / f"era5_cell_{lat:.2f}N_{lon:.2f}E_jja_{year}.nc"


def _write(s: xr.DataArray, out: pathlib.Path) -> None:
    part = out.with_suffix(".part")          # write-then-rename: no half files
    s.to_netcdf(part)
    part.rename(out)


def _check_cell(lat: float, lon: float) -> None:
    if nearest_cell(lat, lon) != (lat, lon):
        raise ValueError(f"{lat}/{lon} is not a 0.25° grid point; use nearest_cell()")


def pull(lat: float, lon: float, years: Iterable[int], source: str = "cds",
         cache: pathlib.Path | None = None, verbose: bool = True) -> list[pathlib.Path]:
    """Download June-August hourly 2 m temperature at a grid point into the cache.

    Summers already cached are skipped, so an interrupted pull resumes.
    """
    _check_cell(lat, lon)
    cache = default_cache() if cache is None else pathlib.Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    years = sorted(set(years))
    todo = [y for y in years if not cache_path(y, lat, lon, cache).exists()]
    if todo and source == "cds":
        _pull_cds(lat, lon, todo, cache, verbose)
    elif todo and source == "arco":
        _pull_arco(lat, lon, todo, cache, verbose)
    elif todo:
        raise ValueError(f"unknown source {source!r}: use 'cds' or 'arco'")
    return [cache_path(y, lat, lon, cache) for y in years]


def _pull_cds(lat, lon, years, cache, verbose) -> None:
    import cdsapi   # optional dependency: pip install bowg[cds]

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        cdsapi.Client(quiet=not verbose, progress=verbose).retrieve(CDS_DATASET, {
            "variable": ["2m_temperature"],
            "location": {"latitude": lat, "longitude": lon},
            "date": [f"{min(years)}-06-01/{max(years)}-08-31"],
            "data_format": "netcdf",
        }, str(tmp / "out.zip"))
        with zipfile.ZipFile(tmp / "out.zip") as z:
            z.extractall(tmp)
        v = xr.open_dataset(next(tmp.glob("*.nc")))["t2m"].squeeze(drop=True).load()
        got = (float(v["latitude"]), float(v["longitude"]))
        if abs(got[0] - lat) > 1e-6 or abs(got[1] - lon) > 1e-6:
            raise RuntimeError(f"CDS returned grid point {got}, asked for {(lat, lon)}")
        v = v.drop_vars(["latitude", "longitude"], errors="ignore").rename(
            {"valid_time": "time"}).rename("t2m_era5_K")
        t = pd.to_datetime(v["time"].values)
        for y in years:
            s = v.sel(time=(t.year == y) & t.month.isin(SEASON_MONTHS))
            _write(s, cache_path(y, lat, lon, cache))
            if verbose:
                print(f"JJA {y}: {s.size} hrs -> {cache_path(y, lat, lon, cache)}", flush=True)


def _pull_arco(lat, lon, years, cache, verbose) -> None:
    ds = xr.open_zarr(ARCO_URL, storage_options={"token": "anon"}, chunks=None)
    pt = ds["2m_temperature"].sel(latitude=lat, longitude=lon % 360, method="nearest")
    for y in years:
        t0 = time.time()
        s = pt.sel(time=slice(f"{y}-06-01", f"{y}-08-31")).load().rename("t2m_era5_K")
        _write(s, cache_path(y, lat, lon, cache))
        if verbose:
            print(f"JJA {y}: {s.size} hrs in {time.time() - t0:.0f}s "
                  f"-> {cache_path(y, lat, lon, cache)}", flush=True)


def load(lat: float, lon: float, years: Iterable[int],
         cache: pathlib.Path | None = None) -> pd.Series:
    """Cached ERA5 2 m temperature at a grid point, °C, indexed by UTC time."""
    _check_cell(lat, lon)
    parts = [xr.open_dataarray(cache_path(y, lat, lon, cache)).load() for y in sorted(years)]
    a = xr.concat(parts, dim="time")
    return pd.Series(a.values - 273.15, index=pd.to_datetime(a["time"].values, utc=True),
                     name="era5_C")


def land_share(lat: float, lon: float) -> float:
    """ERA5's land-sea mask (0-1) at the grid point nearest (lat, lon), from ARCO.

    ECMWF's model treats a grid box with a value of 0.5 or less as water. Near
    0.5 the 0.25° value may not match what the model ran on its native ~31 km
    grid (E29): treat 0.4-0.6 as uncertain.
    """
    clat, clon = nearest_cell(lat, lon)
    ds = xr.open_zarr(ARCO_URL, storage_options={"token": "anon"}, chunks=None)
    lsm = ds["land_sea_mask"].sel(time="2023-07-01T00")
    return float(lsm.sel(latitude=clat, longitude=clon % 360).load())
