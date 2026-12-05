"""Train BOWG's hour-of-day bias correction at OBBI's cell, multi-year (E15).

Pairs ARCO-ERA5 0.25 deg 2m temperature (sea-smeared) against OBBI station obs
(true air temp) and learns a per-hour-of-day mean-bias correction from JJA
summers. Validates by leave-one-year-out: for each summer, train on all the
others and test on it, giving one out-of-sample RMSE per year (and so a sense of
how much the error itself varies). The shipped model is then trained on every
summer. Saves the 24 offsets + validation to correction_obbi_hourofday.json --
the small, committed model artifact the API loads.

Inputs (run these first; both cache one file per summer and resume):
  .venv/bin/python phase1/_pull_training_era5.py   # ERA5 (slow, ~4 min/summer)
  .venv/bin/python phase0/fetch_obbi_metar.py      # OBBI obs

Run:  .venv/bin/python phase1/train_correction.py
"""

import json
import pathlib
import numpy as np
import pandas as pd
import xarray as xr

CACHE = pathlib.Path("phase1/cache")
ERA5_GLOB = "era5_cell_26.25N_50.75E_jja_[0-9][0-9][0-9][0-9].nc"
OBBI_GLOB = "obbi_jja_[0-9][0-9][0-9][0-9].csv"
OUT = pathlib.Path("phase1/correction_obbi_hourofday.json")
HOT_PCT = 95  # "hot tail" = hours when OBBI is at/above this percentile of its summer

# Bahrain domain: every ERA5 0.25 deg cell that Bahrain land snaps to (nearest
# cell). Checked 2026-12-03 against OBBI, Hidd, Manama, Riffa, Isa Town, Budaiya,
# Zallaq, Awali, the southern tip and Hawar. The correction is CALIBRATED only at
# OBBI's cell; at the other cells it is TRANSFERRED unvalidated (no inland ground
# truth exists yet -- E09/E10), so the API states no RMSE for them.
DOMAIN_CELLS = [{"lat": la, "lon": lo}
                for la in (25.75, 26.0, 26.25) for lo in (50.5, 50.75)]


def _rmse(err: pd.Series) -> float:
    return float(np.sqrt(np.mean(err ** 2)))


def _load() -> tuple[pd.DataFrame, dict]:
    era5_files = sorted(CACHE.glob(ERA5_GLOB))
    obbi_files = sorted(CACHE.glob(OBBI_GLOB))
    if not era5_files or not obbi_files:
        raise SystemExit("no cached inputs -- run the two fetch scripts first")
    era5 = xr.concat([xr.open_dataarray(f).load() for f in era5_files], dim="time")
    era5_c = pd.Series(era5.values - 273.15,
                       index=pd.to_datetime(era5["time"].values, utc=True))
    obbi = pd.concat([pd.read_csv(f, index_col=0)["t2m_obbi_C"] for f in obbi_files])
    obbi.index = pd.to_datetime(obbi.index, utc=True)

    df = pd.DataFrame({"era5": era5_c, "obbi": obbi}).dropna()
    df["bias"] = df["era5"] - df["obbi"]      # negative: ERA5 reads too cool
    df["hour"] = df.index.hour
    df["year"] = df.index.year
    cell = {"lat": float(era5["latitude"]), "lon": float(era5["longitude"])}
    return df, cell


def _evaluate(train: pd.DataFrame, test: pd.DataFrame) -> dict:
    """Fit on train only (no leakage), score on test."""
    flat = train["bias"].mean()
    hod = train.groupby("hour")["bias"].mean()
    corrected = test["era5"] - test["hour"].map(hod)
    err = corrected - test["obbi"]
    hot = test["obbi"] >= np.percentile(test["obbi"], HOT_PCT)
    return {
        "rmse_raw_C": _rmse(test["era5"] - test["obbi"]),
        "rmse_flat_C": _rmse(test["era5"] - flat - test["obbi"]),
        "rmse_hourofday_C": _rmse(err),
        "mae_hourofday_C": float(err.abs().mean()),
        # mean error on the hottest hours: negative = corrected value too cool
        "hot_tail_bias_C": float(err[hot].mean()),
    }


def main() -> None:
    df, cell = _load()
    years = sorted(df["year"].unique())

    folds = {}
    for y in years:
        folds[int(y)] = _evaluate(df[df["year"] != y], df[df["year"] == y])
    per_year = pd.DataFrame(folds).T

    hod = df.groupby("hour")["bias"].mean()   # shipped model: every summer
    summary = {k: round(float(per_year[k].mean()), 3) for k in per_year}
    summary["rmse_hourofday_range_C"] = [round(float(per_year["rmse_hourofday_C"].min()), 3),
                                         round(float(per_year["rmse_hourofday_C"].max()), 3)]

    model = {
        "model": "hour_of_day_mean_bias",
        "variable": "2m_temperature",
        "units": "C",
        "convention": "corrected = era5_raw - offset[hour_utc]  (offset = mean(era5 - obbi))",
        "grid_cell": cell,
        "domain_cells": DOMAIN_CELLS,
        "calibrated_against": "OBBI / Bahrain International Airport (Muharraq), Iowa Mesonet",
        "season": "JJA (June-August) only",
        "season_months": [6, 7, 8],   # API serves corrections only in these months
        "trained_on": f"JJA {years[0]}-{years[-1]} ({len(years)} summers)",
        "validated_on": "leave-one-year-out (train on the other summers, test on each)",
        "n_hours": int(len(df)),
        "hour_offsets_C": {int(h): round(float(v), 3) for h, v in hod.items()},
        "validation": summary,
        "validation_per_year": {y: {k: round(v, 3) for k, v in m.items()}
                                for y, m in folds.items()},
        "uncertainty_rmse_C": summary["rmse_hourofday_C"],
        "honesty_note": (
            "Corrects the sea-smeared ERA5 0.25 deg cell toward true Bahrain air "
            "temperature using a climatological hour-of-day offset learned at OBBI "
            "from summer (JJA) data only. Validated temporally AT OBBI's cell only; "
            "the mean leave-one-year-out RMSE is the stated uncertainty there. "
            "hot_tail_bias_C is measured on the hottest OBSERVED hours, so it is "
            "pessimistic by construction; on the hours the model predicts hottest "
            "it is within ~0.3 C (E16). Applied to the other Bahrain cells as an "
            "unvalidated transfer with no measured error. In regional tests (E14) "
            "transfer halved the error at Dhahran but doubled it at Doha, so it "
            "is not guaranteed to beat raw."
        ),
    }
    OUT.write_text(json.dumps(model, indent=2))

    print(f"{len(years)} summers, {len(df)} paired hours\n")
    print("leave-one-year-out (test year: raw -> hour-of-day RMSE, hot-tail bias)")
    for y, m in folds.items():
        print(f"  {y}: {m['rmse_raw_C']:.2f} -> {m['rmse_hourofday_C']:.2f} C   "
              f"hot tail {m['hot_tail_bias_C']:+.2f} C")
    print(f"\nmean: raw {summary['rmse_raw_C']} -> flat {summary['rmse_flat_C']} "
          f"-> hour-of-day {summary['rmse_hourofday_C']} C "
          f"(range {summary['rmse_hourofday_range_C']}); "
          f"hot tail {summary['hot_tail_bias_C']:+.2f} C")
    print(f"offset range: {hod.min():.2f} .. {hod.max():.2f} C")
    print(f"saved -> {OUT}")


if __name__ == "__main__":
    main()
