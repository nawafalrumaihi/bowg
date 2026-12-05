"""Offline tests for the /point API and the trained model file.

No network: the live ARCO-ERA5 store is replaced by a small synthetic grid, so
these tests check BOWG's own logic (domain, season guard, calibrated vs
transferred, no-data handling, input validation) quickly and reliably in CI.
The live end-to-end check is `phase1/smoke_test.py` (needs internet).

Run:  .venv/bin/python -m unittest discover -s tests -v
"""

import json
import unittest

import numpy as np
import pandas as pd
import xarray as xr
from fastapi.testclient import TestClient

from phase1 import api

RAW_K = 308.15  # 35.0 C everywhere in the synthetic grid
LATS = [48.0, 26.5, 26.25, 26.0, 25.75, 25.5, 25.25]
LONS = [2.0, 50.25, 50.5, 50.75, 51.0, 51.25, 51.5]
TIMES = pd.to_datetime([
    "1920-07-19T13:00",   # before ERA5 starts -> must 404
    "2023-01-15T10:00",   # winter -> season guard
    "2023-07-19T13:00",   # summer afternoon -> correction applies
    "2026-10-01T12:00",   # inside the preliminary (ERA5T) window
    "2049-07-19T13:00",   # pre-allocated, unwritten slot (NaN) -> must 404
])


def synthetic_state() -> dict:
    data = np.full((len(TIMES), len(LATS), len(LONS)), RAW_K)
    data[TIMES.year == 2049] = np.nan
    ds = xr.Dataset(
        {"2m_temperature": (("time", "latitude", "longitude"), data)},
        coords={"time": TIMES, "latitude": LATS, "longitude": LONS},
    )
    cov = {
        "start": pd.Timestamp("1940-01-01", tz="UTC"),
        "final_end": pd.Timestamp("2026-09-01", tz="UTC"),
        "era5t_end": pd.Timestamp("2026-11-30", tz="UTC"),
        "store_last_updated": "synthetic",
    }
    return {"ds": ds, "cov": cov, "model": json.loads(api.MODEL_PATH.read_text())}


T = "2023-07-19T13:00:00Z"
OBBI = {"lat": 26.27, "lon": 50.63, "time": T}
MANAMA = {"lat": 26.22, "lon": 50.59, "time": T}
DOHA = {"lat": 25.29, "lon": 51.53, "time": T}
PARIS = {"lat": 48.0, "lon": 2.0, "time": T}


class ModelFileTest(unittest.TestCase):
    def setUp(self):
        self.m = json.loads(api.MODEL_PATH.read_text())

    def test_has_24_hourly_offsets(self):
        self.assertEqual(sorted(int(h) for h in self.m["hour_offsets_C"]), list(range(24)))

    def test_summer_only_and_six_cell_domain(self):
        self.assertEqual(self.m["season_months"], [6, 7, 8])
        self.assertEqual(len(self.m["domain_cells"]), 6)
        self.assertEqual((self.m["grid_cell"]["lat"], self.m["grid_cell"]["lon"]), (26.25, 50.75))

    def test_stated_uncertainty_is_plausible(self):
        self.assertTrue(0.5 < self.m["uncertainty_rmse_C"] < 3.0)


class PointApiTest(unittest.TestCase):
    def setUp(self):
        api._state.clear()
        api._state.update(synthetic_state())
        self.c = TestClient(api.app)   # not used as a context manager: no live startup
        self.offsets = api._state["model"]["hour_offsets_C"]

    def get(self, **q):
        return self.c.get("/point", params=q)

    def test_landing_page_is_html(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/html", r.headers["content-type"])
        self.assertIn("Bahrain Open Weather Gateway", r.text)

    def test_landing_page_supports_head_and_preview_image(self):
        self.assertEqual(self.c.head("/").status_code, 200)
        r = self.c.get("/og.png")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["content-type"], "image/png")
        self.assertTrue(r.content.startswith(b"\x89PNG"))

    def test_info_describes_service(self):
        r = self.c.get("/info").json()
        self.assertIn("availability", r)
        self.assertIn("uncertainty_rmse_C", r)

    def test_calibrated_at_obbi_cell(self):
        r = self.get(**OBBI).json()
        self.assertEqual((r["grid_cell"]["lat"], r["grid_cell"]["lon"]), (26.25, 50.75))
        self.assertAlmostEqual(r["raw_C"], 35.0)
        self.assertAlmostEqual(r["corrected_C"], round(35.0 - self.offsets["13"], 2))
        self.assertGreater(r["corrected_C"], r["raw_C"])
        self.assertTrue(r["correction"]["calibrated"])
        self.assertIsNotNone(r["correction"]["uncertainty_rmse_C"])
        self.assertEqual(r["data_tier"], "final")

    def test_transfer_cell_claims_no_error(self):
        r = self.get(**MANAMA).json()
        self.assertIsNotNone(r["corrected_C"])
        self.assertFalse(r["correction"]["calibrated"])
        self.assertIsNone(r["correction"]["uncertainty_rmse_C"])

    def test_season_guard(self):
        r = self.get(**{**OBBI, "time": "2023-01-15T10:00:00Z"}).json()
        self.assertIsNone(r["corrected_C"])
        self.assertIsNotNone(r["raw_C"])
        self.assertNotIn("only only", r["correction"]["scope"])

    def test_no_correction_outside_bahrain(self):
        for q in (DOHA, PARIS):
            self.assertIsNone(self.get(**q).json()["corrected_C"])

    def test_preliminary_tier(self):
        r = self.get(**{**OBBI, "time": "2026-10-01T12:00:00Z"}).json()
        self.assertTrue(r["data_tier"].startswith("preliminary"))

    def test_bad_time_is_422(self):
        for bad in ("not-a-date", ""):
            self.assertEqual(self.get(**{**OBBI, "time": bad}).status_code, 422, bad)

    def test_times_without_data_are_404(self):
        for t in ("2049-07-19T13:00:00Z", "1920-07-19T13:00:00Z"):
            r = self.get(**{**OBBI, "time": t})
            self.assertEqual(r.status_code, 404, t)
            self.assertIn("availability", r.json()["detail"])


if __name__ == "__main__":
    unittest.main()
