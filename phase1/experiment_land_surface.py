"""E18 — Why does ERA5's Doha box run hotter? ERA5's land description + dewpoint + timing.

E17 showed ERA5's Doha box runs 2 C hotter on summer afternoons than its
Dhahran box, despite similar land fractions (57% vs 50%), and 6 C hotter than
its OBBI box. This compares, for the three E14 cells:

  1. static land description: land fraction, high/low vegetation, soil type, height
  2. afternoon energy budget (JJA 2023): soil moisture, sensible heat (warms the
     air) and latent heat (evaporates water), 10 m wind
  3. dewpoint, ERA5 box vs each station's own reports (afternoon and night)
  4. station report timing: which minutes past the hour each station reports
     (an offset could shift values when snapped to ERA5's top-of-hour grid)

Diagnostic, one summer only (JJA 2023), 4 afternoon + 4 night hours per day.
All three cells are read from the same whole-globe chunk, so one download
serves every station. ERA5 fluxes are hourly accumulations in J m-2, positive
DOWNWARD; we print upward W m-2 (heat leaving the ground) = -value / 3600.

Run:  .venv/bin/python -m phase1.experiment_land_surface
"""

import io
import time
import pathlib
import numpy as np
import pandas as pd
import requests
import xarray as xr

from phase1.experiment_transfer import STATIONS
from phase0.fetch_obbi_metar import MESONET_URL

ARCO_URL = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
CACHE = pathlib.Path("phase1/cache")
YEAR = 2023
AFTERNOON_UTC = [10, 11, 12, 13]   # 13-16 local
NIGHT_UTC = [22, 23, 0, 1]         # 01-04 local
STATIC = ["land_sea_mask", "high_vegetation_cover", "low_vegetation_cover",
          "soil_type", "geopotential_at_surface"]
DYNAMIC = ["2m_dewpoint_temperature", "volumetric_soil_water_layer_1",
           "surface_sensible_heat_flux", "surface_latent_heat_flux",
           "10m_u_component_of_wind", "10m_v_component_of_wind"]
# ERA5 soil_type codes
SOIL = {0: "none/water", 1: "coarse", 2: "medium", 3: "medium-fine", 4: "fine",
        5: "very fine", 6: "organic", 7: "tropical organic"}


def era5_cells() -> xr.Dataset:
    """Static fields + afternoon/night dynamic fields at the three cells (cached)."""
    out = CACHE / f"era5_land_surface_3cells_jja_{YEAR}.nc"
    if out.exists():
        return xr.open_dataset(out).load()
    ds = xr.open_zarr(ARCO_URL, storage_options={"token": "anon"}, chunks=None)
    names = list(STATIONS)
    pick = dict(latitude=xr.DataArray([STATIONS[s][0] for s in names], dims="station"),
                longitude=xr.DataArray([STATIONS[s][1] for s in names], dims="station"))
    hours = pd.date_range(f"{YEAR}-06-01", f"{YEAR}-08-31 23:00", freq="h")
    hours = hours[hours.hour.isin(AFTERNOON_UTC + NIGHT_UTC)]
    parts = {}
    for v in STATIC:
        parts[v] = ds[v].sel(time=f"{YEAR}-07-01T00:00").sel(**pick).load().drop_vars("time")
    for v in DYNAMIC:
        t0 = time.time()
        parts[v] = ds[v].sel(time=hours).sel(**pick).load()
        print(f"  {v}: {len(hours)} hours in {time.time()-t0:.0f}s", flush=True)
    res = xr.Dataset(parts).assign_coords(station=names)
    res.to_netcdf(out)
    return res


def station_obs(icao: str) -> pd.DataFrame:
    """Raw METAR temp + dewpoint with exact report times, JJA YEAR (cached)."""
    out = CACHE / f"{icao.lower()}_raw_tmp_dwp_jja_{YEAR}.csv"
    if not out.exists():
        params = {"station": icao, "data": ["tmpc", "dwpc"],
                  "year1": YEAR, "month1": 6, "day1": 1,
                  "year2": YEAR, "month2": 9, "day2": 1,
                  "tz": "Etc/UTC", "format": "onlycomma", "latlon": "no",
                  "missing": "M", "trace": "T", "direct": "no"}
        for attempt in range(5):
            r = requests.get(MESONET_URL, params=params, timeout=120)
            if r.status_code != 429:
                break
            time.sleep(10 * (attempt + 1))
        r.raise_for_status()
        out.write_text(r.text)
        time.sleep(2)
    df = pd.read_csv(out, na_values=["M", "T"])
    df["valid"] = pd.to_datetime(df["valid"], utc=True)
    return df.dropna(subset=["tmpc", "dwpc"])


def main() -> None:
    e = era5_cells()
    names = list(STATIONS)

    print("\n1. ERA5's static description of each cell")
    print(f"{'':6}{'land':>6}{'hi-veg':>8}{'lo-veg':>8}{'height m':>10}  soil type")
    for s in names:
        c = e.sel(station=s)
        soil = SOIL.get(int(round(float(c["soil_type"]))), "?")
        print(f"{s:6}{float(c['land_sea_mask']):6.0%}{float(c['high_vegetation_cover']):8.2f}"
              f"{float(c['low_vegetation_cover']):8.2f}"
              f"{float(c['geopotential_at_surface'])/9.80665:10.0f}  {soil}")

    aft = e.where(e["time"].dt.hour.isin(AFTERNOON_UTC), drop=True)
    print("\n2. ERA5 afternoon energy budget, 13-16 local, JJA 2023 mean")
    print(f"{'':6}{'soil water':>11}{'sensible W/m2':>15}{'latent W/m2':>13}"
          f"{'wind m/s':>10}{'from deg':>9}")
    for s in names:
        c = aft.sel(station=s)
        u, v = float(c["10m_u_component_of_wind"].mean()), float(c["10m_v_component_of_wind"].mean())
        print(f"{s:6}{float(c['volumetric_soil_water_layer_1'].mean()):11.3f}"
              f"{-float(c['surface_sensible_heat_flux'].mean())/3600:15.0f}"
              f"{-float(c['surface_latent_heat_flux'].mean())/3600:13.0f}"
              f"{np.hypot(u, v):10.1f}{(np.degrees(np.arctan2(-u, -v)) % 360):9.0f}")

    print("\n3. Dewpoint, deg C: ERA5 box / station (JJA 2023 mean)")
    print(f"{'':6}{'afternoon 13-16 local':>24}{'night 01-04 local':>22}")
    obs = {}
    for s in names:
        o = station_obs(s)
        obs[s] = o
        row = []
        for hrs in (AFTERNOON_UTC, NIGHT_UTC):
            ed = float(e["2m_dewpoint_temperature"].sel(station=s)
                       .where(e["time"].dt.hour.isin(hrs), drop=True).mean()) - 273.15
            od = float(o.loc[o["valid"].dt.hour.isin(hrs), "dwpc"].mean())
            row.append(f"{ed:7.1f} / {od:5.1f}")
        print(f"{s:6}{row[0]:>24}{row[1]:>22}")

    print("\n4. Station report timing: share of reports by minute past the hour")
    for s, o in obs.items():
        mins = o["valid"].dt.minute.value_counts(normalize=True).head(3)
        print(f"{s:6}" + "  ".join(f":{m:02d} {p:.0%}" for m, p in mins.items()))


if __name__ == "__main__":
    main()
