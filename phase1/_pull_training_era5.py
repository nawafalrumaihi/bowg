"""Cache ARCO-ERA5 2 m temperature at a grid point, one file per JJA summer.

Kept for the experiment scripts; the code now lives in the `bowg` package
(`bowg.era5`, source="arco"). Anonymous but slow: ARCO is chunked one hour per
chunk over the globe (~2.5 min and several GB per summer). Prefer the CDS route,
`phase1/_pull_era5_timeseries.py` (DECISIONS 2026-12-08). Output is gitignored.

Run:  .venv/bin/python -m phase1._pull_training_era5 [FIRST_YEAR LAST_YEAR [LAT LON]]
      (default 2016 2025 at OBBI's cell; LAT/LON must be an exact 0.25 deg grid point)
"""

import pathlib
import sys

from bowg import era5
from bowg.era5 import ARCO_URL  # noqa: F401  (used by experiments)

# OBBI's OWN cell. OBBI (26.27N, 50.63E) snaps to 26.25/50.75 -- it sits just past
# the 50.625 cell edge. Until 2026-12-03 this was 26.0/50.5, a cell that does not
# contain the station (the domain bug; see DECISIONS 2026-12-03).
LAT, LON = 26.25, 50.75
CACHE = pathlib.Path("phase1/cache")


def cache_path(year: int, lat: float = LAT, lon: float = LON) -> pathlib.Path:
    return era5.cache_path(year, lat, lon, CACHE)


def main() -> None:
    first, last = (int(a) for a in sys.argv[1:3]) if len(sys.argv) >= 3 else (2016, 2025)
    lat, lon = (float(a) for a in sys.argv[3:5]) if len(sys.argv) >= 5 else (LAT, LON)
    era5.pull(lat, lon, range(first, last + 1), source="arco", cache=CACHE)


if __name__ == "__main__":
    main()
