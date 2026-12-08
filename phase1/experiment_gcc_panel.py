"""E26 / E27 — Station panel: what predicts ERA5's summer error?

E14 found the cell's land share doesn't predict the bias in a straight line
(Dhahran 50% cool-biased, Doha 57% nearly unbiased). Two candidate explanations:
  * the land/water switch: ECMWF treats a grid box as water if it is 50% land or
    less, so cells either side of 0.5 behave differently (E23 addendum);
  * the real day-night swing: ERA5's sea-like cells barely move, so the error
    tracks how much the real place swings (E25).
This screens 15 GCC + Bahrain stations, plus Singapore (E27) and the E24/E25
islands for comparison, over JJA 2023-2025, and reports for each: raw error,
afternoon and night bias, the real and ERA5 day-night ranges, ERA5's land share
(and whether the model treats it as water), and distance to the real coast.

Inputs (cached per summer; ERA5 cell = nearest 0.25 deg grid point):
  .venv/bin/python phase1/_pull_training_era5.py 2023 2025 <CELL_LAT> <CELL_LON>
  .venv/bin/python phase0/fetch_obbi_metar.py 2023 2025 <ICAO>
ERA5 land-sea mask is read once from ARCO and cached; the coastline is Natural
Earth 10 m land (cached by experiment_sst_coastal.py, downloaded if missing).
Run:  .venv/bin/python -m phase1.experiment_gcc_panel
"""

import json

import numpy as np
import pandas as pd
import requests
import xarray as xr

from phase1._pull_training_era5 import ARCO_URL, CACHE, cache_path as era5_path
from phase0.fetch_obbi_metar import cache_path as obs_path

YEARS = range(2023, 2026)
SPIKE_C = 6.0
NE_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/"
          "geojson/ne_10m_land.geojson")
# ICAO: (station lat, lon, ERA5 cell lat, lon, UTC offset h, group, name)
STATIONS = {
    "OBBI": (26.270, 50.633, 26.25, 50.75, 3, "coast", "Bahrain (Muharraq)"),
    "OEDR": (26.265, 50.152, 26.25, 50.25, 3, "coast", "Dhahran / Khobar"),
    "OKKK": (29.217, 47.983, 29.25, 48.00, 3, "coast", "Kuwait airport"),
    "OTHH": (25.275, 51.608, 25.25, 51.50, 3, "coast", "Doha Hamad"),
    "OMAA": (24.433, 54.651, 24.50, 54.75, 4, "coast", "Abu Dhabi"),
    "OMDB": (25.254, 55.366, 25.25, 55.25, 4, "coast", "Dubai"),
    "OOMS": (23.593, 58.284, 23.50, 58.25, 4, "coast", "Muscat"),
    "OEJN": (21.660, 39.122, 21.75, 39.00, 3, "coast", "Jeddah (Red Sea)"),
    "OEDF": (26.433, 49.800, 26.50, 49.75, 3, "interior", "Dammam KFIA"),
    "OEAH": (25.285, 49.485, 25.25, 49.50, 3, "interior", "Al-Ahsa"),
    "OERK": (24.925, 46.721, 25.00, 46.75, 3, "interior", "Riyadh KKIA"),
    "OEGS": (26.303, 43.774, 26.25, 43.75, 3, "interior", "Qassim"),
    "OMAL": (24.262, 55.609, 24.25, 55.50, 4, "interior", "Al Ain"),
    "WSSS": (1.367, 103.983, 1.25, 104.00, 8, "other", "Singapore Changi (E27)"),
    "VRMM": (4.192, 73.529, 4.25, 73.50, 5, "other", "Maldives Malé (E24)"),
    "LMML": (35.857, 14.478, 35.75, 14.50, 2, "other", "Malta Luqa (E25)"),
}
# The line inland from the Gulf coast (E26).
TRANSECT = ["OEDR", "OEDF", "OEAH", "OERK"]


def land_share() -> dict[str, float]:
    """ERA5 land-sea mask at each station's cell (cached)."""
    out = CACHE / "panel_lsm.json"
    have = json.loads(out.read_text()) if out.exists() else {}
    if all(k in have for k in STATIONS):
        return have
    lsm = xr.open_zarr(ARCO_URL, storage_options={"token": "anon"},
                       chunks=None)["land_sea_mask"].sel(time="2023-07-01T00")
    for k, (_, _, clat, clon, *_) in STATIONS.items():
        have[k] = float(lsm.sel(latitude=clat, longitude=clon).load())
    out.write_text(json.dumps(have, indent=1))
    return have


