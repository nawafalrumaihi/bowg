"""E28 — The Maldives' cold nights: ERA5's sea air, or the VRMM site?

E24 found ERA5 2 m temperature ~1 °C colder than the VRMM (Velana, Malé)
thermometer at every night hour, JJA 2016-2025. Is that ERA5's air over the
Maldives sea running cool (then other Maldives airports show it too), or
something about VRMM (runway, reclaimed land, Malé / Hulhumalé next door)?

  1. Other stations, same years: Gan (VRMG) and Hanimaadhoo (VRMH); hour-of-day
     bias vs VRMM. IEM lists Gan from 2019, but its JJA record is only a handful
     of obs per summer until 2024 (2019: 3, 2020: 4, 2021: 0, 2022-23: 1), so
     both comparisons use JJA 2024-2025.
  2. VRMM night bias by year (a trend would point to the site changing).
  3. Thermometer vs sea: ERA5 sea-surface temperature at each cell. Is the
     night thermometer warmer than the sea while ERA5's 2 m air sits below its
     own SST?
  4. Wet vs dry nights (ERA5 total precipitation at the cell).

Night = local 21:00-05:00, midday = local 11:00-14:00; local = UTC+5.
Bias = ERA5 - thermometer. Same spike QC as E14/E24. METAR temperatures at
these stations are whole °C.

Inputs (cached per summer under phase1/cache/):
  .venv/bin/python phase0/fetch_obbi_metar.py 2016 2025 VRMM
  .venv/bin/python phase0/fetch_obbi_metar.py 2024 2025 VRMG
  .venv/bin/python phase0/fetch_obbi_metar.py 2024 2025 VRMH
  .venv/bin/python phase1/_pull_training_era5.py 2016 2025 4.25 73.50
  .venv/bin/python phase1/_pull_training_era5.py 2024 2025 -0.75 73.25
  .venv/bin/python phase1/_pull_training_era5.py 2024 2025 6.75 73.25
  ERA5 SST and precipitation are pulled by this script on first run
  (or ahead of time: --pull ICAO FIRST LAST).
Run:  .venv/bin/python -m phase1.experiment_maldives_night
"""

import sys
import time
import pathlib
import numpy as np
import pandas as pd
import xarray as xr

from phase1._pull_training_era5 import ARCO_URL, cache_path as era5_path
from phase0.fetch_obbi_metar import cache_path as obs_path

CACHE = pathlib.Path("phase1/cache")
SPIKE_C = 6.0
UTC_OFF = 5
NIGHT = [21, 22, 23, 0, 1, 2, 3, 4, 5]
MIDDAY = [11, 12, 13, 14]
WET_MM, DRY_MM = 1.0, 0.1          # night total at the cell, mm
# ICAO: (ERA5 cell lat, lon, ERA5 land fraction, years, note)
STATIONS = {
    "VRMM": (4.25, 73.50, 0.00, range(2016, 2026), "Velana / Male, Hulhule"),
    "VRMG": (-0.75, 73.25, 0.00, range(2024, 2026), "Gan, Addu atoll"),
    "VRMH": (6.75, 73.25, 0.01, range(2024, 2026), "Hanimaadhoo"),
}


def sea_path(year: int, lat: float, lon: float) -> pathlib.Path:
    return CACHE / f"era5_sst_tp_cell_{lat:.2f}N_{lon:.2f}E_jja_{year}.nc"


def pull_sea(icao: str, first: int, last: int) -> None:
    """Cache ERA5 SST (K) and total precipitation (m/h) at the station's cell."""
    lat, lon = STATIONS[icao][:2]
    ds = xr.open_zarr(ARCO_URL, storage_options={"token": "anon"}, chunks=None)
    for yr in range(first, last + 1):
        out = sea_path(yr, lat, lon)
        if out.exists():
            continue
        t0 = time.time()
        sub = (ds[["sea_surface_temperature", "total_precipitation"]]
               .sel(latitude=lat, longitude=lon, method="nearest")
               .sel(time=slice(f"{yr}-06-01", f"{yr}-08-31")).load())
        tmp = out.with_suffix(".part")      # write-then-rename: no half files
        sub.to_netcdf(tmp)
        tmp.rename(out)
        print(f"{icao} SST+tp JJA {yr}: {sub.sizes['time']} hrs in "
              f"{time.time() - t0:.0f}s -> {out}", flush=True)


def load(icao: str) -> pd.DataFrame:
    lat, lon, _, years, _ = STATIONS[icao]
    years = [y for y in years if obs_path(y, icao).exists()]
    era5 = xr.concat([xr.open_dataarray(era5_path(y, lat, lon)).load() for y in years],
                     dim="time")
    e = pd.Series(era5.values - 273.15, index=pd.to_datetime(era5["time"].values, utc=True))
    o = pd.concat([pd.read_csv(obs_path(y, icao), index_col=0).iloc[:, 0] for y in years])
    o.index = pd.to_datetime(o.index, utc=True)
    spikes = (o - o.rolling("5h", center=True).median()).abs() > SPIKE_C
    df = pd.DataFrame({"era5": e, "obs": o[~spikes]})
    pull_sea(icao, min(years), max(years))
    sea = xr.concat([xr.open_dataset(sea_path(y, lat, lon)).load() for y in years], dim="time")
    st = pd.to_datetime(sea["time"].values, utc=True)
    df["sst"] = pd.Series(sea["sea_surface_temperature"].values - 273.15, index=st)
    df["tp_mm"] = pd.Series(sea["total_precipitation"].values * 1000, index=st)
    df = df.dropna(subset=["era5", "obs"])
    df["bias"] = df["era5"] - df["obs"]
    df["year"] = df.index.year
    df["local_hour"] = (df.index.hour + UTC_OFF) % 24
    # the night that starts at local 21:00 belongs to that evening's date
    local = df.index + pd.Timedelta(hours=UTC_OFF)
    df["night_of"] = (local - pd.Timedelta(hours=6)).date
    df["is_night"] = df["local_hour"].isin(NIGHT)
    return df


