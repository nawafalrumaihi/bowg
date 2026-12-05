# Changelog

Notable changes to BOWG. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/). Before 1.0, the API may change between minor versions.

## [Unreleased]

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
