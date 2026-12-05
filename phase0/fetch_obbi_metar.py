"""OBBI (Bahrain International Airport, Muharraq) hourly air temperature from the
Iowa Environmental Mesonet ASOS archive. Key-free URL API, decades of hourly data.

OBBI is BOWG's adopted ground-truth / calibration reference (DECISIONS 2026-05-22):
a real Bahraini thermometer reading true island air temperature, against which the
sea-smeared ERA5 0.25 deg cell is corrected. Reconstructed 2026-06-23 (E06 code
was lost with the drive; method preserved in EXPERIMENTS.md E06).

Used as a library by phase1/train_correction.py; runnable standalone to cache obs.
"""

import io
import sys
import time
import pathlib
import requests
import pandas as pd

MESONET_URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
STATION = "OBBI"


def fetch_obbi(start_date: str, end_date: str, station: str = STATION) -> pd.Series:
    """Hourly-ish station air temperature (OBBI by default; any ICAO in Mesonet) (deg C), indexed by UTC timestamp.

    start_date / end_date are 'YYYY-MM-DD' (end exclusive at Mesonet's boundary;
    pass the day after your last wanted day). Returns the raw observation series
    (sub-hourly METAR cadence); use to_hourly() to align onto ERA5's hourly grid.
    """
    sy, sm, sd = start_date.split("-")
    ey, em, ed = end_date.split("-")
    params = {
        "station": station, "data": "tmpc",
        "year1": sy, "month1": sm, "day1": sd,
        "year2": ey, "month2": em, "day2": ed,
        "tz": "Etc/UTC", "format": "onlycomma",
        "latlon": "no", "missing": "M", "trace": "T", "direct": "no",
    }
    # Mesonet rate-limits back-to-back requests (HTTP 429, seen 2026-12-03):
    # wait and retry rather than fail a multi-year fetch halfway.
    for attempt in range(5):
        r = requests.get(MESONET_URL, params=params, timeout=120)
        if r.status_code != 429:
            break
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), na_values=["M", "T"])
    df["valid"] = pd.to_datetime(df["valid"], utc=True)
    s = df.set_index("valid")["tmpc"].dropna()
    s.name = f"t2m_{station.lower()}_C"
    return s


def to_hourly(obs: pd.Series, tolerance_min: int = 30) -> pd.Series:
    """Snap sub-hourly obs onto the top-of-hour grid (nearest ob within tolerance).

    Matches ERA5's hourly, on-the-hour UTC stamps so the two can be paired for
    bias correction without interpolation artefacts.
    """
    hours = pd.date_range(obs.index.min().ceil("h"), obs.index.max().floor("h"),
                          freq="h", tz="UTC")
    snapped = obs.reindex(hours, method="nearest",
                          tolerance=pd.Timedelta(minutes=tolerance_min))
    return snapped.dropna()


CACHE = pathlib.Path("phase1/cache")


def cache_path(year: int, station: str = STATION) -> pathlib.Path:
    return CACHE / f"{station.lower()}_jja_{year}.csv"


def main() -> None:
    """Cache hourly station obs, one CSV per JJA summer (resumable).

    Run:  .venv/bin/python phase0/fetch_obbi_metar.py [FIRST_YEAR LAST_YEAR [STATION]]
          (default 2016 2025 OBBI; other stations are for E14 transfer tests)
    """
    first, last = (int(a) for a in sys.argv[1:3]) if len(sys.argv) >= 3 else (2016, 2025)
    station = sys.argv[3].upper() if len(sys.argv) >= 4 else STATION
    CACHE.mkdir(parents=True, exist_ok=True)
    for yr in range(first, last + 1):
        out = cache_path(yr, station)
        if out.exists():
            print(f"{station} JJA {yr}: cached, skip")
            continue
        raw = fetch_obbi(f"{yr}-06-01", f"{yr}-09-01", station)
        hourly = to_hourly(raw)
        hourly.to_csv(out)
        print(f"{station} JJA {yr}: {len(raw)} raw obs -> {len(hourly)} hourly "
              f"(of 2208); peak {hourly.max():.1f}C -> {out}")
        time.sleep(2)  # be polite to Mesonet between years


if __name__ == "__main__":
    main()
