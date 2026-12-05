"""E19 — Does BOWG beat what people already get for free (Open-Meteo)?

Compares, at OBBI over JJA 2016-2025 (hourly, against the station):
  raw ERA5        -- ARCO-ERA5 at OBBI's cell (what BOWG starts from)
  BOWG            -- hour-of-day correction, scored leave-one-year-out
                     (each summer predicted by a model trained on the other nine)
  Open-Meteo models, from its historical archive API at OBBI's coordinates:
    best_match    -- the default most users get
    era5_land     -- ERA5-Land (0.1 deg, land-only surface model)
    era5          -- ERA5 as served by Open-Meteo
    ecmwf_ifs     -- ECMWF IFS analysis (~9 km), available from 2017

All sources are scored on the same hours (the intersection). Open-Meteo
responses are cached per model under phase1/cache/. Only OBBI's coordinates are
sent. Uses `requests` (already a dependency).

Run:  .venv/bin/python -m phase1.experiment_openmeteo_benchmark
"""

import json
import time
import pathlib
import numpy as np
import pandas as pd
import requests

from phase1.train_correction import _load

CACHE = pathlib.Path("phase1/cache")
OBBI_LAT, OBBI_LON = 26.2708, 50.6336
YEARS = range(2016, 2026)
MODELS = ["best_match", "era5_land", "era5", "ecmwf_ifs"]
URL = "https://archive-api.open-meteo.com/v1/archive"
AFTERNOON_UTC = [10, 11, 12, 13]   # 13-16 local


def open_meteo(model: str) -> pd.Series:
    out = CACHE / f"openmeteo_obbi_{model}_jja_{YEARS[0]}_{YEARS[-1]}.json"
    if not out.exists():
        frames = []
        for y in YEARS:
            params = {"latitude": OBBI_LAT, "longitude": OBBI_LON,
                      "start_date": f"{y}-06-01", "end_date": f"{y}-08-31",
                      "hourly": "temperature_2m", "timezone": "GMT", "models": model}
            for attempt in range(5):
                r = requests.get(URL, params=params, timeout=120)
                if r.status_code != 429:
                    break
                time.sleep(10 * (attempt + 1))
            r.raise_for_status()
            h = r.json()["hourly"]
            key = next(k for k in h if k.startswith("temperature_2m"))
            frames.append({"time": h["time"], "t": h[key]})
            time.sleep(1)
        out.write_text(json.dumps(frames))
    frames = json.loads(out.read_text())
    s = pd.concat([pd.Series(f["t"], index=pd.to_datetime(f["time"], utc=True), dtype=float)
                   for f in frames])
    return s.dropna()


def bowg_loyo(df: pd.DataFrame) -> pd.Series:
    parts = []
    for y in YEARS:
        off = df[df["year"] != y].groupby("hour")["bias"].mean()
        t = df[df["year"] == y]
        parts.append(t["era5"] - t["hour"].map(off))
    return pd.concat(parts)


def score(pred: pd.Series, obs: pd.Series) -> dict:
    err = pred - obs
    aft = err[err.index.hour.isin(AFTERNOON_UTC)]
    hot_pred = pred >= np.percentile(pred, 95)
    return {"rmse": float(np.sqrt((err ** 2).mean())),
            "bias": float(err.mean()),
            "afternoon_bias": float(aft.mean()),
            "hot_pred_bias": float(err[hot_pred].mean())}


def main() -> None:
    df, _ = _load()
    sources = {"raw ERA5": df["era5"], "BOWG (LOYO)": bowg_loyo(df)}
    for m in MODELS:
        try:
            sources[f"Open-Meteo {m}"] = open_meteo(m)
        except requests.HTTPError as e:  # a model may not cover every year (e.g. IFS pre-2017)
            print(f"  {m}: skipped ({e})")
    obs = df["obbi"]

    # Common hours across all sources (IFS starts 2017, so score it separately too).
    print("All sources on their own available hours, then on the hours they share:\n")
    rows = {}
    for name, s in sources.items():
        both = pd.concat([s.rename("p"), obs.rename("o")], axis=1).dropna()
        rows[name] = {**score(both["p"], both["o"]), "hours": len(both)}
    print(pd.DataFrame(rows).T.round(2).to_string())

    common = pd.concat(sources, axis=1).join(obs.rename("obs"), how="inner").dropna()
    print(f"\nShared hours: {len(common)} ({common.index.min():%Y}-{common.index.max():%Y})")
    print(pd.DataFrame({n: score(common[n], common["obs"]) for n in sources}).T.round(2).to_string())

    print("\nMean by local hour on shared hours (deg C): obs and each source")
    hod = common.groupby((common.index.hour + 3) % 24).mean().round(1)
    print(hod.loc[[0, 4, 8, 12, 14, 16, 20]].to_string())


if __name__ == "__main__":
    main()
