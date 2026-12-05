"""E14 — Transfer test: how much error does the OBBI correction pick up elsewhere?

BOWG applies OBBI's hour-of-day offsets to 5 Bahrain cells with no ground truth
(labelled "unvalidated transfer"). We can't measure that directly, but we can
measure the same act at stations that DO have thermometers: take OBBI's offsets
and apply them to another station's ERA5 cell, then compare with that station.

For each target station and each held-out summer y (leave-one-year-out):
  raw       -- ERA5 at the target's cell, uncorrected
  transfer  -- OBBI offsets (learned at OBBI's cell, summers != y) applied there
  local     -- the target's own offsets (its cell vs its obs, summers != y):
               the ceiling a local thermometer would buy
  transfer_bias -- mean(transfer - obs): + = OBBI's correction overheats here

Station QC: drop obs > SPIKE_C from the median of their 5-hour neighbourhood
(e.g. a 56 C single-hour spike at Dhahran 2018-07-06). Counts are printed.

Inputs (cached per summer):
  .venv/bin/python phase1/_pull_training_era5.py 2016 2025 <LAT> <LON>
  .venv/bin/python phase0/fetch_obbi_metar.py 2016 2025 <ICAO>
Run:  .venv/bin/python -m phase1.experiment_transfer
"""

import numpy as np
import pandas as pd
import xarray as xr

from phase1._pull_training_era5 import cache_path as era5_path
from phase0.fetch_obbi_metar import cache_path as obs_path

YEARS = range(2016, 2026)
SPIKE_C = 6.0
# ICAO: (cell lat, cell lon, ERA5 land fraction of the cell, note)
STATIONS = {
    "OBBI": (26.25, 50.75, 0.11, "Bahrain airport, Muharraq (calibration site)"),
    "OEDR": (26.25, 50.25, 0.50, "Dhahran, Saudi coast ~45 km W of OBBI"),
    "OTHH": (25.25, 51.50, 0.57, "Doha Hamad, Qatar coast ~140 km SE"),
}


def load(icao: str) -> tuple[pd.DataFrame, int]:
    lat, lon, _, _ = STATIONS[icao]
    era5 = xr.concat([xr.open_dataarray(era5_path(y, lat, lon)).load() for y in YEARS],
                     dim="time")
    e = pd.Series(era5.values - 273.15, index=pd.to_datetime(era5["time"].values, utc=True))
    o = pd.concat([pd.read_csv(obs_path(y, icao), index_col=0).iloc[:, 0] for y in YEARS])
    o.index = pd.to_datetime(o.index, utc=True)
    spikes = (o - o.rolling("5h", center=True).median()).abs() > SPIKE_C
    df = pd.DataFrame({"era5": e, "obs": o[~spikes]}).dropna()
    df["bias"] = df["era5"] - df["obs"]
    df["hour"], df["year"] = df.index.hour, df.index.year
    return df, int(spikes.sum())


def rmse(x: pd.Series) -> float:
    return float(np.sqrt(np.mean(x ** 2)))


def main() -> None:
    data = {s: load(s) for s in STATIONS}
    obbi = data["OBBI"][0]
    rows = []
    for icao, (df, n_spikes) in data.items():
        for y in YEARS:
            obbi_off = obbi[obbi["year"] != y].groupby("hour")["bias"].mean()
            own_off = df[df["year"] != y].groupby("hour")["bias"].mean()
            t = df[df["year"] == y]
            transfer = t["era5"] - t["hour"].map(obbi_off) - t["obs"]
            rows.append({
                "station": icao, "year": y,
                "raw": rmse(t["bias"]),
                "transfer": rmse(transfer),
                "local": rmse(t["era5"] - t["hour"].map(own_off) - t["obs"]),
                "transfer_bias": float(transfer.mean()),
            })
        print(f"{icao}: {len(df)} paired hours, {n_spikes} spike obs dropped "
              f"— {STATIONS[icao][3]}, cell land {STATIONS[icao][2]:.0%}")

    res = pd.DataFrame(rows)
    summary = res.groupby("station")[["raw", "transfer", "local", "transfer_bias"]].mean()
    summary["transfer_penalty"] = summary["transfer"] - summary["local"]
    print("\nmean over 10 held-out summers (RMSE C; transfer_bias + = overheats):")
    print(summary.loc[list(STATIONS)].round(2).to_string())

    # Where does the transferred correction go wrong? Mean error by hour, per station.
    print("\ntransfer error by hour (UTC; local = UTC+3), all summers pooled:")
    hod = {}
    for icao, (df, _) in data.items():
        if icao == "OBBI":
            continue
        off = obbi.groupby("hour")["bias"].mean()
        hod[icao] = (df["era5"] - df["hour"].map(off) - df["obs"]).groupby(df["hour"]).mean()
    print(pd.DataFrame(hod).round(1).T.to_string())


if __name__ == "__main__":
    main()
