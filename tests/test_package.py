"""Offline tests for the bowg package: no network, synthetic data only.

Run:  .venv/bin/python -m unittest discover -s tests -v
"""

import pathlib
import tempfile
import unittest
from unittest import mock

import numpy as np
import pandas as pd
import xarray as xr

import bowg
from bowg import correction, era5, stations


def synthetic_summers(years, offsets_c):
    """Hourly JJA times, a thermometer reading, and ERA5 = obs + offset[UTC hour]."""
    t = pd.DatetimeIndex(np.concatenate([
        pd.date_range(f"{y}-06-01", f"{y}-08-31 23:00", freq="h", tz="UTC") for y in years]))
    rng = np.random.default_rng(0)
    obs = pd.Series(35 + 5 * np.sin(2 * np.pi * (t.hour - 6) / 24)
                    + rng.normal(0, 0.5, len(t)), index=t)
    era = obs + np.asarray(offsets_c)[t.hour]
    return era, obs


class GridTest(unittest.TestCase):
    def test_nearest_cell_matches_known_stations(self):
        self.assertEqual(era5.nearest_cell(26.270, 50.633), (26.25, 50.75))   # OBBI
        self.assertEqual(era5.nearest_cell(4.192, 73.529), (4.25, 73.5))      # VRMM
        self.assertEqual(era5.nearest_cell(35.857, 14.478), (35.75, 14.5))    # LMML

    def test_cache_names_match_the_experiment_caches(self):
        c = pathlib.Path("phase1/cache")
        self.assertEqual(era5.cache_path(2023, 26.25, 50.75, c).name,
                         "era5_cell_26.25N_50.75E_jja_2023.nc")
        self.assertEqual(stations.cache_path(2023, "OBBI", c).name, "obbi_jja_2023.csv")

    def test_off_grid_point_rejected(self):
        with self.assertRaises(ValueError):
            era5.pull(26.27, 50.63, [2023], cache=pathlib.Path(tempfile.mkdtemp()))


class CorrectionTest(unittest.TestCase):
    def setUp(self):
        self.offsets = -3 * np.sin(np.pi * np.arange(24) / 24)   # cool by day, 0 at 00 UTC
        era, obs = synthetic_summers(range(2016, 2021), self.offsets)
        self.df = correction.pair(era, obs, tz="Asia/Bahrain")

    def test_fit_recovers_offsets(self):
        np.testing.assert_allclose(correction.fit(self.df).values, self.offsets, atol=1e-9)

    def test_apply_removes_bias(self):
        fixed = correction.apply(self.df["era5"], correction.fit(self.df))
        self.assertLess(correction.rmse(fixed - self.df["obs"]), 1e-9)

    def test_local_hour_uses_time_zone(self):
        row = self.df.iloc[0]
        self.assertEqual(row["local_hour"], (row["hour"] + 3) % 24)

    def test_leave_one_year_out_beats_raw_and_flat(self):
        r = correction.leave_one_year_out(self.df)
        self.assertEqual(list(r.index), [2016, 2017, 2018, 2019, 2020])
        self.assertTrue((r["hour_of_day"] < r["flat"]).all())
        self.assertTrue((r["flat"] < r["raw"]).all())


class SpikeTest(unittest.TestCase):
    def test_single_spike_dropped(self):
        t = pd.date_range("2023-07-01", periods=24, freq="h", tz="UTC")
        s = pd.Series(35.0, index=t)
        s.iloc[10] = 56.0
        clean, n = stations.drop_spikes(s)
        self.assertEqual(n, 1)
        self.assertNotIn(t[10], clean.index)


class CheckStationTest(unittest.TestCase):
    """check_station end to end on a pre-filled cache: nothing is downloaded."""

    def test_report_from_cache(self):
        cache = pathlib.Path(tempfile.mkdtemp())
        offsets = np.where((np.arange(24) >= 8) & (np.arange(24) <= 12), -5.0, -0.5)
        years = range(2020, 2023)
        era, obs = synthetic_summers(years, offsets)
        for y in years:
            sel = era.index.year == y
            xr.DataArray(era[sel].values + 273.15, dims="time",
                         coords={"time": era.index[sel].tz_localize(None)},
                         name="t2m_era5_K").to_netcdf(era5.cache_path(y, 26.25, 50.75, cache))
            obs[obs.index.year == y].rename("t2m_test_C").to_csv(
                stations.cache_path(y, "TEST", cache))
        meta = {"id": "TEST", "name": "Test", "country": "BH", "lat": 26.27,
                "lon": 50.63, "elevation_m": 2, "tz": "Asia/Bahrain", "archive_begin": None}
        with mock.patch.object(stations, "info", return_value=meta), \
             mock.patch.object(stations, "fetch", side_effect=AssertionError("network")), \
             mock.patch.object(era5, "_pull_cds", side_effect=AssertionError("network")):
            r = bowg.check_station("TEST", years, cache=cache, verbose=False)
        s = r["summary"]
        self.assertEqual(r["cell"], {"lat": 26.25, "lon": 50.75})
        self.assertEqual(s["summers"], 3)
        self.assertAlmostEqual(s["afternoon_bias"], -5.0, places=6)   # 08-12 UTC = 11-15 local
        self.assertLess(s["corrected_rmse"], 1e-6)
        self.assertIn("TEST", bowg.report(r))


if __name__ == "__main__":
    unittest.main()
