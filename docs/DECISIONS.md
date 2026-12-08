# Decisions

ADR-lite log of architectural and product decisions. Newest at top.

**Format:**
```
## YYYY-MM-DD — <short title>

**Context:** What forced the decision.
**Decision:** What we chose.
**Status:** Proposed | Accepted | Superseded
**Consequences:** Tradeoffs accepted.
```

Until Phase 0 produces real data, treat decisions marked **Proposed** as pending validation. Architecture freeze is premature.

---

## 2026-12-08 — Package BOWG's method as an installable Python package (`bowg`)

**Context:** E24–E29 applied BOWG's method (pair ERA5 with an airport thermometer, measure the error by hour, correct it, score it leave-one-year-out) to 17 stations beyond Bahrain (12 in the GCC, plus Singapore, Malta and three in the Maldives). The code was spread over experiment scripts, so others could not reuse it without copying them.
**Decision:** Move the reusable parts into a `bowg/` package with a `pyproject.toml` (`bowg.era5`, `bowg.stations`, `bowg.correction`, `bowg.check_station`, a `bowg check ICAO` command). Install from GitHub for now; publish to PyPI (the name `bowg` was free on 2026-12-08) only once the public names have settled. The old pull scripts stay as thin wrappers, so every experiment reproduces unchanged; the live API and its container are untouched in this step.
**Status:** Accepted on merge. Checked: experiments E24–E29 give identical numbers through the package; `check_station("OBBI")` reproduces E15 (raw 3.19–3.20, hour-of-day 1.35 °C, 1.24–1.56 by year).
**Consequences:** No new dependencies: the package requires what `requirements.txt` already pins, with `cdsapi` as the optional `[cds]` extra. Public functions become a compatibility promise, versioned by semver (0.2.0 for the first release). Station metadata now comes from Mesonet's station API (coordinates and time zone, so local hours follow daylight saving). Next steps, each in its own PR: move the API's correction code into the package, then publish.

---

## 2026-12-08 — Pull experiment point series from ECMWF's ERA5 time-series dataset (CDS)

**Context:** Experiments need hourly ERA5 at single grid points over many summers (E26 panel, 13+ stations). ARCO-ERA5 is chunked one hour per chunk over the whole globe, so a point series downloads the planet for every hour: ~2.5 min and several GB per station-summer, saturating a 1 Gbps line with a few parallel pulls. Candidates were compared (CDS time series, Earthmover Icechunk, Open-Meteo, Earth Data Hub). CDS's `reanalysis-era5-single-levels-timeseries` is ECMWF's own product, same 0.25° grid points, updated daily, accessed with `cdsapi` (already in the stack). Earthmover needs new packages and has no ERA5T; Open-Meteo's values are quantised and its free tier is non-commercial; Earth Data Hub updates monthly.
**Decision:** Use the CDS time-series dataset for experiment point pulls (`phase1/_pull_era5_timeseries.py`), writing the same per-summer cache files as the ARCO path. Keep `_pull_training_era5.py` (ARCO, anonymous) as the fallback and for fields the time-series dataset lacks. The live API keeps reading ARCO (single-time queries are cheap there).
**Status:** Accepted on merge. Verified 2026-12-08: identical to the ARCO caches at OBBI's cell for all 22,080 JJA hours 2016–2025 (max difference 0.001 K, float rounding); a 10-year point request took ~25 s and ~1 MB.
**Consequences:** Reproducing experiments now needs a free CDS account (API key in `~/.cdsapirc`, never committed; dataset licence accepted on its CDS page); the ARCO path stays available without an account. ECMWF labels the dataset experimental, so its request format may change; the script stops if CDS returns a different grid point than requested. CDS has queue times and fair-use limits; pulls are small, so this is not expected to bind. Credited in `CREDITS.md`.

---

## 2026-12-05 — Host BOWG on Google Cloud Run at bowg.dev

