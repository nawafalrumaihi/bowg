"""Smoke test for the /point API. Confirms the reality correction actually fires
and pulls the sea-smeared ERA5 value toward the real Bahrain airport reading.

Run (after training):  .venv/bin/python phase1/smoke_test.py
"""

from fastapi.testclient import TestClient
from phase1.api import app

# 2023-07-19 13:00 UTC at OBBI itself (snaps to cell 26.25/50.75): E06 measured
# ERA5 ~35 C at OBBI's cell vs OBBI ~44 C.
T = "2023-07-19T13:00:00Z"
HOT = {"lat": 26.27, "lon": 50.63, "time": T}       # OBBI -> calibration cell
MANAMA = {"lat": 26.22, "lon": 50.59, "time": T}    # -> 26.25/50.50, transfer cell
RIFFA = {"lat": 26.13, "lon": 50.55, "time": T}     # -> 26.25/50.50, transfer cell
DOHA = {"lat": 25.29, "lon": 51.53, "time": T}      # Qatar: outside Bahrain domain
FAR = {"lat": 48.0, "lon": 2.0, "time": T}          # Paris: out of domain


def main() -> None:
    with TestClient(app) as c:
        r = c.get("/point", params=HOT).json()
        print("OBBI cell:", r)
        assert r["corrected_C"] is not None, "correction should apply at OBBI cell"
        assert r["corrected_C"] > r["raw_C"], "ERA5 is cool-biased; correction must warm it"
        assert 38 < r["corrected_C"] < 48, f"corrected {r['corrected_C']} not near reality"
        assert r["data_tier"] == "final", "2023 is final ERA5, not preliminary"
        assert (r["grid_cell"]["lat"], r["grid_cell"]["lon"]) == (26.25, 50.75), \
            "OBBI must snap to its own cell"
        assert r["correction"]["calibrated"] is True
        assert r["correction"]["uncertainty_rmse_C"] is not None

        # The bug fixed 2026-12-03: these returned corrected_C null.
        for name, q in (("Manama", MANAMA), ("Riffa", RIFFA)):
            m = c.get("/point", params=q).json()
            print(f"{name}:", m)
            assert m["corrected_C"] is not None, f"{name} is in Bahrain; must correct"
            assert m["correction"]["calibrated"] is False, "transfer, not calibrated"
            assert m["correction"]["uncertainty_rmse_C"] is None, \
                "no measured error off the calibration cell; must not claim one"

        # Season guard: summer-trained offsets must not be applied in January.
        w = c.get("/point", params={**HOT, "time": "2023-01-15T10:00:00Z"}).json()
        print("OBBI in January:", w)
        assert w["corrected_C"] is None, "no correction outside JJA"
        assert w["raw_C"] is not None, "raw still served out of season"

        d = c.get("/point", params=DOHA).json()
        assert d["corrected_C"] is None, "Doha is outside the Bahrain domain"

        f = c.get("/point", params=FAR).json()
        print("Out of domain:", f)
        assert f["corrected_C"] is None, "must not fake a correction outside calibration"

        bad = c.get("/point", params={**HOT, "time": "not-a-date"})
        assert bad.status_code == 422, "bad time should 422"

        # The ARCO time axis is pre-allocated to 2050; unwritten slots must 404,
        # never 200-with-nulls. Same for before ERA5 begins (1940).
        for t in ("2049-07-19T13:00:00Z", "1920-07-19T13:00:00Z"):
            hole = c.get("/point", params={**HOT, "time": t})
            assert hole.status_code == 404, f"{t} has no data; should 404"
            assert "availability" in hole.json()["detail"], "404 should say what exists"

    print("\nOK — calibrated at OBBI, transferred across Bahrain, abstains elsewhere, "
          "summer only, validates input, "
          "refuses times with no data.")


if __name__ == "__main__":
    main()
