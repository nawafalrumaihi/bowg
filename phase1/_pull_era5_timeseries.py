"""Cache ERA5 2 m temperature at one grid point from ECMWF's time-series dataset.

Fast route (DECISIONS 2026-12-08): one CDS request returns a decade for a point
in ~25 s and ~1 MB; identical to the ARCO caches (max difference 0.001 K over
22,080 hours at OBBI's cell). The code lives in the `bowg` package
(`bowg.era5`, source="cds"); this keeps the experiments' command and cache dir.
Needs a free CDS account: key in ~/.cdsapirc (never in the repo) and the
dataset's licence accepted on its CDS page.

Run:  .venv/bin/python -m phase1._pull_era5_timeseries FIRST_YEAR LAST_YEAR LAT LON
      (LAT/LON must be an exact 0.25 deg grid point)
"""

import sys

from bowg import era5
from phase1._pull_training_era5 import CACHE

DATASET = era5.CDS_DATASET


def main() -> None:
    first, last = (int(a) for a in sys.argv[1:3])
    lat, lon = (float(a) for a in sys.argv[3:5])
    era5.pull(lat, lon, range(first, last + 1), source="cds", cache=CACHE)


if __name__ == "__main__":
    main()