**Context:** For the project to be useful (and for anyone reading about it to try it), the API needs to be online, and a visitor should go from a link to a result in seconds without building a URL.
**Decision:** Deploy the FastAPI service as a container on **Google Cloud Run in `us-central1`**, the same region as the ARCO-ERA5 bucket (reads stay fast and in-region). Public, unauthenticated; **max 2 instances**, scale to zero when idle, startup CPU boost; a monthly budget alert on the project. Custom domain **bowg.dev** via a Cloud Run domain mapping with a Google-managed certificate. A self-contained landing page (no external scripts, fonts or trackers) is served at `/`, with three worked examples (pre-filled, refreshable live) and a small query form; service info moved from `/` to `/info`. The ARCO store opens in a background thread at startup so the page is served immediately. Only five files are uploaded for the build (`.gcloudignore` whitelist).
**Status:** Accepted
**Consequences:** A small, capped running cost (likely within the free tier at current traffic). Cold starts: the first live query after an idle spell waits a few seconds while the store opens. `min-instances=1` would remove that at a monthly cost, deferred. The instance cap bounds cost, not abuse: heavy traffic gets slow responses rather than a large bill. Cloud Run domain mappings are a Google preview feature; if withdrawn, the fallback is a load balancer or Firebase Hosting in front of the service.

---

## 2026-12-05 — Run as a public open-source project: pull requests, CI, community files

