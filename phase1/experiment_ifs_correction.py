"""E20 — Apply BOWG's hour-of-day correction to the ~9 km ECMWF IFS analysis.

E19 found Open-Meteo's default at OBBI (the ~9 km IFS analysis) gets summer
afternoons nearly right but runs ~1.8 C too cold at night, while BOWG (corrected
0.25 deg ERA5) scores 1.36 C RMSE. Does correcting the finer model do better?

Operational IFS is upgraded every year or two (unlike ERA5's frozen model), so
its errors may drift. Two validations:
  LOYO     -- each summer predicted by offsets trained on all other summers
  forward  -- each summer predicted using only EARLIER summers (realistic
              operational use; drift shows up as worse scores here)
Plus raw IFS error by year and local hour, to make drift visible.

Uses the E19 cache (phase1/cache/openmeteo_obbi_ecmwf_ifs_*.json).
Run:  .venv/bin/python -m phase1.experiment_ifs_correction
"""

import numpy as np
import pandas as pd

from phase1.train_correction import _load
from phase1.experiment_openmeteo_benchmark import open_meteo, bowg_loyo


def rmse(e: pd.Series) -> float:
    return float(np.sqrt((e ** 2).mean()))


def main() -> None:
    df, _ = _load()
    ifs = open_meteo("ecmwf_ifs")
    d = pd.concat({"ifs": ifs, "obs": df["obbi"], "bowg": bowg_loyo(df)}, axis=1).dropna()
    d["bias"] = d["ifs"] - d["obs"]
    d["hour"], d["year"] = d.index.hour, d.index.year
    years = sorted(d["year"].unique())

    print("Raw IFS error by year (deg C): mean, 13-16 local, 01-04 local")
    for y, g in d.groupby("year"):
        aft = g[g["hour"].isin([10, 11, 12, 13])]["bias"].mean()
        night = g[g["hour"].isin([22, 23, 0, 1])]["bias"].mean()
        print(f"  {y}: {g['bias'].mean():+.2f}   afternoon {aft:+.2f}   night {night:+.2f}")

    rows = []
    for y in years:
        t = d[d["year"] == y]
        loyo_off = d[d["year"] != y].groupby("hour")["bias"].mean()
        fwd_train = d[d["year"] < y]
        fwd = (rmse(t["ifs"] - t["hour"].map(fwd_train.groupby("hour")["bias"].mean()) - t["obs"])
               if len(fwd_train) else np.nan)
        rows.append({"year": y,
                     "IFS raw": rmse(t["bias"]),
                     "IFS + correction (LOYO)": rmse(t["ifs"] - t["hour"].map(loyo_off) - t["obs"]),
                     "IFS + correction (forward)": fwd,
                     "BOWG ERA5 (LOYO)": rmse(t["bowg"] - t["obs"])})
    res = pd.DataFrame(rows).set_index("year")
    print("\nRMSE by held-out summer (deg C):")
    print(res.round(2).to_string())
    print("\nMean over summers (forward: 2018 onward, needs a prior year):")
    print(res.mean().round(2).to_string())
    print(res.loc[res.index >= years[1]].mean().round(2).rename("2018+ only").to_string())


if __name__ == "__main__":
    main()
