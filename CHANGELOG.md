# Changelog

Notable changes to BOWG. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/). Before 1.0, the API may change between minor versions.

## [Unreleased]

### Added
- Hosted at <https://bowg.dev> (Google Cloud Run, `us-central1`, next to ARCO-ERA5; max 2 instances).
- Landing page at `/`: three worked examples (raw ERA5, BOWG, thermometer), a query form, the stated limits and credits. Self-contained: no external scripts, fonts or trackers.
- `Dockerfile` and `.gcloudignore` (upload whitelist: five files).

### Changed
- Landing-page map: Bahrain's outline now comes from OpenStreetMap (via geoBoundaries), which includes reclaimed land, instead of Natural Earth. Each cell is labelled with its real land share and ERA5's, and a "Real Bahrain / What ERA5 sees" toggle shows ERA5's blended cells against the real coastline (E23).
- Landing page redesigned around the problem: a "work in progress" notice; a map of Bahrain under ERA5's grid with each cell's sea share (80–95%); an average summer day (ERA5 vs thermometer, 2016–2025); one held-out day (19 July 2023) with BOWG, including its 4 pm miss. Charts are responsive, keyboard-accessible, have table views, and use a colour-blind-validated palette in light and dark mode.
- Service information moved from `/` to `/info`.
- The ERA5 store opens in a background thread at startup, so the page is served immediately; `/point` and `/info` wait for it (503 if unavailable after 60 s).

## [0.1.0] — 2026-12-05

First public release: a research prototype.

### Added
- `/point` API serving raw ERA5 2 m temperature (live from ARCO-ERA5) with an hour-of-day correction for Bahrain, the correction's scope, and its measured uncertainty.
- Correction calibrated at Bahrain International Airport (OBBI) on 10 summers (JJA 2016–2025), validated leave-one-year-out: RMSE 1.35 °C vs 3.19 °C raw.
- Summer-only guard, six-cell Bahrain domain (calibrated at OBBI's cell, transferred unvalidated to the rest), 404s for times with no data.
- Experiments E01–E22 in `docs/EXPERIMENTS.md`, including comparisons with Open-Meteo, the 9 km ECMWF IFS analysis, and satellite sea-surface temperature.
- Offline test suite and CI; contributing guide, code of conduct, security policy.
- `CREDITS.md`: citations and required notices for every data source, dataset and library; references in `CITATION.cff`.

[Unreleased]: https://github.com/nawafalrumaihi/bowg/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/nawafalrumaihi/bowg/releases/tag/v0.1.0
