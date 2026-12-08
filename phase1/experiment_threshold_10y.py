"""E29 — The 50%-land line over 10 summers: do E26's exceptions hold?

E26 (3 summers) found Kuwait (cell 0.524 land, run as land) cool-biased like a
water cell, and Dubai (0.420, run as water) not. This reruns E26's measures for
the four stations nearest ECMWF's 0.5 threshold over JJA 2016-2025, adds the
per-year afternoon bias (is it stable?) and each station's own hour-of-day
correction, leave-one-year-out.

Inputs (cached per summer):
  .venv/bin/python -m phase1._pull_era5_timeseries 2016 2025 <CELL_LAT> <CELL_LON>
  .venv/bin/python phase0/fetch_obbi_metar.py 2016 2025 <ICAO>
Run:  .venv/bin/python -m phase1.experiment_threshold_10y
"""

import numpy as np
import pandas as pd

import phase1.experiment_gcc_panel as panel

panel.YEARS = range(2016, 2026)
NEAR_LINE = ["OEDR", "OKKK", "OTHH", "OMDB"]


def main() -> None:
    land = panel.land_share()
    rows, yearly = [], {}
    for icao in NEAR_LINE:
        df, n_spikes = panel.load(icao)
        df["year"], df["hour"] = df.index.year, df.index.hour
        bias_h = df.groupby("local_hour")["bias"].mean()
        era_h, obs_h = df.groupby("local_hour")["era5"].mean(), df.groupby("local_hour")["obs"].mean()
        pm = df[df["local_hour"].between(12, 15)]
        yearly[icao] = pm.groupby("year")["bias"].mean()
        loyo = []
        for y in panel.YEARS:
            off = df[df["year"] != y].groupby("hour")["bias"].mean()
            t = df[df["year"] == y]
            loyo.append(np.sqrt(((t["era5"] - t["hour"].map(off) - t["obs"]) ** 2).mean()))
        rows.append({
            "station": icao, "land": round(land[icao], 4),
            "model_sees": "water" if land[icao] <= 0.5 else "land",
            "hours": len(df), "spikes": n_spikes,
            "raw_rmse": float(np.sqrt((df["bias"] ** 2).mean())),
            "bias_pm": float(bias_h.loc[12:15].mean()),
            "bias_night": float(bias_h.loc[0:5].mean()),
            "obs_range": float(obs_h.max() - obs_h.min()),
            "era5_range": float(era_h.max() - era_h.min()),
            "own_corr_rmse": float(np.mean(loyo)),
        })
    print("JJA 2016-2025, °C (bias = ERA5 - obs; pm = 12-15 local, night = 00-05):")
    print(pd.DataFrame(rows).set_index("station").round(2).to_string())
    print("\nafternoon bias by year (°C):")
    print(pd.DataFrame(yearly).round(1).T.to_string())


if __name__ == "__main__":
    main()
