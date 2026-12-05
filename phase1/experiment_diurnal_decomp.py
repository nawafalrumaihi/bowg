"""E17 — Why does ERA5's error differ between stations? Split it into its two sides.

ERA5 error = ERA5 box - thermometer, so a station can have a small error because
the model box runs hot there (A: model side) or because the thermometer runs
cool (B: station side). Printing both, hour by hour, for every E14 station
separates them. Also prints the afternoon error per year, to look for drift
(e.g. urban growth warming a station over 2016-2025).

Uses the E14 caches (see phase1/experiment_transfer.py).
Run:  .venv/bin/python -m phase1.experiment_diurnal_decomp
"""

from phase1.experiment_transfer import load, STATIONS

AFTERNOON_UTC = [10, 11, 12, 13]   # 13:00-16:59 local (UTC+3)


def main() -> None:
    d = {s: load(s)[0] for s in STATIONS}
    print("Average JJA day, local time (UTC+3): ERA5 box / thermometer, deg C")
    print("local  " + "".join(f"{s:>16}" for s in d))
    for h in range(0, 24, 2):
        cells = []
        for df in d.values():
            g = df[df["hour"] == (h - 3) % 24]
            cells.append(f"{g['era5'].mean():6.1f} /{g['obs'].mean():5.1f}  ")
        print(f"{h:02d}:00  " + "".join(f"{c:>16}" for c in cells))

    print("\nAfternoon (13-16 local) mean by year: ERA5 / thermometer / error")
    for s, df in d.items():
        a = df[df["hour"].isin(AFTERNOON_UTC)]
        y = a.groupby("year")[["era5", "obs", "bias"]].mean()
        print(s, " ".join(f"{yr}:{r.era5:.0f}/{r.obs:.0f}/{r.bias:+.1f}"
                          for yr, r in y.iterrows()))


if __name__ == "__main__":
    main()