def rmse(x: pd.Series) -> float:
    return float(np.sqrt(np.mean(x ** 2)))


def summary(df: pd.DataFrame) -> dict:
    n = df[df["is_night"]]
    return {
        "years": f"{df['year'].min()}-{df['year'].max()} ({df['year'].nunique()})",
        "paired_h": len(df),
        "night_bias": n["bias"].mean(),
        "midday_bias": df[df["local_hour"].isin(MIDDAY)]["bias"].mean(),
        "raw_rmse": rmse(df["bias"]),
        "night_obs": n["obs"].mean(),
        "night_era5": n["era5"].mean(),
        "night_sst": n["sst"].mean(),
    }


def main() -> None:
    if len(sys.argv) == 5 and sys.argv[1] == "--pull":
        pull_sea(sys.argv[2].upper(), int(sys.argv[3]), int(sys.argv[4]))
        return
    data = {}
    for icao, (lat, lon, land, _, note) in STATIONS.items():
        df = load(icao)
        frac = float((df["obs"] % 1 != 0).mean())
        print(f"{icao}: {note}; cell {lat}/{lon}, land {land:.0%}; {len(df)} paired hours; "
              f"non-whole-degree obs {frac:.1%}")
        data[icao] = df

    print("\n1. Each station over its own years (°C; bias = ERA5 - obs; night local 21-05, "
          "midday 11-14):")
    print(pd.DataFrame({k: summary(v) for k, v in data.items()}).T.round(2).to_string())

    for first, last, names in [(2024, 2025, ["VRMM", "VRMG", "VRMH"])]:
        sub = {k: data[k][data[k]["year"].between(first, last)] for k in names}
        print(f"\n   Same years, JJA {first}-{last}:")
        print(pd.DataFrame({k: summary(v) for k, v in sub.items()}).T.round(2).to_string())
        print("   mean bias by LOCAL hour:")
        print(pd.DataFrame({k: v.groupby("local_hour")["bias"].mean() for k, v in sub.items()})
              .round(1).T.to_string())

    # For each overlapping year: VRMM vs VRMG night bias (do they move together?)
    vm, vg = data["VRMM"], data["VRMG"]
    yy = pd.DataFrame({
        "VRMM_night_bias": vm[vm["is_night"]].groupby("year")["bias"].mean(),
        "VRMM_night_obs": vm[vm["is_night"]].groupby("year")["obs"].mean(),
        "VRMM_night_era5": vm[vm["is_night"]].groupby("year")["era5"].mean(),
        "VRMM_night_sst": vm[vm["is_night"]].groupby("year")["sst"].mean(),
        "VRMM_night_h": vm[vm["is_night"]].groupby("year").size(),
        "VRMG_night_bias": vg[vg["is_night"]].groupby("year")["bias"].mean(),
        "VRMG_night_h": vg[vg["is_night"]].groupby("year").size(),
    })
    print("\n2. Night (local 21-05) by year, °C:")
    print(yy.round(2).to_string())
    nb = yy["VRMM_night_bias"]
    slope = np.polyfit(nb.index.values, nb.values, 1)[0]
    print(f"   VRMM night-bias trend: {slope * 10:+.2f} °C/decade "
          f"(10 points; year-to-year sd {nb.std():.2f})")

    print("\n3. Night means vs ERA5 SST at the cell, °C:")
    rows = {}
    for k, df in data.items():
        n = df[df["is_night"]]
        rows[k] = {"obs": n["obs"].mean(), "era5_t2m": n["era5"].mean(), "era5_sst": n["sst"].mean(),
                   "obs-sst": (n["obs"] - n["sst"]).mean(),
                   "t2m-sst": (n["era5"] - n["sst"]).mean(),
                   "day_obs-sst": (df[df["local_hour"].isin(MIDDAY)]["obs"]
                                   - df[df["local_hour"].isin(MIDDAY)]["sst"]).mean()}
    print(pd.DataFrame(rows).T.round(2).to_string())

    print(f"\n4. Wet vs dry nights (ERA5 night total at the cell: wet > {WET_MM} mm, "
          f"dry < {DRY_MM} mm):")
    rows = {}
    for k, df in data.items():
        n = df[df["is_night"]]
        tot = n.groupby("night_of")["tp_mm"].sum()
        kind = pd.Series(np.where(tot > WET_MM, "wet", np.where(tot < DRY_MM, "dry", "mid")),
                         index=tot.index)
        n = n.assign(kind=n["night_of"].map(kind))
        g = n.groupby("kind")
        for kd in ["dry", "mid", "wet"]:
            if kd in g.groups:
                x = g.get_group(kd)
                rows[(k, kd)] = {"nights": x["night_of"].nunique(), "bias": x["bias"].mean(),
                                 "obs": x["obs"].mean(), "era5_t2m": x["era5"].mean(),
                                 "era5_sst": x["sst"].mean()}
    print(pd.DataFrame(rows).T.round(2).to_string())


if __name__ == "__main__":
    main()
