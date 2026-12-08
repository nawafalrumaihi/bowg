"""BOWG: compare ERA5 reanalysis with airport thermometers, and correct it.

    import bowg
    r = bowg.check_station("OBBI")          # Bahrain International Airport
    print(bowg.report(r))

Command line:  python -m bowg check OBBI --years 2016 2025

Downloads are cached in $BOWG_CACHE (default ~/.cache/bowg). ERA5 comes from
ECMWF's time-series dataset (free CDS account, ``pip install bowg[cds]``) or,
with ``source="arco"``, from Google's public copy (no account, much slower).
"""

from bowg import correction, era5, stations
from bowg.check import check_station, report

__version__ = "0.2.0.dev0"
__all__ = ["check_station", "report", "correction", "era5", "stations", "__version__"]