**Context:** BOWG is public and open to outside readers and contributors. Direct pushes to `main` left no review trail, and nothing checked changes automatically.
**Decision:** Changes reach `main` only through pull requests; `main` is protected (required passing tests, no force pushes). GitHub Actions runs an **offline** test suite (`tests/`, synthetic ERA5 grid, standard-library `unittest`, no new dependency) on every pull request and push to `main`. The live ARCO smoke test stays manual, since CI should not fail when an external store is slow. Added `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), `SECURITY.md` (GitHub private vulnerability reporting, also used for conduct reports, so no personal email is published), issue/PR templates, `CHANGELOG.md`; releases are tagged with semantic versions, starting at v0.1.0.
**Status:** Accepted
**Consequences:** Slightly slower changes for a solo maintainer, in exchange for a reviewable history and a test gate. The repo description was narrowed from "Bahrain & the Gulf" to Bahrain, matching what is validated.

---

## 2026-12-05 — Satellite sea-surface temperature (NASA MUR via NOAA ERDDAP) for marine experiments

**Context:** The marine experiments (E22 onward) need an independent, fine-scale measurement of sea-surface temperature around Bahrain to check ERA5's.
**Decision:** Use the GHRSST MUR L4 analysis (0.01°, daily, 2002–present; JPL/NASA), fetched as NetCDF subsets from NOAA CoastWatch ERDDAP (`jplMURSST41`) with `requests` and read with `xarray`. No new dependency. Experiment-only: nothing served by the API uses it. Only a lat/lon box around Bahrain is sent.
**Status:** Accepted
**Consequences:** One more external service the experiments depend on (cached locally, gitignored). MUR is itself an interpolated analysis, not raw satellite pixels: near coasts and under cloud it is partly interpolated, so it is a reference, not ground truth. Credit per its acknowledgement attribute. **Addendum (same day):** MUR has no land mask for Bahrain (E22), so Bahrain's islands are masked with **Natural Earth 10 m land polygons** (public domain, fetched once from the natural-earth-vector GitHub repo, cached and gitignored; point-in-polygon done in numpy, no new dependency). Natural Earth's outline is coarse and may miss recent land reclamation.

---

## 2026-12-05 — License (MIT + CC BY 4.0) and visitor-facing repo layout

**Context:** The repo is public but had no license, so nobody could legally reuse or fork it, which contradicts the "forkable, citable" goal. The top level held 17 Markdown files, several stale, and a README written for the maintainer and the AI.
**Decision:** (maintainer chose)
- **MIT for code; CC BY 4.0 for docs and BOWG-produced data** (e.g. the trained correction). Anyone can reuse it, with credit. `CITATION.cff` added. Third-party terms (Copernicus for ERA5, Iowa Mesonet for METAR) are stated in `LICENSE-DOCS.md`.
- **Layout:** living docs in `docs/`, superseded planning docs moved out of the public repo. README rewritten for visitors: problem, results, a 2-minute quickstart (the trained model is committed, so no data download is needed), honest limits.
**Status:** Accepted.
**Consequences:** Every committed file is now explicitly public and reusable. Superseded planning docs were later moved out of the public repo (see the 2026-12-05 entry below in LOG).

## 2026-12-03 — Bahrain domain: calibrate at OBBI's own cell, transfer across 6 cells

**Context:** Bug found 2026-09-27: the correction was trained on cell 26.00/50.50, but OBBI (26.27/50.63) snaps to 26.25/50.75, and Manama/Riffa to 26.25/50.50. The API applied the correction only at the training cell, so `/point` at the airport, Manama or Riffa returned `corrected_C: null` while claiming "validated at OBBI".
**Decision:** (maintainer approved the 2026-09-27 recommendation)
- Retrain on OBBI's own cell, 26.25/50.75 (E13: test RMSE 1.25 °C, vs 1.44 on the old cell).
- Serve a **Bahrain domain**: the 6 cells Bahrain land snaps to (lat 25.75/26.0/26.25 × lon 50.5/50.75), listed in the model JSON as `domain_cells`.
- At OBBI's cell: `calibrated: true`, `uncertainty_rmse_C` = the validated RMSE. At the other 5: correction applied as an **unvalidated transfer**, `calibrated: false`, `uncertainty_rmse_C: null`. Outside the domain: no correction.
**Status:** Accepted.
**Consequences:** Every Bahrain query now gets a corrected value, but 5 of 6 cells carry no measured error. That is honest but unsatisfying; E14 (regional leave-one-station-out) is the planned way to put a number on transfer error. The `/point` response gained a `correction.calibrated` field — a small schema change before real users exist.

## 2026-06-23 — FastAPI runtime trio added; train correction against ARCO only (not Open-Meteo)

**Context:** Phase 1 needs to (a) serve the API and (b) train the bias correction. Two stack questions arose. (1) The ceiling lists `fastapi` but not its server/test companions. (2) Open-Meteo's archive API returns a point ERA5 series instantly — tempting as a fast training-data source vs ARCO's slow chunk-1 point pulls.
**Decision:**
- **Add `uvicorn` (ASGI server) + `httpx` (TestClient) as the FastAPI runtime trio.** These are `fastapi`'s standard companions, not new architecture — counted under the existing `fastapi` ceiling entry, not a stack expansion. Pinned in `requirements.txt`.
- **Train the correction against ARCO-ERA5 (the served source) only.** Verified Open-Meteo's archive `temperature_2m` is **ERA5-Land-based** (0.1°, land-aware): 42.6 °C vs ARCO's 35.0 °C at the OBBI cell for the same week. **[Corrected 2026-12-05 by E19: at OBBI, Open-Meteo's default archive temperature is the ~9 km ECMWF IFS analysis from 2017, not ERA5-Land; ERA5-Land is itself ~3 °C too cool in the afternoon. The decision to train only on ARCO-ERA5 stands.]** It is a *different, already-partly-corrected* product. Training on it would calibrate against a baseline the API doesn't serve and launder Open-Meteo's correction. The slow ARCO pull is cached once (`phase1/cache/`, gitignored) for training; the API reads ARCO live per query (cheap for single times).
**Status:** Accepted.
**Consequences:** Reaffirms the 2026-05-22 "Open-Meteo = validation reference, not a source" decision — now with a measured reason (the 7.6 °C product gap). Training is a one-time ~18-min cached pull. Stack ceiling unchanged in spirit; `requirements.txt` is the pinned recovery contract after the drive loss.

## 2026-06-23 — Reposition: open reality-corrected reanalysis platform, API-first, with a consumer face

**Context:** Original framing was "legacy-grade open infrastructure / a diver's toolkit, *not* another weather app" (BOWG-Vision). The maintainer is repositioning toward a public-facing product for Bahrainis: the most accurate weather data they can get from global sources, scientifically sound. Framed as "Earth Nullschool insights × Open-Meteo democratization × reality mixed in." Phase 0 + spine are kept as the backend.
**Decision:** BOWG becomes an **open, reality-corrected reanalysis data platform for Bahrain/the Gulf**, with these locked choices:
- **Center of gravity = API-first data platform** (Open-Meteo's access model): a clean open API serving reality-corrected Bahrain data; apps/viz are built on top. **Reanalysis-first is correct; no live forecast source is added yet.** The current spine (ARCO-ERA5 → correction → FastAPI `/point`) is the right MVP.
- **Keep the open/forkable/citable DNA, add a consumer face** on top — not a pivot to closed consumer product.
- **The three influences map to three layers:** Open-Meteo = the *access model* (open, API-first); Earth Nullschool = the *experience/viz* (later phase, not the starting point); "reality mixed in" = the *differentiator* — local ground-truth bias correction, which neither of those does for Bahrain. This is the moat.
- **Role of reanalysis clarified:** ERA5 is the *calibration brain + historical climatology* (where the Bahrain bias-correction is learned), NOT a live-weather source. A live **forecast** layer (GFS/IFS) is a *future* phase; when it lands, the ERA5-learned correction is applied to forecast = "reality-corrected forecast." Until then the product serves corrected reanalysis/near-real-time, honestly labelled.
**Status:** Accepted (product direction). Roadmap re-sequencing (where viz/forecast/consumer-face land as phases) is Proposed — to draft next.
**Consequences:** Vision doc updated (below supersedes "not another weather app"). Two honesty bounds carried forward as hard constraints: (1) **"most accurate" is defensible only at OBBI/Muharraq, temporally** — the island interior remains an uncertainty-quantified estimate until spatial ground truth exists (E09/E10); claim "more accurate than uncorrected global apps," provable, never "accurate everywhere." (2) **Viz is not the starting point** — the differentiator is the data layer; the map is the later showcase. Stack ceiling unchanged for now (cdsapi/xarray/zarr/fastapi + gcsfs); a public API + consumer face will need new deps later, each via its own decision.

## 2026-06-23 — GitHub private remote as the second backup layer

**Context:** The 2026-05-22 scaffolding `git init` did not persist — the local folder was restored from a backup that didn't carry `.git`, losing all `phase0/` code and the `.venv`. The "GitHub remote or not" question left open at scaffolding is now forced by data loss.
**Decision:** Push BOWG to a **private** GitHub repo (`nawafalrumaihi/bowg`) as the durable second backup layer. Private for now (planning-stage); flip to public when there's a shippable artifact, matching the long-term open-source goal. Git/GitHub provides version history and loss protection. Code, scripts, and `.md` are committed; data, `.venv`, caches, and secrets are gitignored.
**Status:** Accepted.
**Consequences:** Code now survives local data loss. Two backup layers can diverge — `git push` is a deliberate step, not automatic, so commit after meaningful work. `.cdsapirc` stays out of the repo (lives in `~`); CDS access must be re-established separately if lost.

## 2026-05-23 — Satellite thermal access via Microsoft Planetary Computer

**Context:** E09 proved the ERA5 residual is external; spatial signal must come from new open data. Satellite LST is the un-gatekeepable spatial source (E11), but access tooling varies (Planetary Computer vs Google Earth Engine vs NASA AppEEARS).
**Decision:** Use **Microsoft Planetary Computer** as the satellite-access route — open STAC catalog, no account required, fits the xarray/Zarr stack. Pull via `pystac-client` + `odc-stac`/`rioxarray`.
**Status:** Proposed (to validate in E11 next session; dependency not yet added — confirm before installing).
**Consequences:** Adds `pystac-client` + `odc-stac` (or `rioxarray`) when E11 runs. Keeps everything in the Python geospatial stack. GEE remains a fallback if PC coverage/latency disappoints. Honesty caveat carried: satellite LST is skin temp, not air temp (STUDYLIST S30).

## 2026-05-22 — Consume ARCO-ERA5 (public Zarr); do not build a NetCDF→Zarr ingestion pipeline

**Context:** Google publishes all of ERA5, regridded to uniform 0.25°, as a public Zarr store (`gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3`), anonymous read, 273 variables, ERA5T at ~1-week lag. Verified in Phase 0: ARCO's Bahrain cell = 36.1 C, matching our own `cdsapi` pull to -0.04 C (`phase0/verify_arco_era5.py`). The original architecture's GFS/ERA5 buckets + cron + GRIB→Zarr conversion would re-implement, worse, what ARCO already provides.
**Decision:** Read gridded reanalysis directly from ARCO-ERA5. For independence/legacy, **mirror the Gulf-region subset** (bbox + chosen variables) into BOWG's own Zarr — small, VPS-sized, reproducible if the bucket ever disappears (recipes are open). Do **not** build a bespoke NetCDF→Zarr ingestion pipeline. Keep `cdsapi` only as a fallback for the latest ERA5T window and any variable absent from ARCO.
**Status:** Accepted (verified end-to-end). Supersedes the "separate forecast/reanalysis ingestion buckets" framing for reanalysis; revisit for GFS forecast separately.
**Consequences:** Adds `gcsfs` (required to read GCS Zarr; accepted). Production-scale reads cross-region from GCS — watch egress if we ever pull large volumes rather than the Gulf subset. Strengthens the prior "Zarr for gridded" decision: the whole ecosystem (Google, Copernicus, DestinE) converged on Zarr.

## 2026-05-22 — Open-Meteo as validation reference, not a source

**Context:** Phase 0 needs real Bahrain numbers fast, without waiting on a Copernicus CDS account + queue. Open-Meteo's Historical API serves ERA5 at a point as JSON, key-free.
**Decision:** Use Open-Meteo as a **validation reference** (the "known point" to sanity-check the gridded ERA5 we ingest), never as BOWG's data source. BOWG owns the gridded `cdsapi` -> Zarr pipeline. Building on Open-Meteo would make BOWG a proxy for the thing it exists to replace.
**Status:** Accepted.
**Consequences:** `requests` is used (already present; `cdsapi` depends on it anyway — no net stack growth). Phase 0 smoke test lives in `phase0/sanity_check_openmeteo.py`.

## 2026-05-22 — Moat sources verified accessible; adopt OBBI METAR as ground-truth/calibration source

**Context:** Resolves the source-investigation decision below. Phase 0 measured the bias to fix: OBBI airport reads 44.0 C where ERA5 says 36.1 C (+7.9 C) and ERA5-Land says 38.5 C (+5.5 C), same July 2023 window. We then confirmed the data to correct it is reachable.
**Decision:** Three of four moat sources are openly accessible (OBBI METAR via Iowa Mesonet, AERONET Bahrain, SCE air quality via Bahrain Open Data Portal). Adopt **OBBI METAR (Iowa Mesonet)** as the primary ground-truth / calibration reference for reanalysis bias correction. AERONET → future Dust Storm Index; SCE → air-quality products. Bahrain Met Directorate deep archive deferred (likely requires a request/relationship).
**Status:** Accepted (sources verified). Calibration *method* (statistical correction vs dynamical downscaling) is **Proposed**, to design in Phase 1.
**Consequences:** Adds `requests`-based point-source fetchers (already in stack). The moat shifts from Phase 4 unknown to Phase 1 asset. Marketing/accuracy claims can now be grounded against a real station.

## 2026-05-22 — Pull Bahrain-specific source investigation into Phase 1

**Context:** Bahrain Met Service, air quality, university stations are the project's actual moat. Original plan deferred them to Phase 4.
**Decision:** Spend ~1 hour in Phase 1 confirming whether these sources are accessible (web-scrapeable / FOI / closed). The answer reshapes the project if they're inaccessible.
**Status:** Accepted — **done 2026-05-22, positive result** (see entry above).
**Consequences:** Slightly later first ERA5 win, much earlier strategic clarity.

## 2026-05-22 — Phase 1 stack ceiling

**Context:** Stack bloat is the most likely failure mode for a solo open-source project. The original summary lists Airflow, K8s, Redis, TimescaleDB, GraphQL, WebSocket, Prometheus + Grafana before a single byte has flowed.
**Decision:** Phase 1 uses only `cdsapi`, `xarray`, `zarr`, `fastapi`. Add nothing else without a new decision entry here.
**Status:** Accepted (hard rule).
**Consequences:** Some manual ops work in early phases. Forces real pain to justify each new dependency.

## 2026-05-22 — Zarr for gridded, Parquet for tabular

**Context:** Gridded multi-dimensional climate data vs. point time-series obs have different access patterns.
**Decision:** Zarr for gridded ERA5 / MERRA-2 / IMERG. Parquet for AERONET and similar point sources. Defer TimescaleDB until point-query latency proves it's needed.
**Status:** Proposed.
**Consequences:** Two formats to learn. No SQL for point obs until justified.

## 2026-05-22 — Separate forecast and reanalysis pipelines

**Context:** GFS is real-time forecast; ERA5 is historical reanalysis. Different cadences, different validation strategies.
**Decision:** Two pipelines — `forecast/` bucket for GFS, `archive/` bucket for ERA5.
**Status:** Proposed.
**Consequences:** Some code duplication, clearer mental model.

## 2026-05-22 — Start at 0.25° global resolution; defer downscaling

**Context:** ERA5 is distributed at 0.25° (~25–28 km; native ~31 km). Bahrain's main island is ~15 km wide and ~50 km long. 0.25° does not resolve micro-climates.
**Decision:** Phase 1 uses 0.25° as-is. Document the resolution limit honestly. Downscaling (statistical or dynamical) is its own future workstream, not a Phase-1 checkbox.
**Status:** Proposed.
**Consequences:** Marketing claims must match technical reality. Real micro-climate work deferred until there's a reason to do it.
