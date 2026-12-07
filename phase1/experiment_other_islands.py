"""E24 / E25 — Does BOWG's explanation hold outside the Gulf?

BOWG's explanation for Bahrain: ERA5 treats a small hot island as sea, so it
misses the afternoon land heating (E07, E18, E23). Two outside tests:

  VRMM  Maldives, Velana airport (Hulhulé). Cell 0% land, but the real air is
        nearly sea air too -> explanation predicts a small error, little
        hour-of-day pattern (control).
  LMML  Malta, Luqa airport. Cell 12% land (OBBI 11%), hot dry summers ->
        explanation predicts Bahrain's afternoon cool bias (replication).

OBBI is printed alongside for comparison. Same JJA 2016-2025 window, same spike
QC as E14, and each station's own hour-of-day correction, leave-one-year-out.

Inputs (cached per summer):
  .venv/bin/python phase1/_pull_training_era5.py 2016 2025 4.25 73.50
  .venv/bin/python phase1/_pull_training_era5.py 2016 2025 35.75 14.50
  .venv/bin/python phase0/fetch_obbi_metar.py 2016 2025 VRMM
  .venv/bin/python phase0/fetch_obbi_metar.py 2016 2025 LMML
Run:  .venv/bin/python -m phase1.experiment_other_islands
"""

import numpy as np
import pandas as pd
import xarray as xr

from phase1._pull_training_era5 import cache_path as era5_path
from phase0.fetch_obbi_metar import cache_path as obs_path

YEARS = range(2016, 2026)
SPIKE_C = 6.0
# ICAO: (cell lat, cell lon, ERA5 land fraction, UTC offset in hours, note)
STATIONS = {
    "OBBI": (26.25, 50.75, 0.11, 3, "Bahrain airport (reference)"),
    "VRMM": (4.25, 73.50, 0.00, 5, "Maldives, Velana airport (control)"),
    "LMML": (35.75, 14.50, 0.12, 2, "Malta, Luqa airport (replication)"),
}


def load(icao: str) -> tuple[pd.DataFrame, int]:
    lat, lon, _, utc_off, _ = STATIONS[icao]
    era5 = xr.concat([xr.open_dataarray(era5_path(y, lat, lon)).load() for y in YEARS],
                     dim="time")
    e = pd.Series(era5.values - 273.15, index=pd.to_datetime(era5["time"].values, utc=True))
    o = pd.concat([pd.read_csv(obs_path(y, icao), index_col=0).iloc[:, 0] for y in YEARS])
    o.index = pd.to_datetime(o.index, utc=True)
    spikes = (o - o.rolling("5h", center=True).median()).abs() > SPIKE_C
    df = pd.DataFrame({"era5": e, "obs": o[~spikes]}).dropna()
    df["bias"] = df["era5"] - df["obs"]
    df["hour"], df["year"] = df.index.hour, df.index.year
    df["local_hour"] = (df["hour"] + utc_off) % 24
    return df, int(spikes.sum())


def rmse(x: pd.Series) -> float:
    return float(np.sqrt(np.mean(x ** 2)))


def main() -> None:
    rows, by_hour = [], {}
    for icao, (lat, lon, land, _, note) in STATIONS.items():
        df, n_spikes = load(icao)
        print(f"{icao}: {len(df)} paired hours, {n_spikes} spike obs dropped "
              f"— {note}, cell {lat}/{lon}, land {land:.0%}")
        per_year = []
        for y in YEARS:
            off = df[df["year"] != y].groupby("hour")["bias"].mean()
            t = df[df["year"] == y]
            per_year.append({"raw": rmse(t["bias"]),
                             "corrected": rmse(t["era5"] - t["hour"].map(off) - t["obs"])})
        py = pd.DataFrame(per_year)
        hod = df.groupby("local_hour")
        bias_h = hod["bias"].mean()
        by_hour[icao] = bias_h
        rows.append({
            "station": icao,
            "raw_rmse": py["raw"].mean(),
            "mean_bias": df["bias"].mean(),
            "bias_swing": bias_h.max() - bias_h.min(),
            "worst_hour_bias": bias_h.loc[bias_h.abs().idxmax()],
            "worst_local_hour": int(bias_h.abs().idxmax()),
            "corrected_rmse": py["corrected"].mean(),
            "obs_diurnal_range": hod["obs"].mean().max() - hod["obs"].mean().min(),
            "era5_diurnal_range": hod["era5"].mean().max() - hod["era5"].mean().min(),
        })

    print("\nJJA 2016-2025, °C (RMSE = mean of 10 held-out summers; bias = ERA5 - obs):")
    print(pd.DataFrame(rows).set_index("station").round(2).to_string())
    print("\nmean bias by LOCAL hour (ERA5 - obs, °C):")
    print(pd.DataFrame(by_hour).round(1).T.to_string())


if __name__ == "__main__":
    main()