def coast_km() -> dict[str, float]:
    """Distance from each station to the nearest Natural Earth 10 m coastline vertex."""
    path = CACHE / "ne" / "ne_10m_land.geojson"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(requests.get(NE_URL, timeout=300).content)
    pts = []
    for f in json.loads(path.read_text())["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            for ring in poly:
                pts.extend(ring)
    pts = np.radians(np.array(pts)[:, ::-1])          # (lat, lon) radians
    out = {}
    for k, (lat, lon, *_) in STATIONS.items():
        la, lo = np.radians(lat), np.radians(lon)
        near = (np.abs(pts[:, 0] - la) < 0.1) & (np.abs(pts[:, 1] - lo) < 0.1)
        p = pts[near] if near.any() else pts
        h = (np.sin((p[:, 0] - la) / 2) ** 2
             + np.cos(la) * np.cos(p[:, 0]) * np.sin((p[:, 1] - lo) / 2) ** 2)
        out[k] = float((2 * 6371 * np.arcsin(np.sqrt(h))).min())
    return out


def load(icao: str) -> tuple[pd.DataFrame, int]:
    _, _, clat, clon, utc_off, *_ = STATIONS[icao]
    era5 = xr.concat([xr.open_dataarray(era5_path(y, clat, clon)).load() for y in YEARS],
                     dim="time")
    e = pd.Series(era5.values - 273.15, index=pd.to_datetime(era5["time"].values, utc=True))
    o = pd.concat([pd.read_csv(obs_path(y, icao), index_col=0).iloc[:, 0] for y in YEARS])
    o.index = pd.to_datetime(o.index, utc=True)
    spikes = (o - o.rolling("5h", center=True).median()).abs() > SPIKE_C
    df = pd.DataFrame({"era5": e, "obs": o[~spikes]}).dropna()
    df["bias"] = df["era5"] - df["obs"]
    df["local_hour"] = (df.index.hour + utc_off) % 24
    return df, int(spikes.sum())


def main() -> None:
    land, coast = land_share(), coast_km()
    rows, by_hour = [], {}
    for icao, (*_, group, name) in STATIONS.items():
        df, n_spikes = load(icao)
        hod = df.groupby("local_hour")
        bias_h, obs_h, era_h = hod["bias"].mean(), hod["obs"].mean(), hod["era5"].mean()
        by_hour[icao] = bias_h
        rows.append({
            "station": icao, "group": group, "name": name,
            "land": land[icao], "model_sees": "water" if land[icao] <= 0.5 else "land",
            "coast_km": coast[icao], "hours": len(df), "spikes": n_spikes,
            "raw_rmse": float(np.sqrt((df["bias"] ** 2).mean())),
            "bias_pm": float(bias_h.loc[12:15].mean()),       # 12:00-15:00 local
            "bias_night": float(bias_h.loc[0:5].mean()),      # 00:00-05:00 local
            "obs_range": float(obs_h.max() - obs_h.min()),
            "era5_range": float(era_h.max() - era_h.min()),
        })
    res = pd.DataFrame(rows).set_index("station")
    pd.set_option("display.width", 200)
    print("JJA 2023-2025, °C (bias = ERA5 - obs; range = mean-day max - min; "
          "coast = km to Natural Earth coastline):")
    print(res.round(2).to_string())

    gcc = res[res["group"] != "other"]
    print("\nGCC + Bahrain, mean by how ERA5 treats the cell:")
    print(gcc.groupby("model_sees")[["raw_rmse", "bias_pm", "bias_night",
                                     "obs_range", "era5_range"]].mean().round(2).to_string())
    print("\nGCC + Bahrain, mean by group:")
    print(gcc.groupby("group")[["raw_rmse", "bias_pm", "bias_night"]].mean().round(2).to_string())

    allst = res.assign(water=(res["model_sees"] == "water").astype(float),
                       range_gap=res["obs_range"] - res["era5_range"])
    print("\nCorrelation with raw RMSE / afternoon bias, all 16 stations (Pearson r):")
    for col in ["land", "water", "coast_km", "obs_range", "range_gap"]:
        print(f"  {col:10s}  rmse r={allst['raw_rmse'].corr(allst[col]):+.2f}   "
              f"pm-bias r={allst['bias_pm'].corr(allst[col]):+.2f}")

    print("\nCoast-to-interior line:")
    print(res.loc[TRANSECT, ["name", "coast_km", "land", "raw_rmse", "bias_pm",
                             "bias_night"]].round(2).to_string())
    print("\nmean bias by LOCAL hour (ERA5 - obs, °C):")
    print(pd.DataFrame(by_hour).round(1).T.to_string())


if __name__ == "__main__":
    main()
