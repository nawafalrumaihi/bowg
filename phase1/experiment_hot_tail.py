"""E16 — Hot tail: hour-of-day mean bias vs per-hour quantile mapping.

Same data and leave-one-year-out split as train_correction.py (E15). Does NOT
change the shipped model; it is an experiment.

Methods (all fitted on the training summers only):
  mean  -- current model: corrected = era5 - mean_bias[hour]
  qm    -- quantile mapping per hour of day: an ERA5 value at percentile p of
           the training ERA5 distribution for that hour is mapped to percentile
           p of the training OBBI distribution for that hour. Beyond the
           training range, the edge offset is carried (no extrapolated slope).

Hot-tail metrics (why three: selecting hours by the OBSERVED extreme biases any
predictor cool -- you pick the hours where reality got a kick no model saw):
  hot_obs_bias   mean(corrected - obs) on hours where obs  >= its p95
  hot_pred_bias  mean(corrected - obs) on hours where pred >= its p95
  p95_gap        p95(corrected) - p95(obs)   (distribution match)

Run:  .venv/bin/python phase1/experiment_hot_tail.py
"""

import numpy as np
import pandas as pd

from phase1.train_correction import _load

QS = np.linspace(0, 100, 101)


def fit_mean(train: pd.DataFrame):
    hod = train.groupby("hour")["bias"].mean()
    return lambda t: t["era5"] - t["hour"].map(hod)


def fit_qm(train: pd.DataFrame):
    maps = {h: (np.percentile(g["era5"], QS), np.percentile(g["obbi"], QS))
            for h, g in train.groupby("hour")}

    def predict(t: pd.DataFrame) -> pd.Series:
        out = pd.Series(index=t.index, dtype=float)
        for h, g in t.groupby("hour"):
            xq, yq = maps[h]
            x = g["era5"].to_numpy()
            y = np.interp(x, xq, yq)                       # inside range
            y = np.where(x > xq[-1], x + (yq[-1] - xq[-1]), y)  # carry edge offset
            y = np.where(x < xq[0], x + (yq[0] - xq[0]), y)
            out[g.index] = y
        return out
    return predict


def score(pred: pd.Series, obs: pd.Series) -> dict:
    err = pred - obs
    hot_obs = obs >= np.percentile(obs, 95)
    hot_pred = pred >= np.percentile(pred, 95)
    return {
        "rmse": float(np.sqrt(np.mean(err ** 2))),
        "hot_obs_bias": float(err[hot_obs].mean()),
        "hot_pred_bias": float(err[hot_pred].mean()),
        "p95_gap": float(np.percentile(pred, 95) - np.percentile(obs, 95)),
    }


def main() -> None:
    df, _ = _load()
    rows = []
    for y in sorted(df["year"].unique()):
        train, test = df[df["year"] != y], df[df["year"] == y]
        for name, fit in (("mean", fit_mean), ("qm", fit_qm)):
            rows.append({"year": int(y), "method": name,
                         **score(fit(train)(test), test["obbi"])})
    res = pd.DataFrame(rows)

    print("per year (rmse / hot_obs / hot_pred / p95_gap, C):")
    for y, g in res.groupby("year"):
        line = "  ".join(f"{r.method:4} {r.rmse:.2f} {r.hot_obs_bias:+.2f} "
                         f"{r.hot_pred_bias:+.2f} {r.p95_gap:+.2f}"
                         for r in g.itertuples())
        print(f"  {y}: {line}")
    print("\nmean over 10 held-out summers:")
    print(res.groupby("method")[["rmse", "hot_obs_bias", "hot_pred_bias", "p95_gap"]]
          .mean().round(2).to_string())


if __name__ == "__main__":
    main()
