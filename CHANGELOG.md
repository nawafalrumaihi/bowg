# Changelog

Notable changes to BOWG. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/). Before 1.0, the API may change between minor versions.

## [Unreleased]

## [0.2.0] — 2026-12-08

The method as a Python package, and ERA5 checked at 17 stations beyond Bahrain (12 in the GCC, plus Singapore, Malta and three in the Maldives). Install with `pip install "bowg[cds]"`.

### Research
- E26: a 13-station GCC panel shows ERA5's afternoon cool bias appears where the model runs a station's cell as water (50% land or less), and mostly disappears where it runs it as land; `phase1/experiment_gcc_panel.py`.
- E27: Singapore (Changi) shows Bahrain's pattern, smaller (raw 1.86 °C).
- E29: over 10 summers, Kuwait and Dubai break the land/water rule every year: near 50% land, the 0.25° land-sea mask doesn't reliably say how ERA5 ran a cell; `phase1/experiment_threshold_10y.py`.
- E28: the Maldives' cold nights are mostly on ERA5's side at the central and northern atolls, deeper on nights ERA5 rains, and absent at Gan; `phase1/experiment_maldives_night.py`.
- CREDITS: weather services of Saudi Arabia, Kuwait, the UAE, Oman and Singapore.
- E24/E25: ERA5 checked at the Maldives (VRMM) and Malta (LMML) airports. At both, ERA5 misses most of the real day–night temperature swing, as in Bahrain; `phase1/experiment_other_islands.py`.
- CREDITS: the national weather services behind the Dhahran, Doha, Maldives and Malta observations.

### Added
- `bowg` Python package (`pyproject.toml`, `bowg/`): `bowg.check_station("ICAO")` and `bowg check ICAO` measure ERA5's error at any airport with a METAR record and score an hour-of-day correction leave-one-year-out. Install with `pip install "bowg[cds]"`. The experiment pull scripts now call the package (same commands, same cache files).
- Landing page: how to cite, a contact link (GitHub issues), link-preview metadata and image (`/og.png`), favicon.
- `docs/DATA-AVAILABILITY.md`: what open data exists for Bahrain and how to contribute data.
- Hosted at <https://bowg.dev> (Google Cloud Run, `us-central1`, next to ARCO-ERA5; max 2 instances).
- Landing page at `/`: three worked examples (raw ERA5, BOWG, thermometer), a query form, the stated limits and credits. Self-contained: no external scripts, fonts or trackers.
- `Dockerfile` and `.gcloudignore` (upload whitelist: the API, model, page and preview image).

### Changed
- Experiment point series can be pulled from ECMWF's ERA5 time-series dataset (`phase1/_pull_era5_timeseries.py`): same values as the ARCO path, a decade per point in ~25 s instead of ~25 min. Needs a free CDS account; the ARCO path remains. Run it with `-m` (`.venv/bin/python -m phase1._pull_era5_timeseries`).
- Landing-page map: Bahrain's outline now comes from OpenStreetMap (via geoBoundaries), which includes reclaimed land, instead of Natural Earth. Each cell is labelled with its real land share and ERA5's, and a "Real Bahrain / What ERA5 sees" toggle shows ERA5's blended cells against the real coastline (E23).
- Landing page redesigned around the problem: a "work in progress" notice; a map of Bahrain under ERA5's grid with each cell's sea share (80–95%); an average summer day (ERA5 vs thermometer, 2016–2025); one held-out day (19 July 2023) with BOWG, including its 4 pm miss. Charts are responsive, keyboard-accessible, have table views, and use a colour-blind-validated palette in light and dark mode.
- Service information moved from `/` to `/info`.
- The ERA5 store opens in a background thread at startup, so the page is served immediately; `/point` and `/info` wait for it (503 if unavailable after 60 s).

### Fixed
- Pre-launch audit: landing page and README now say ERA5 (not "global weather data"), describe ERA5's grid as 0.25° (about 25–28 km), and explain that ECMWF's model treats cells that are half land or less as water. The map's "What ERA5 sees" view shows those cells as sea (E23 addendum). Accuracy figures on the page now use matched hours (2017–2025: 3.22 / 1.36 / 1.75 °C), with a fairness note on the Open-Meteo comparison.
- API: an empty `time` returns 422 instead of 404; the off-season message no longer says "only only"; `HEAD /` is supported.
- `CITATION.cff` reference type; ERA5 licence updated to CC BY 4.0; stale and superseded documents marked as historical; experiment log summary brought up to E23; wiki-style links converted to Markdown links.

## [0.1.0] — 2026-12-05

First public release: a research prototype.

### Added
- `/point` API serving raw ERA5 2 m temperature (live from ARCO-ERA5) with an hour-of-day correction for Bahrain, the correction's scope, and its measured uncertainty.
- Correction calibrated at Bahrain International Airport (OBBI) on 10 summers (JJA 2016–2025), validated leave-one-year-out: RMSE 1.35 °C vs 3.19 °C raw.
- Summer-only guard, six-cell Bahrain domain (calibrated at OBBI's cell, transferred unvalidated to the rest), 404s for times with no data.
- 20 experiments (E01–E10, E13–E22) in `docs/EXPERIMENTS.md`, including comparisons with Open-Meteo, the 9 km ECMWF IFS analysis, and satellite sea-surface temperature.
- Offline test suite and CI; contributing guide, code of conduct, security policy.
- `CREDITS.md`: citations and required notices for every data source, dataset and library; references in `CITATION.cff`.

[Unreleased]: https://github.com/nawafalrumaihi/bowg/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/nawafalrumaihi/bowg/releases/tag/v0.2.0
[0.1.0]: https://github.com/nawafalrumaihi/bowg/releases/tag/v0.1.0
