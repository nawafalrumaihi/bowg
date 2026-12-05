"""E22 (marine O1) — Does ERA5 see Bahrain's coastal sea-surface temperature?

Compares, JJA 2016-2025, daily at 09 UTC, in a box around Bahrain:
  ERA5 SST   -- ARCO-ERA5 `sea_surface_temperature`, 0.25 deg cells
  MUR SST    -- GHRSST MUR L4 analysis (JPL/NASA), 0.01 deg, via NOAA ERDDAP
                (dataset jplMURSST41; see DECISIONS 2026-12-05)

1. Per ERA5 cell: ERA5 vs MUR averaged over the same cell footprint
   (bias, RMSE, day-to-day correlation), plus MUR's spread inside the cell.
2. Per MUR pixel: MUR minus the ERA5 value of the cell it sits in, binned by
   distance to land (land = where MUR has no data).

MUR has no land mask for Bahrain (it reports "sea" temperature over the
island), so Bahrain's islands are masked using Natural Earth 10 m land polygons
(public domain; see DECISIONS 2026-12-05). Saudi Arabia and Qatar are already
masked in MUR.

Both are foundation SSTs (no afternoon skin warming), so they are comparable.
Caches per summer under phase1/cache/ (gitignored). Only the box is sent.

Run:  .venv/bin/python -m phase1.experiment_sst_coastal
"""

import json
import time
import pathlib
import numpy as np
import pandas as pd
import requests
import xarray as xr

CACHE = pathlib.Path("phase1/cache")
YEARS = range(2016, 2026)
LAT0, LAT1, LON0, LON1 = 25.6, 26.7, 50.2, 51.0
ARCO_URL = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
ERDDAP = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/jplMURSST41.nc"
KM_PER_DEG = 111.2
NE_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/"
          "geojson/ne_10m_land.geojson")


def bahrain_polygons() -> list[np.ndarray]:
    """Natural Earth land rings lying entirely inside the box (Bahrain's islands)."""
    out = CACHE / "ne" / "ne_10m_land.geojson"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(NE_URL, timeout=300)
        r.raise_for_status()
        out.write_bytes(r.content)
    rings = []
    for f in json.loads(out.read_text())["features"]:
        g = f["geometry"]
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            ring = np.asarray(poly[0])
            if (ring[:, 0].min() > LON0 and ring[:, 0].max() < LON1
                    and ring[:, 1].min() > LAT0 and ring[:, 1].max() < LAT1):
                rings.append(ring)
    return rings


