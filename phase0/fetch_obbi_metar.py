"""Station air temperature (METAR) from the Iowa Environmental Mesonet.

Kept for the experiment scripts; the code now lives in the `bowg` package
(`bowg.stations`). Same names, same cache files (phase1/cache/<icao>_jja_<YEAR>.csv).
OBBI is BOWG's calibration reference (DECISIONS 2026-05-22).

Run:  .venv/bin/python -m phase0.fetch_obbi_metar [FIRST_YEAR LAST_YEAR [STATION]]
      (default 2016 2025 OBBI)
"""

import pathlib
import sys

import pandas as pd

from bowg import stations
from bowg.stations import MESONET_URL, to_hourly  # noqa: F401  (used by experiments)

STATION = "OBBI"
CACHE = pathlib.Path("phase1/cache")


def fetch_obbi(start_date: str, end_date: str, station: str = STATION) -> pd.Series:
    """Raw METAR air temperature (°C), UTC-indexed; see bowg.stations.fetch."""
    return stations.fetch(station, start_date, end_date)


def cache_path(year: int, station: str = STATION) -> pathlib.Path:
    return stations.cache_path(year, station, CACHE)


def main() -> None:
    first, last = (int(a) for a in sys.argv[1:3]) if len(sys.argv) >= 3 else (2016, 2025)
    station = sys.argv[3].upper() if len(sys.argv) >= 4 else STATION
    stations.pull(station, range(first, last + 1), cache=CACHE)


if __name__ == "__main__":
    main()
