"""E23: does ERA5's land-sea mask put Bahrain's land where it really is?

For each of the six 0.25 deg ERA5 cells over Bahrain, compares:
  ERA5 land  -- ARCO-ERA5 `land_sea_mask` (read at a real timestamp; the 1900 floor is empty)
  Real land  -- share of the cell inside Bahrain's coastline, from geoBoundaries ADM0
                (OpenStreetMap-derived, includes reclaimed land), sampled on a 120 x 120 grid.

Cells are centred on their grid points (+/- 0.125 deg). Also writes the simplified outline and
both shares to phase1/cache/landing_map.json (gitignored), which the landing page's map is built from.

Run: .venv/bin/python -m phase1.experiment_coastline_vs_mask
"""
import json
import math
import pathlib
import urllib.request

import xarray as xr

ARCO_URL = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
GB_API = "https://www.geoboundaries.org/api/current/gbOpen/BHR/ADM0/"
CELLS = [(26.25, 50.5), (26.25, 50.75), (26.0, 50.5), (26.0, 50.75), (25.75, 50.5), (25.75, 50.75)]
STATION = (50.6336, 26.2708)  # OBBI, lon/lat
OUT = pathlib.Path(__file__).parent / "cache" / "landing_map.json"
N = 120  # samples per cell side


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "BOWG research script"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def outer_rings(geojson):
    g = geojson["features"][0]["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    return [[p[:2] for p in poly[0]] for poly in polys]  # Bahrain's ADM0 has no holes


def inside(x, y, ring):
    c = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def land_share(rings, lat, lon):
    boxes = [(min(p[0] for p in r), max(p[0] for p in r), min(p[1] for p in r), max(p[1] for p in r)) for r in rings]
    hit = 0
    for i in range(N):
        for j in range(N):
            x, y = lon - 0.125 + (i + 0.5) * 0.25 / N, lat - 0.125 + (j + 0.5) * 0.25 / N
            hit += any(b[0] <= x <= b[1] and b[2] <= y <= b[3] and inside(x, y, r) for r, b in zip(rings, boxes))
    return hit / (N * N)


def simplify(pts, eps):
    """Douglas-Peucker on an open polyline."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    L = math.hypot(x2 - x1, y2 - y1) or 1e-12
    d = [abs((y2 - y1) * p[0] - (x2 - x1) * p[1] + x2 * y1 - y2 * x1) / L for p in pts[1:-1]]
    i = max(range(len(d)), key=d.__getitem__) + 1
    return simplify(pts[: i + 1], eps)[:-1] + simplify(pts[i:], eps) if d[i - 1] > eps else [pts[0], pts[-1]]


def simplify_ring(ring, eps=0.0012):
    pts = ring[:-1]
    far = max(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - pts[0][0], pts[i][1] - pts[0][1]))
    out = simplify(pts[: far + 1], eps)[:-1] + simplify(pts[far:] + [pts[0]], eps)[:-1]
    return [[round(x, 4), round(y, 4)] for x, y in out]


def main():
    meta = fetch_json(GB_API)
    print(f"geoBoundaries BHR ADM0: source {meta['boundarySource']}, licence {meta['boundaryLicense']}, "
          f"source data {meta['sourceDataUpdateDate']}")
    full = outer_rings(fetch_json(meta["gjDownloadURL"]))
    simp = outer_rings(fetch_json(meta["simplifiedGeometryGeoJSON"]))

    ds = xr.open_zarr(ARCO_URL, storage_options={"token": "anon"}, chunks=None)
    lsm = ds["land_sea_mask"].sel(time="2023-07-01T00:00")

    cells = []
    print(f"\n{'cell':>14}  {'ERA5 land':>9}  {'real land':>9}")
    for lat, lon in CELLS:
        era5 = float(lsm.sel(latitude=lat, longitude=lon))
        real = land_share(full, lat, lon)
        cells.append({"lat": lat, "lon": lon, "sea": round(100 - 100 * era5),
                      "land_era5": round(100 * era5), "land_real": round(100 * real)})
        print(f"{lat:6.2f}N {lon:5.2f}E  {100 * era5:8.0f}%  {100 * real:8.0f}%")
    tot_e, tot_r = sum(c["land_era5"] for c in cells), sum(c["land_real"] for c in cells)
    print(f"\nTotal land over the six cells: ERA5 {tot_e / 100:.2f} cells, real {tot_r / 100:.2f} cells")

    rings = [r for r in (simplify_ring(r) for r in simp) if len(r) >= 4]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"cells": cells, "rings": rings, "station": list(STATION)}, separators=(",", ":")))
    print(f"wrote {OUT} ({len(rings)} rings, {sum(map(len, rings))} points)")


if __name__ == "__main__":
    main()
