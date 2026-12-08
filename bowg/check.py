"""check_station: how wrong is ERA5 at an airport, and how much does BOWG fix?"""

from __future__ import annotations

import pathlib
from collections.abc import Iterable


from bowg import correction, era5, stations


def check_station(station: str, years: Iterable[int] = range(2016, 2026),
                  source: str = "cds", cache: pathlib.Path | None = None,
                  verbose: bool = True) -> dict:
    """Download (or reuse) June-August ERA5 and METAR for an ICAO station, then
    report ERA5's error and the out-of-sample effect of an hour-of-day correction.

    Returns a dict with the station, grid cell, summary numbers (°C) and two
    tables: ``by_hour`` (mean ERA5, thermometer and bias by local hour) and
    ``by_year`` (leave-one-year-out RMSE: raw, flat offset, hour-of-day).
    """
    years = list(years)
    meta = stations.info(station)
    lat, lon = era5.nearest_cell(meta["lat"], meta["lon"])
    era5.pull(lat, lon, years, source=source, cache=cache, verbose=verbose)
    stations.pull(station, years, cache=cache, verbose=verbose)
    obs, n_spikes = stations.drop_spikes(stations.load(station, years, cache))
    df = correction.pair(era5.load(lat, lon, years, cache), obs, tz=meta["tz"])
    by_hour, by_year = correction.diurnal(df), correction.leave_one_year_out(df)
    summary = {
        "paired_hours": len(df), "spikes_dropped": n_spikes,
        "summers": int(df["year"].nunique()),
        "raw_rmse": correction.rmse(df["bias"]),
        "mean_bias": float(df["bias"].mean()),
        "afternoon_bias": float(by_hour.loc[12:15, "bias"].mean()),
        "night_bias": float(by_hour.loc[0:5, "bias"].mean()),
        "real_day_night_range": float(by_hour["obs"].max() - by_hour["obs"].min()),
        "era5_day_night_range": float(by_hour["era5"].max() - by_hour["era5"].min()),
        "corrected_rmse": float(by_year["hour_of_day"].mean()) if len(by_year) else None,
    }
    return {"station": meta, "cell": {"lat": lat, "lon": lon}, "summary": summary,
            "by_hour": by_hour, "by_year": by_year}


def report(result: dict) -> str:
    """Plain-text report of a check_station() result."""
    m, c, s = result["station"], result["cell"], result["summary"]
    lines = [
        f"{m['id']} — {m['name']} ({m['country']}), {m['lat']:.3f}, {m['lon']:.3f}",
        f"ERA5 cell {c['lat']:.2f}, {c['lon']:.2f}; {s['paired_hours']} paired hours over "
        f"{s['summers']} June–August summers ({s['spikes_dropped']} spike readings dropped)",
        "",
        "°C, bias = ERA5 − thermometer; local time",
        f"  typical error (RMSE), raw ERA5   {s['raw_rmse']:6.2f}",
        f"  afternoon bias (12:00–15:00)     {s['afternoon_bias']:+6.2f}",
        f"  night bias (00:00–05:00)         {s['night_bias']:+6.2f}",
        f"  real day–night range             {s['real_day_night_range']:6.2f}",
        f"  ERA5 day–night range             {s['era5_day_night_range']:6.2f}",
    ]
    if s["corrected_rmse"] is not None:
        lines.append(f"  hour-of-day correction (RMSE)    {s['corrected_rmse']:6.2f}"
                     "   (leave-one-year-out)")
    lines += ["", "bias by local hour:",
              "  " + " ".join(f"{h:>4d}" for h in result["by_hour"].index),
              "  " + " ".join(f"{b:+4.1f}" for b in result["by_hour"]["bias"])]
    return "\n".join(lines)


