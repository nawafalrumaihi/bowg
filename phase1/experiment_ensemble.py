"""E21 — Average the corrected ERA5 (BOWG) and corrected 9 km IFS series.

E20: both corrected series score ~1.35 C RMSE at OBBI, apparently a floor set
by day-to-day weather. If their remaining errors are partly independent,
averaging them should cancel some of it. The correlation of the two error
series says how much room there is: averaging two equally good predictors
with error correlation r gives RMSE ~ sigma * sqrt((1 + r) / 2).

Both corrections are scored leave-one-year-out (no leakage). JJA 2017-2025.
Run:  .venv/bin/python -m phase1.experiment_ensemble
"""

import numpy as np
import pandas as pd

from phase1.train_correction import _load
from phase1.experiment_openmeteo_benchmark import open_meteo, bowg_loyo


def rmse(e: pd.Series) -> float:
    return float(np.sqrt((e ** 2).mean()))


def main() -> None:
    df, _ = _load()
    d = pd.concat({"ifs": open_meteo("ecmwf_ifs"), "obs": df["obbi"],
                   "bowg": bowg_loyo(df)}, axis=1).dropna()
    d["hour"], d["year"] = d.index.hour, d.index.year
    d["ifs_bias"] = d["ifs"] - d["obs"]

    parts = []
    for y in sorted(d["year"].unique()):
        off = d[d["year"] != y].groupby("hour")["ifs_bias"].mean()
        t = d[d["year"] == y]
        parts.append(t["ifs"] - t["hour"].map(off))
    d["ifs_corr"] = pd.concat(parts)
    d["mean"] = (d["bowg"] + d["ifs_corr"]) / 2

    e_bowg, e_ifs, e_mean = (d[c] - d["obs"] for c in ("bowg", "ifs_corr", "mean"))
    r = float(np.corrcoef(e_bowg, e_ifs)[0, 1])
    print(f"Hours: {len(d)} (JJA {d['year'].min()}-{d['year'].max()})")
    print(f"Error correlation between corrected ERA5 and corrected IFS: r = {r:.2f}")
    print(f"Theory for averaging two ~equal predictors: RMSE x sqrt((1+r)/2) = x {np.sqrt((1 + r) / 2):.2f}\n")
    print(f"{'BOWG (ERA5, corrected)':32}{rmse(e_bowg):.2f}")
    print(f"{'IFS 9 km, corrected':32}{rmse(e_ifs):.2f}")
    print(f"{'Average of the two':32}{rmse(e_mean):.2f}")

    print("\nBy summer (RMSE C): BOWG / IFS corrected / average")
    for y, g in d.groupby("year"):
        print(f"  {y}: {rmse(g['bowg'] - g['obs']):.2f} / {rmse(g['ifs_corr'] - g['obs']):.2f}"
              f" / {rmse(g['mean'] - g['obs']):.2f}")

    print("\nBy local hour (RMSE C): BOWG / IFS corrected / average")
    for h in (2, 6, 10, 14, 18, 22):
        g = d[(d.index.hour + 3) % 24 == h]
        print(f"  {h:02d}:00  {rmse(g['bowg'] - g['obs']):.2f} / "
              f"{rmse(g['ifs_corr'] - g['obs']):.2f} / {rmse(g['mean'] - g['obs']):.2f}")


if __name__ == "__main__":
    main()
