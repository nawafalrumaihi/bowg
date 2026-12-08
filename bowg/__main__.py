"""python -m bowg check ICAO [--years FIRST LAST] [--source cds|arco]"""

import argparse

from bowg import check_station, report


def main() -> None:
    p = argparse.ArgumentParser(prog="bowg", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="ERA5 vs an airport thermometer, June-August")
    c.add_argument("station", help="ICAO code, e.g. OBBI")
    c.add_argument("--years", nargs=2, type=int, default=[2016, 2025], metavar=("FIRST", "LAST"))
    c.add_argument("--source", choices=["cds", "arco"], default="cds")
    c.add_argument("--quiet", action="store_true")
    a = p.parse_args()
    r = check_station(a.station, range(a.years[0], a.years[1] + 1), source=a.source,
                      verbose=not a.quiet)
    print(report(r))


if __name__ == "__main__":
    main()
