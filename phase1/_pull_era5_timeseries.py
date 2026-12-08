"""Cache ERA5 2 m temperature at one grid point from ECMWF's time-series dataset.

Fast alternative to `_pull_training_era5.py` (DECISIONS 2026-12-08). ARCO-ERA5 is
chunked one hour per chunk over the whole globe, so a point series downloads the
planet for every hour (~2.5 min and several GB per summer). The CDS dataset
`reanalysis-era5-single-levels-timeseries` is chunked along time per point: one
request returns a decade for one grid point in ~25 s and ~1 MB. Checked
2026-12-08: identical to the ARCO caches at OBBI's cell, all 22,080 JJA hours
2016-2025, max difference 0.001 K (float rounding).

Writes the same per-summer cache files as `_pull_training_era5.py`, so every
experiment script reads them unchanged. Existing files are skipped.

Needs a free CDS account: API key in ~/.cdsapirc (never in the repo) and the
dataset's licence accepted on its CDS page.

Run:  .venv/bin/python -m phase1._pull_era5_timeseries FIRST_YEAR LAST_YEAR LAT LON
      (LAT/LON must be an exact 0.25 deg grid point)
"""

import sys
import tempfile
import zipfile
import pathlib

import cdsapi
import pandas as pd
import xarray as xr

from phase1._pull_training_era5 import CACHE, cache_path

DATASET = "reanalysis-era5-single-levels-timeseries"


def main() -> None:
    first, last = (int(a) for a in sys.argv[1:3])
    lat, lon = (float(a) for a in sys.argv[3:5])
    years = [y for y in range(first, last + 1) if not cache_path(y, lat, lon).exists()]
    if not years:
        print("all summers cached, nothing to do")
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        cdsapi.Client().retrieve(DATASET, {
            "variable": ["2m_temperature"],
            "location": {"latitude": lat, "longitude": lon},
            "date": [f"{min(years)}-06-01/{max(years)}-08-31"],
            "data_format": "netcdf",
        }, str(tmp / "out.zip"))
        with zipfile.ZipFile(tmp / "out.zip") as z:
            z.extractall(tmp)
        nc = next(tmp.glob("*.nc"))
        v = xr.open_dataset(nc)["t2m"].squeeze(drop=True).load()
        got_lat, got_lon = float(v["latitude"]), float(v["longitude"])
        if abs(got_lat - lat) > 1e-6 or abs(got_lon - lon) > 1e-6:
            sys.exit(f"CDS returned grid point {got_lat}/{got_lon}, asked for {lat}/{lon}")
        v = v.drop_vars(["latitude", "longitude"], errors="ignore").rename(
            {"valid_time": "time"}).rename("t2m_era5_K")
        t = pd.to_datetime(v["time"].values)
        for y in years:
            s = v.sel(time=(t.year == y) & (t.month >= 6) & (t.month <= 8))
            out = cache_path(y, lat, lon)
            part = out.with_suffix(".part")      # write-then-rename: no half files
            s.to_netcdf(part)
            part.rename(out)
            print(f"JJA {y}: {s.size} hrs -> {out}", flush=True)


if __name__ == "__main__":
    main()
