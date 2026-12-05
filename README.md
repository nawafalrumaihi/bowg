# Bahrain Open Weather Gateway

[![tests](https://github.com/nawafalrumaihi/bowg/actions/workflows/tests.yml/badge.svg)](https://github.com/nawafalrumaihi/bowg/actions/workflows/tests.yml) [![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE) [![Docs and data: CC BY 4.0](https://img.shields.io/badge/docs%20%26%20data-CC%20BY%204.0-lightgrey.svg)](LICENSE-DOCS.md)

**Try it: [bowg.dev](https://bowg.dev)**

**Open, reality-corrected weather data for Bahrain.** ERA5, the global reanalysis behind much climate research, sees Bahrain as open sea, so it reads its summer afternoons several degrees too cool. BOWG corrects ERA5 against a real Bahraini thermometer before serving them. It's open, and every number comes with an honest statement of how far to trust it.

> **Status:** early research / working prototype. One variable (2 m air temperature), summer only, one calibration station. Not for safety-critical use.

## The problem in one number

On 19 July 2023 at 13:30 UTC, the thermometer at Bahrain International Airport (OBBI) read **44 °C**. ERA5, the global reanalysis behind much climate research and many historical-weather services, said about **35 °C** for the same place and hour.

That isn't a broken model. ERA5 is published on a 0.25° grid (squares about 25–28 km across; the model itself runs on a ~31 km grid), and Bahrain's main island is about 15 km wide. In ERA5's land-sea mask no cell over Bahrain is more than 20% land, including one that is really about half land ([E23](docs/EXPERIMENTS.md)), and ECMWF's model treats any grid box that is half land or less as water. To ERA5, Bahrain is open sea: the air over the airport behaves like air over water ([E18](docs/EXPERIMENTS.md)). Sea barely warms during the day, so the model misses most of the afternoon heat over land. By night the gap almost disappears.

## What BOWG does

1. Reads ERA5 2 m temperature live from Google's public [ARCO-ERA5](https://github.com/google-research/arco-era5) store.
2. Learns, from 10 summers of paired data, how far ERA5 is off at OBBI for each hour of the day (up to ~5 °C at midday local time).
3. Serves the raw value **and** the corrected value, with the measured uncertainty and the scope of the correction.

**Results** (summers 2016–2025, each summer held out and tested on a model trained on the other nine):

| | Typical error (RMSE) |
|---|---|
| Raw ERA5 at OBBI | 3.19 °C |
| One flat offset | 2.23 °C |
| **BOWG hour-of-day correction** | **1.35 °C** (1.24–1.56 by year) |

Against the free Open-Meteo historical archive's default at OBBI (the ~9 km ECMWF IFS analysis), on the same hours of summers 2017–2025: Open-Meteo **1.75 °C**, BOWG **1.36 °C**. The finer model gets afternoons nearly right but runs ~1.8 °C too cold at night; BOWG corrects every hour ([E19](docs/EXPERIMENTS.md)). This isn't a like-for-like contest: Open-Meteo isn't tuned to this station and BOWG is. Applying BOWG's correction to the same 9 km model gives about the same error, 1.37 °C ([E20](docs/EXPERIMENTS.md)).

## Quickstart

Needs Python 3.11. The trained model is in the repo, so no data download is needed to run the API.

```bash
git clone https://github.com/nawafalrumaihi/bowg.git && cd bowg
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn phase1.api:app
```

Then open <http://127.0.0.1:8000/> for the landing page, <http://127.0.0.1:8000/point?lat=26.27&lon=50.63&time=2023-07-19T13:00:00Z> for the raw API, or the interactive docs at <http://127.0.0.1:8000/docs>. The hosted version is at <https://bowg.dev>.

```json
{
  "grid_cell": { "lat": 26.25, "lon": 50.75, "time_used": "2023-07-19T13:00:00+00:00" },
  "raw_C": 35.3,
  "corrected_C": 39.18,
  "data_tier": "final",
  "correction": {
    "applied_offset_C": -3.879,
    "calibrated": true,
    "uncertainty_rmse_C": 1.349,
    "scope": "calibrated at OBBI/Muharraq (this cell), validated out-of-sample — uncertainty is the stated RMSE"
  }
}
```

That afternoon was one of the hottest of the summer, and the corrected 39 °C is still well below the 44 °C observed. The stated error is typical, not worst-case. A climatological correction can't see that a given day will be unusually hot. ([E16](docs/EXPERIMENTS.md) covers how the model behaves on hot hours.)

## Honest limits

- **One thermometer.** The correction is calibrated and validated only at OBBI's grid cell. The other 5 Bahrain cells get the same correction marked `"calibrated": false` with no error figure, because nobody has measured it yet. Outside Bahrain there's no correction.
- **Summer only.** The correction is trained on June–August. In other months the API returns the raw value.
- **0.25° is the floor.** BOWG corrects the cell toward airport reality; it doesn't resolve neighbourhood-scale differences inside Bahrain.
- **Reanalysis, not forecast.** Data runs up to ~6 days behind real time (preliminary ERA5T), and is final after ~2–3 months. Each response says which.

## Why this exists

BOWG started with a mismatch. When I downloaded ERA5 reanalysis data for Bahrain, the summer temperatures were several degrees cooler than what anyone living here experiences. Working out why led me into reanalysis as a spatial science: how global models divide the Earth into grid cells, and what happens to a small island when its cells are mostly sea.

BOWG is the result: an open, documented account of where global data goes wrong for Bahrain and how much of that can be corrected, with the evidence and the failures kept in plain view. The aim is that the next student, researcher or engineer in Bahrain can start from here instead of from scratch.

## Repository

| Path | What |
|---|---|
| `phase1/api.py` | The FastAPI service: landing page `/`, `/point`, `/info` |
| `phase1/static/index.html` | The landing page (self-contained, no external assets) |
| `Dockerfile`, `.gcloudignore` | Container build for Google Cloud Run (only five files are uploaded) |
| `phase1/train_correction.py` | Trains the correction (leave-one-year-out validation) |
| `phase1/smoke_test.py` | End-to-end check of the API's behaviour |
| `phase1/experiment_*.py` | Experiment scripts, one per entry in `docs/EXPERIMENTS.md` |
| `tests/` | Offline tests (no network), run in CI on every pull request |
| `phase1/correction_obbi_hourofday.json` | The trained model: 24 hourly offsets + validation |
| `phase0/` | Station fetch + ERA5 verification utilities |
| [`docs/`](docs/) | The science and the decisions (below) |
| [`CREDITS.md`](CREDITS.md) | Every data source, paper and tool BOWG relies on, with citations |

To retrain from scratch (downloads ~60 GB from ARCO to keep ~1 MB, about 45 min; see [`docs/LOG.md`](docs/LOG.md) on why):

```bash
.venv/bin/python phase1/_pull_training_era5.py   # ERA5 at OBBI's cell, JJA 2016–2025
.venv/bin/python phase0/fetch_obbi_metar.py      # OBBI observations (Iowa Mesonet)
.venv/bin/python phase1/train_correction.py
.venv/bin/python -m phase1.smoke_test
```

## Contributing

Questions about a result, bug reports, new ground-truth data and experiment proposals are all welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for setup, tests and the experiment protocol, and the [Code of Conduct](CODE_OF_CONDUCT.md). Report security issues privately ([`SECURITY.md`](SECURITY.md)). Changes are listed in [`CHANGELOG.md`](CHANGELOG.md).

## Read more

- [`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md): lab notebook, one entry per experiment, including the failures. **Start here.**
- [`docs/BOWG-Phase0-Findings.md`](docs/BOWG-Phase0-Findings.md): the original story of how the gap was found (historical; parts are superseded by later experiments).
- [`docs/DECISIONS.md`](docs/DECISIONS.md): design decisions and why.
- [`docs/ROADMAP.md`](docs/ROADMAP.md): where this is going.
- [`docs/BOWG-Vision.md`](docs/BOWG-Vision.md): the original vision for the project.
- [`docs/DATA-AVAILABILITY.md`](docs/DATA-AVAILABILITY.md): what open data exists for Bahrain, and how to contribute data.
- [`docs/STUDYLIST.md`](docs/STUDYLIST.md): the concepts behind it, with pointers for learning more.
- [`docs/RELATED-WORK.md`](docs/RELATED-WORK.md): published research and datasets on the same problem, and how BOWG relates to each.

## Roadmap

- [x] **Phase 0:** prove the gap (ERA5 vs OBBI: up to ~9 °C too cool on hot afternoons)
- [x] **Phase 1:** corrected `/point` API, validated over 10 summers
- [ ] **Phase 2:** durability and going public: hosting ✓ ([bowg.dev](https://bowg.dev)), open API docs ✓, measured transfer error
- [ ] **Phase 3:** a simple public read-out for Bahrain residents
- [ ] **Phase 4:** more ground truth (more stations, satellite) to correct the island interior
- [ ] **Phase 5:** forecasts, corrected the same way
- [ ] **Phase 6:** one real external user

## Data sources and credits

- **ERA5** (Hersbach et al., 2020), from the Copernicus Climate Change Service (C3S) at ECMWF, read through Google's [ARCO-ERA5](https://github.com/google-research/arco-era5) (Carver and Merose, 2023). *Contains modified Copernicus Climate Change Service information (2016–2026). Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.*
- **Bahrain International Airport (OBBI) observations**, made by Bahrain's Meteorological Directorate, accessed through the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/) (Iowa State University).
- **Experiments** also use Open-Meteo (CC BY 4.0), ERA5-Land, the ECMWF IFS analysis, NASA/JPL MUR sea-surface temperature via NOAA CoastWatch ERDDAP, and Natural Earth.

Full citations and required notices for every source and the software BOWG depends on are in [`CREDITS.md`](CREDITS.md).

## License and citation

- **Code:** [MIT](LICENSE).
- **Documentation and BOWG-produced data** (e.g. the trained correction): [CC BY 4.0](LICENSE-DOCS.md). Reuse freely, with credit.
- To cite BOWG, use GitHub's "Cite this repository" button (from [`CITATION.cff`](CITATION.cff)).
