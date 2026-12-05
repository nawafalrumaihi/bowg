"""One-time: cache ARCO-ERA5 2m temperature at OBBI's cell, one file per JJA summer.

ARCO's chunk-1 store is slow for long point series (E03 caveat; ~3-5 min per
summer) but reliable eager. Each summer is cached to its own NetCDF, so an
interrupted pull resumes where it stopped. The API serves single-time queries
from ARCO directly (cheap), so this slow path is training-only. Output is
gitignored (*.nc).

Run:  .venv/bin/python phase1/_pull_training_era5.py [FIRST_YEAR LAST_YEAR [LAT LON]]
      (default 2016 2025 at OBBI's cell; other cells are for E14 transfer tests;
      LAT/LON must be an exact 0.25 deg grid point)
"""

import sys
import time
import pathlib
import xarray as xr

ARCO_URL = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
# OBBI's OWN cell. OBBI (26.27N, 50.63E) snaps to 26.25/50.75 -- it sits just past
# the 50.625 cell edge. Until 2026-12-03 this was 26.0/50.5, a cell that does not
# contain the station (the domain bug; see DECISIONS 2026-12-03).
LAT, LON = 26.25, 50.75
CACHE = pathlib.Path("phase1/cache")


def cache_path(year: int, lat: float = LAT, lon: float = LON) -> pathlib.Path:
    return CACHE / f"era5_cell_{lat:.2f}N_{lon:.2f}E_jja_{year}.nc"


def main() -> None:
    first, last = (int(a) for a in sys.argv[1:3]) if len(sys.argv) >= 3 else (2016, 2025)
    lat, lon = (float(a) for a in sys.argv[3:5]) if len(sys.argv) >= 5 else (LAT, LON)
    CACHE.mkdir(parents=True, exist_ok=True)
    ds = xr.open_zarr(ARCO_URL, storage_options={"token": "anon"}, chunks=None)
    pt = ds["2m_temperature"].sel(latitude=lat, longitude=lon, method="nearest")
    for yr in range(first, last + 1):
        out = cache_path(yr, lat, lon)
        if out.exists():
            print(f"JJA {yr}: cached, skip", flush=True)
            continue
        t0 = time.time()
        s = pt.sel(time=slice(f"{yr}-06-01", f"{yr}-08-31")).load().rename("t2m_era5_K")
        tmp = out.with_suffix(".part")      # write-then-rename: no half files
        s.to_netcdf(tmp)
        tmp.rename(out)
        print(f"JJA {yr}: {s.size} hrs in {time.time()-t0:.0f}s -> {out}", flush=True)


if __name__ == "__main__":
    main()