def inside(ring: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Even-odd ray casting: is each (x, y) inside the polygon ring?"""
    res = np.zeros(x.shape, bool)
    x0, y0 = ring[:-1, 0], ring[:-1, 1]
    x1, y1 = ring[1:, 0], ring[1:, 1]
    for a, b, c, d in zip(x0, y0, x1, y1):
        cross = (b > y) != (d > y)
        xi = a + (y - b) * (c - a) / np.where(d == b, np.inf, d - b)
        res ^= cross & (x < xi)
    return res


def era5_sst(year: int) -> xr.DataArray:
    out = CACHE / f"era5_sst_bahrain_box_jja_{year}.nc"
    if not out.exists():
        ds = xr.open_zarr(ARCO_URL, storage_options={"token": "anon"}, chunks=None)
        times = pd.date_range(f"{year}-06-01T09:00", f"{year}-08-31T09:00", freq="D")
        v = (ds["sea_surface_temperature"]
             .sel(latitude=slice(LAT1 + 0.25, LAT0 - 0.25), longitude=slice(LON0 - 0.25, LON1 + 0.25))
             .sel(time=times).load() - 273.15)
        tmp = out.with_suffix(".part")
        v.rename("sst_C").to_netcdf(tmp)
        tmp.rename(out)
    return xr.open_dataarray(out)


def mur_sst(year: int) -> xr.DataArray:
    out = CACHE / f"mur_sst_bahrain_box_jja_{year}.nc"
    if not out.exists():
        q = (f"?analysed_sst[({year}-06-01T09:00:00Z):1:({year}-08-31T09:00:00Z)]"
             f"[({LAT0}):1:({LAT1})][({LON0}):1:({LON1})]")
        for attempt in range(5):
            r = requests.get(ERDDAP + q, timeout=120)
            if r.status_code not in (429, 500, 502, 503):
                break
            time.sleep(20 * (attempt + 1))
        r.raise_for_status()
        tmp = out.with_suffix(".part")
        tmp.write_bytes(r.content)
        tmp.rename(out)
    da = xr.open_dataset(out)["analysed_sst"]
    return da.assign_coords(time=da.time.dt.floor("D"))


def distance_to_land_km(mask_sea: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    kx = KM_PER_DEG * np.cos(np.deg2rad(lat.mean()))
    land = np.c_[la[~mask_sea] * KM_PER_DEG, lo[~mask_sea] * kx]
    sea = np.c_[la[mask_sea] * KM_PER_DEG, lo[mask_sea] * kx]
    d = np.full(la.shape, np.nan)
    d[mask_sea] = np.sqrt(((sea[:, None, :] - land[None, :, :]) ** 2).sum(-1)).min(1)
    return d


def main() -> None:
    era = xr.concat([era5_sst(y) for y in YEARS], "time")
    era = era.assign_coords(time=era.time.dt.floor("D"))
    murs = []
    for y in YEARS:   # ERDDAP is sometimes down; score the summers we have, rerun later
        try:
            murs.append(mur_sst(y))
        except requests.RequestException as e:
            print(f"  MUR {y}: skipped ({type(e).__name__}); rerun later to fill in")
    mur = xr.concat(murs, "time")
    lo2, la2 = np.meshgrid(mur.longitude.values, mur.latitude.values)
    rings = bahrain_polygons()
    bh = np.zeros(lo2.shape, bool)
    for ring in rings:
        bh |= inside(ring, lo2, la2)
    print(f"Bahrain masked from Natural Earth: {len(rings)} islands, {bh.sum()} MUR pixels "
          f"(MUR's own mean there: {float(mur.mean('time').values[bh].mean()):.2f} C, i.e. fake 'sea')")
    mur = mur.where(~bh)
    days = np.intersect1d(era.time.values, mur.time.values)
    era, mur = era.sel(time=days), mur.sel(time=days)
    yrs = sorted(set(pd.DatetimeIndex(days).year))
    print(f"Days compared: {len(days)} (JJA {yrs[0]}-{yrs[-1]}, {len(yrs)} summers, 09 UTC)\n")

    mur_mean = mur.mean("time")
    sea = mur_mean.notnull().values
    print("1. Per ERA5 cell (deg C). ERA5 'no SST' = ERA5 treats the cell as land for SST.")
    print(f"{'cell':>13} {'MUR sea%':>8} {'ERA5':>6} {'MUR':>6} {'bias':>6} {'RMSE':>5} {'r':>5}  MUR spread in cell (p5-p95)")
    rows = []
    for la in era.latitude.values:
        for lo in era.longitude.values:
            box = mur.sel(latitude=slice(la - 0.125, la + 0.125), longitude=slice(lo - 0.125, lo + 0.125))
            if box.latitude.size == 0 or box.longitude.size == 0:
                continue
            frac = float(box.isel(time=0).notnull().mean())
            if frac == 0:
                continue
            m = box.mean(["latitude", "longitude"])
            e = era.sel(latitude=la, longitude=lo)
            p5, p95 = np.nanpercentile(box.mean("time").values, [5, 95])
            tag = f"{la:.2f}N {lo:.2f}E"
            if e.isnull().all():
                print(f"{tag:>13} {frac:8.0%} {'no SST':>6} {float(m.mean()):6.2f} {'':>6} {'':>5} {'':>5}  {p5:.1f}-{p95:.1f}")
                continue
            err = (e - m).values
            ea, ma = e.values - e.values.mean(), m.values - m.values.mean()
            r = float(np.corrcoef(ea, ma)[0, 1])
            rows.append(err)
            print(f"{tag:>13} {frac:8.0%} {float(e.mean()):6.2f} {float(m.mean()):6.2f} {np.mean(err):+6.2f} "
                  f"{np.sqrt(np.mean(err ** 2)):5.2f} {r:5.2f}  {p5:.1f}-{p95:.1f}")

    # 2. Pixel vs its own ERA5 cell, by distance to land
    dist = distance_to_land_km(sea, mur.latitude.values, mur.longitude.values)
    era_on_mur = era.mean("time").reindex(latitude=mur.latitude, longitude=mur.longitude,
                                          method="nearest", tolerance=0.13)
    diff = (mur_mean - era_on_mur).values
    print("\n2. Summer-mean MUR minus ERA5 (its own cell), by distance to land:")
    print(f"{'distance':>10} {'pixels':>7} {'mean':>6} {'p95':>6}   pixels in cells ERA5 has no SST for")
    for lo_, hi_ in [(0, 2), (2, 5), (5, 10), (10, 20), (20, 99)]:
        sel = sea & (dist >= lo_) & (dist < hi_)
        ok = sel & np.isfinite(diff)
        miss = sel & ~np.isfinite(diff)
        d = diff[ok]
        print(f"{lo_:>4}-{hi_:<3}km {ok.sum():7d} {np.mean(d):+6.2f} {np.percentile(d, 95):+6.2f}   "
              f"{miss.sum()} ({miss.sum() / max(sel.sum(), 1):.0%}), MUR mean there "
              f"{np.nanmean(mur_mean.values[miss]) if miss.any() else float('nan'):.2f}")

    hot = np.nanpercentile(mur_mean.values, 99)
    la_i, lo_i = np.where(mur_mean.values >= hot)
    print(f"\nWarmest 1% of MUR pixels (summer mean >= {hot:.2f} C): around "
          f"{mur.latitude.values[la_i].mean():.2f}N {mur.longitude.values[lo_i].mean():.2f}E, "
          f"mean distance to land {np.nanmean(dist[la_i, lo_i]):.1f} km")
    print(f"Box summer-mean range: MUR {np.nanmin(mur_mean):.2f}-{np.nanmax(mur_mean):.2f}, "
          f"ERA5 {float(era.mean('time').min()):.2f}-{float(era.mean('time').max()):.2f}")


if __name__ == "__main__":
    main()
