"""BOWG's hour-of-day correction and how it is judged.

ERA5's error at a coastal station depends mostly on the hour of the day (E07),
so the correction is the mean ERA5 - thermometer difference for each UTC hour,
learned from past summers. It is judged leave-one-year-out: for each summer,
learn from all the others and test on it, so every score is out-of-sample.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def pair(era5_c: pd.Series, obs_c: pd.Series, tz: str | None = None) -> pd.DataFrame:
    """Line up ERA5 and thermometer hours. Columns: era5, obs, bias (= era5 - obs),
    hour (UTC), year, and local_hour if a time zone (e.g. 'Asia/Bahrain') is given."""
    df = pd.DataFrame({"era5": era5_c, "obs": obs_c}).dropna()
    df["bias"] = df["era5"] - df["obs"]
    df["hour"], df["year"] = df.index.hour, df.index.year
    if tz:
        df["local_hour"] = df.index.tz_convert(tz).hour
    return df


def fit(df: pd.DataFrame) -> pd.Series:
    """The 24 hourly offsets (°C), indexed by UTC hour. corrected = era5 - offset."""
    return df.groupby("hour")["bias"].mean()


def apply(era5_c: pd.Series, offsets: pd.Series) -> pd.Series:
    """Correct an ERA5 series (UTC-indexed, °C) with fitted offsets."""
    return era5_c - pd.Series(era5_c.index.hour, index=era5_c.index).map(offsets)


def rmse(err: pd.Series) -> float:
    return float(np.sqrt(np.mean(np.square(err))))


def leave_one_year_out(df: pd.DataFrame) -> pd.DataFrame:
    """Per held-out summer: RMSE of raw ERA5, one flat offset, and the hour-of-day
    correction, each learned only from the other summers."""
    rows = []
    for y in sorted(df["year"].unique()):
        train, test = df[df["year"] != y], df[df["year"] == y]
        if train.empty:
            continue
        rows.append({
            "year": int(y), "hours": len(test),
            "raw": rmse(test["bias"]),
            "flat": rmse(test["bias"] - train["bias"].mean()),
            "hour_of_day": rmse(test["era5"] - test["hour"].map(fit(train)) - test["obs"]),
        })
    return pd.DataFrame(rows).set_index("year")


def diurnal(df: pd.DataFrame) -> pd.DataFrame:
    """Mean ERA5, thermometer and bias by local hour (UTC hour if no local_hour)."""
    h = "local_hour" if "local_hour" in df else "hour"
    return df.groupby(h)[["era5", "obs", "bias"]].mean().rename_axis("hour")
