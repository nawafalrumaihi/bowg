"""Airport thermometer readings (METAR) from the Iowa Environmental Mesonet.

Key-free hourly archive of METAR reports worldwide, by ICAO code. Credit the
national weather service that runs each station (see CREDITS.md in the repo).
Cache files: ``<icao>_jja_<YEAR>.csv``, hourly °C on the top of the hour.
"""

from __future__ import annotations

import io
import pathlib
import time
from collections.abc import Iterable

import pandas as pd
import requests

from bowg._cache import default_cache

MESONET_URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
SPIKE_C = 6.0   # QC: drop readings this far from the median of their 5-hour window


def _request(params: dict) -> str:
    # Mesonet rate-limits (HTTP 429) and sometimes resets connections: back off.
    for attempt in range(6):
        try:
            r = requests.get(MESONET_URL, params=params, timeout=120)
            if r.status_code != 429:
                r.raise_for_status()
                return r.text
        except requests.ConnectionError:
            if attempt == 5:
                raise
        time.sleep(10 * (attempt + 1))
    raise RuntimeError("Iowa Mesonet kept rate-limiting; try again later")


def fetch(station: str, start: str, end: str) -> pd.Series:
    """Raw METAR air temperature (°C) for one station, UTC-indexed.

    start/end are 'YYYY-MM-DD'; end is exclusive at Mesonet's boundary.
    """
    (sy, sm, sd), (ey, em, ed) = start.split("-"), end.split("-")
    text = _request({
        "station": station.upper(), "data": "tmpc",
        "year1": sy, "month1": sm, "day1": sd, "year2": ey, "month2": em, "day2": ed,
        "tz": "Etc/UTC", "format": "onlycomma",
        "latlon": "no", "missing": "M", "trace": "T", "direct": "no",
    })
    df = pd.read_csv(io.StringIO(text), na_values=["M", "T"])
    df["valid"] = pd.to_datetime(df["valid"], utc=True)
    s = df.set_index("valid")["tmpc"].dropna()
    s.name = f"t2m_{station.lower()}_C"
    return s


def info(station: str) -> dict:
    """Station metadata from Mesonet: name, country, lat, lon, elevation, time zone."""
    r = requests.get(f"https://mesonet.agron.iastate.edu/api/1/station/{station.upper()}.json",
                     timeout=60)
    r.raise_for_status()
    rows = r.json().get("data", [])
    if not rows:
        raise ValueError(f"Iowa Mesonet doesn't know station {station!r}")
    d = rows[0]
    return {"id": d["id"], "name": d["name"], "country": d["country"],
            "lat": float(d["latitude"]), "lon": float(d["longitude"]),
            "elevation_m": d["elevation"], "tz": d["tzname"],
            "archive_begin": d["archive_begin"]}


def to_hourly(obs: pd.Series, tolerance_min: int = 30) -> pd.Series:
    """Snap readings onto ERA5's top-of-hour UTC grid (nearest within tolerance)."""
    hours = pd.date_range(obs.index.min().ceil("h"), obs.index.max().floor("h"),
                          freq="h", tz="UTC")
    return obs.reindex(hours, method="nearest",
                       tolerance=pd.Timedelta(minutes=tolerance_min)).dropna()


def cache_path(year: int, station: str, cache: pathlib.Path | None = None) -> pathlib.Path:
    cache = default_cache() if cache is None else pathlib.Path(cache)
    return cache / f"{station.lower()}_jja_{year}.csv"


def pull(station: str, years: Iterable[int], cache: pathlib.Path | None = None,
         verbose: bool = True) -> list[pathlib.Path]:
    """Cache hourly June-August readings, one CSV per summer (resumable)."""
    cache = default_cache() if cache is None else pathlib.Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    out = []
    for y in sorted(set(years)):
        p = cache_path(y, station, cache)
        out.append(p)
        if p.exists():
            continue
        raw = fetch(station, f"{y}-06-01", f"{y}-09-01")
        if raw.empty:
            if verbose:
                print(f"{station.upper()} JJA {y}: no readings")
            continue
        hourly = to_hourly(raw)
        hourly.to_csv(p)
        if verbose:
            print(f"{station.upper()} JJA {y}: {len(raw)} raw obs -> {len(hourly)} hourly "
                  f"(of 2208); peak {hourly.max():.1f}C -> {p}")
        time.sleep(2)   # be polite to Mesonet between years
    return out


def drop_spikes(obs: pd.Series, threshold_c: float = SPIKE_C) -> tuple[pd.Series, int]:
    """Remove single-reading spikes (e.g. a 56 °C hour); returns (clean, n_dropped)."""
    spikes = (obs - obs.rolling("5h", center=True).median()).abs() > threshold_c
    return obs[~spikes], int(spikes.sum())


def load(station: str, years: Iterable[int], cache: pathlib.Path | None = None) -> pd.Series:
    """Cached hourly readings for the given summers (°C, UTC), missing summers skipped."""
    parts = [pd.read_csv(p, index_col=0).iloc[:, 0]
             for y in sorted(years) if (p := cache_path(y, station, cache)).exists()]
    if not parts:
        raise FileNotFoundError(f"no cached readings for {station}; run pull() first")
    s = pd.concat(parts)
    s.index = pd.to_datetime(s.index, utc=True)
    return s.rename("obs_C")
