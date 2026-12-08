# BOWG — Experiment Log

*A lab notebook. One entry per experiment: the question, what we did, what came
back, and what we concluded. Every entry from E13 on names its script and command; the scripts for E01, E02, E04, E05 and E07–E10 were not preserved, and predictions were recorded before results only from E13 on. Append new entries at the bottom; never rewrite an old result (if a
later run changes it, add a new entry that supersedes).*

Companion docs: [LOG](LOG.md) (chronological session journal) · [DECISIONS](DECISIONS.md)
(architecture choices) · [BOWG-Phase0-Findings](BOWG-Phase0-Findings.md) (narrative) · [STUDYLIST](STUDYLIST.md)
(concepts). This file is the **evidence trail**: every number we trust traces to
an entry here.

All runs use the project venv: `.venv/bin/python <script>`. Data files are
gitignored; scripts + this log are the durable record.

## Template

```
## E## — <title>            (YYYY-MM-DD)
- **Question:** what we're testing / hypothesis.
- **Method:** script, data source, key parameters, train/test split.
- **Result:** the numbers.
- **Verdict:** what we concluded + any decision it triggered.
- **Reproduce:** the command.
- **Caveats / links:** honest limits; pointers to [DECISIONS](DECISIONS.md), STUDYLIST IDs.
```

## Summary

| ID | Experiment | Headline result |
|----|-----------|-----------------|
| E01 | Open-Meteo sanity check | Bahrain peak 35.7 °C (key-free reference) |
| E02 | ERA5 0.25° gridded pull | 36.1 °C; matches Open-Meteo +0.4 °C — pipeline valid |
| E03 | ARCO-ERA5 verification | 36.1 °C; matches CDS −0.04 °C — public-Zarr shortcut real |
| E04 | Land–sea mask grid | Bahrain cells 5–18% land → read as sea |
| E05 | ERA5-Land 0.1° probe | 38.5 °C; +2.4 vs 0.25° but still short |
| E06 | OBBI ground truth + moat recon | Real airport 44.0 °C (+7.9 vs ERA5); 3/4 moat sources open |
| E07 | Diurnal bias curve | Bias swings 0 → −6.2 °C across the day (6.4 °C) |
| E08 | Hour-of-day correction | Test RMSE 3.15 → 1.20 °C out-of-sample |
| E09 | Feature-based correction | 1.20 → 1.15 °C only: residual is external |
| E10 | Bahrain Open Data station survey | Temp is national-only; 5–7 spatial stations are air-quality-only |
| E13 | Retrain on OBBI's own cell | 1.25 °C on one test summer; land fraction alone doesn't predict the bias |
| E14 | Regional transfer (Dhahran, Doha) | Transfer halves error at Dhahran, doubles it at Doha |
| E15 | Ten summers, leave-one-year-out | Honest RMSE 1.35 °C (1.24–1.56 by year) vs 3.19 raw |
| E16 | Hot tail: mean bias vs quantile mapping | Mean bias wins (1.35 vs 1.51 °C); the hot-hour miss was mostly a metric artifact |
| E17 | Model side or thermometer side? | The difference between stations is in ERA5, not the thermometers |
| E18 | Why ERA5's Doha box runs hotter | Over OBBI, ERA5 behaves like sea (Bowen ratio ~0, air too humid) |
| E19 | BOWG vs Open-Meteo | Same hours 2017–2025: raw 3.22, Open-Meteo 1.75, BOWG 1.36 °C |
| E20 | BOWG's correction on the 9 km IFS | 1.35–1.37 °C: same as BOWG on ERA5 |
| E21 | Average of corrected ERA5 and IFS | 1.22 °C, better than either in every summer |
| E22 | ERA5 vs satellite sea temperature | ERA5's sea is right around Bahrain (bias ≤ 0.24 °C) |
| E23 | ERA5's land-sea mask vs the real coastline | Mask ≤ 20% land everywhere; one cell is really 55% land |
| E24 | Maldives (VRMM): a near-sea island | Raw 2.06 °C; −3 °C midday bias even on a ~2 km island |
| E25 | Malta (LMML): a 12%-land cell like OBBI's | Raw 3.19 °C, same as Bahrain; too cool by day, too warm by night |
| E26 | GCC panel, 13 stations | Cells ERA5 runs as water: afternoon −3.6 °C; as land: −0.3 °C. Dhahran is 0.4998 land |
| E27 | Singapore (WSSS) | Raw 1.86 °C; Bahrain's pattern, smaller swing |
| E28 | The Maldives' cold nights | ERA5-side at the central/northern atolls, deeper on rainy nights; absent at Gan |
| E29 | The 50%-land line over 10 summers | Kuwait and Dubai break the rule every year: the 0.25° mask misleads near 0.5 |

---

## E01 — Open-Meteo sanity check            (2026-05-22)
- **Question:** what does real Bahrain summer temperature look like, fast, with no account?
- **Method:** `phase0/sanity_check_openmeteo.py`. Open-Meteo archive API (ERA5-derived), Manama point, 15–22 Jul 2023, hourly 2m temp/RH/apparent.
- **Result:** peak 35.7 °C; "feels like" 42.9 °C at 75% RH. All temps in plausible range.
- **Verdict:** plausible numbers; adopt Open-Meteo as a validation reference, not a source ([DECISIONS](DECISIONS.md)). 35.7 °C looked suspiciously low → flagged marine smearing.
- **Reproduce:** *script not preserved* (was `.venv/bin/python phase0/sanity_check_openmeteo.py`)
- **Caveats:** point JSON, not gridded; same ERA5 limitation as everything downstream.

## E02 — ERA5 0.25° gridded pull + validation            (2026-05-22)
- **Question:** can we pull the real gridded ERA5 file BOWG will own, and is it correct?
- **Method:** `phase0/fetch_era5_bahrain.py`. CDS `reanalysis-era5-single-levels`, 2m temp, box 24–27 N/49–52 E, 15–22 Jul 2023. Opened in xarray, K→C.
- **Result:** 13×13 @ 0.25°. Manama cell peak 36.1 °C (Open-Meteo +0.4 °C). Domain peak 49.5 °C inland; 16.1 °C spread across the box.
- **Verdict:** pipeline correct (independent agreement). Marine-smear quantified.
- **Reproduce:** *script not preserved* (was `.venv/bin/python phase0/fetch_era5_bahrain.py`)
- **Caveats:** needs `~/.cdsapirc` + ERA5 licence accepted. STUDYLIST S1–S4.

## E03 — ARCO-ERA5 public-Zarr verification            (2026-05-22)
- **Question:** does Google's public ARCO-ERA5 Zarr match our CDS pull (i.e., can we skip building ingestion)?
- **Method:** `phase0/verify_arco_era5.py`. `xarray.open_zarr` on `gs://gcp-public-data-arco-era5/...`, anonymous, same cell/window.
- **Result:** 36.1 °C, −0.04 °C vs our CDS pull. Opened in 6.9 s, 273 vars, no GCP account.
- **Verdict:** shortcut is real → consume ARCO, mirror Gulf subset, drop bespoke ingestion ([DECISIONS](DECISIONS.md)). Added `gcsfs`.
- **Reproduce:** `.venv/bin/python phase0/verify_arco_era5.py`
- **Caveats:** spatially-chunked → efficient for maps, not long point series. STUDYLIST S9–S11.

## E04 — Land–sea mask grid            (2026-05-22)
- **Question:** how much land does each cell over Bahrain actually contain — can a wider box capture Bahraini land?
- **Method:** `phase0/land_sea_mask_grid.py`. ERA5 land fraction + peak temp over the Gulf box, from ARCO.
- **Result:** Bahrain cells 5–18% land, read 34–36 °C (= sea); 100%-land Saudi/Qatar cells read 47–49 °C. Temperature ≈ readout of land fraction.
- **Verdict:** widening captures Saudi/Qatari land, never Bahraini. At 0.25° the island never dominates a cell — a hard resolution ceiling.
- **Reproduce:** *script not preserved* (was `.venv/bin/python phase0/land_sea_mask_grid.py`)
- **Caveats:** land-sea mask read at a real timestamp (1900 floor is empty). STUDYLIST S5–S6.

## E05 — ERA5-Land 0.1° probe            (2026-05-22)
- **Question:** does finer, land-only ERA5-Land give Bahrain its own land cells?
- **Method:** `phase0/fetch_era5land_bahrain.py`. CDS `reanalysis-era5-land`, 0.1°, same window.
- **Result:** only 6 land cells over the island; LAND peak 38.5 °C (+2.4 vs 0.25°), still ~11 °C below mainland.
- **Verdict:** helps but doesn't solve — ERA5-Land refines the surface but inherits ERA5's coarse atmosphere (land-surface ≠ atmospheric downscaling).
- **Reproduce:** *script not preserved* (was `.venv/bin/python phase0/fetch_era5land_bahrain.py`)
- **Caveats:** OBBI not yet involved. STUDYLIST S13–S14.

## E06 — OBBI ground truth + moat accessibility recon            (2026-05-22)
- **Question:** what does a real Bahraini thermometer read, and is local observation data obtainable?
- **Method:** `phase0/fetch_obbi_metar.py` (Iowa Mesonet, OBBI, same window) + web recon of Bahrain Met / AERONET / SCE air quality.
- **Result:** OBBI peak **44.0 °C** (ERA5 +7.9, ERA5-Land +5.5). Noon 42 °C / 17 °C dewpoint ≈ 24% RH (ERA5 implied 55–75%). 3/4 moat sources openly accessible.
- **Verdict:** the 8 °C gap is the project thesis, measured. Adopt OBBI METAR as ground truth/calibration source; moat moves Phase 4 → Phase 1 ([DECISIONS](DECISIONS.md)).
- **Reproduce:** `.venv/bin/python phase0/fetch_obbi_metar.py`
- **Caveats:** OBBI is coastal → under-reads the interior. STUDYLIST S17–S18, S21.

## E07 — Diurnal bias curve            (2026-05-22)
- **Question:** is the cool-bias constant, or does it vary by hour of day?
- **Method:** `phase0/diurnal_bias.py`. 24-hour climatology at OBBI: OBBI vs ERA5 vs ERA5-Land.
- **Result:** ERA5 bias ~0 at dawn (+0.2 °C at 5h local) → −6.2 °C at 2 p.m.; 6.4 °C swing. ERA5 cell ~flat (33.8–34.4 °C) all day; station swings 34.6→40.6 °C.
- **Verdict:** the bias is a *missing diurnal cycle*, not an offset (sea heat capacity damps the day). A flat correction can't work. STUDYLIST S15–S16.
- **Reproduce:** *script not preserved* (was `.venv/bin/python phase0/diurnal_bias.py`)
- **Caveats:** single 8-day window; superseded as a *correction* by E08's trained version.

## E08 — Hour-of-day bias correction (train/test)            (2026-05-22)
- **Question:** can an hour-of-day correction beat raw + flat-offset out-of-sample?
- **Method:** `phase0/fetch_era5_summers.py` + `bias_correction_experiment.py`. Train JJA 2022, test JJA 2023, 2208 hrs each. ERA5 at OBBI cell vs OBBI obs.
- **Result:** test RMSE raw 3.15 → flat 2.10 → **hour-of-day 1.20 °C**; MAE 2.44 → 0.91; bias zeroed. 62% cut vs raw, 43% vs flat.
- **Verdict:** generalizes across years (no leakage). But per-station only; ~1.2 °C residual remains. STUDYLIST S24–S26.
- **Reproduce:** *script not preserved* (was `.venv/bin/python phase0/fetch_era5_summers.py && .venv/bin/python phase0/bias_correction_experiment.py`)
- **Caveats:** corrects ERA5 *at OBBI*, does not transfer to the island interior.

## E09 — Feature-based correction (does ERA5 explain its own residual?)            (2026-05-22)
- **Question:** can ERA5's own dewpoint/wind/season explain the ~1.2 °C residual from E08?
- **Method:** `phase0/fetch_era5_covars_summers.py` + `feature_bias_correction.py`. OLS (numpy), ERA5-derived predictors only (no station obs, to keep spatial transfer possible). Same 2022→2023 split.
- **Result:** hour-of-day 1.20 → feature model **1.15 °C RMSE (+5% only)**. Coeffs: dry clear afternoons grow the bias (+0.21), windy afternoons shrink it (−0.20) — small.
- **Verdict:** the residual is **external** — not in ERA5. Independent observations (the moat) are *required*, not optional, to go further. Decisive negative result. STUDYLIST S29.
- **Reproduce:** *script not preserved* (was `.venv/bin/python phase0/fetch_era5_covars_summers.py && .venv/bin/python phase0/feature_bias_correction.py`)
- **Caveats:** linear model; a nonlinear one (sklearn, not yet added) might gain a little, but headroom looks small.

---

## E10 — Bahrain Open Data station survey            (2026-05-23)
- **Question:** how many Bahraini sites log *temperature* (not just PM2.5), at what cadence/history? Enough spatial anchors for leave-one-station-out (S27)?
- **Method:** `phase0/survey_bahrain_opendata.py` (catalog scan, 493 datasets) + `phase0/survey_bahrain_weather_detail.py` (inspect weather/AQ datasets). Portal: data.gov.bh, OpenDataSoft Explore API v2.1.
- **Result:** Temperature/humidity/wind/rainfall exist but **national monthly aggregates only** (no station field; temp 2011–2025, rainfall 2005–2025). Per-station datasets are **air-quality only** (5 stations monthly / 7 yearly: Asker, Awali, Bahrain Fort, Gallali, Sitra, Central Store, Hidd) reporting pollutants (SO₂/NO₂/PM/O₃, µg/m³), annual/monthly means — **no temperature/met fields**.
- **Verdict:** open portal gives **no additional spatial temperature anchors**. Hourly air temp is still effectively OBBI-only → leave-one-station-out not yet possible from open data. Bahrain is **under-instrumented in *open* temperature data** (itself a finding / argument for BOWG).
- **Reproduce:** *script not preserved* (was `.venv/bin/python phase0/survey_bahrain_opendata.py && .venv/bin/python phase0/survey_bahrain_weather_detail.py`)
- **Leads opened:** (1) the 5–7 SCE air-quality stations are real located points; air-quality monitors often also record weather variables, so a data-sharing request could add spatial temperature (unverified); (2) check Iowa Mesonet for additional BH METAR stations (E10b); (3) raises priority of satellite thermal (E11). National monthly temp series = useful aggregate cross-check. *(Caveat: survey script's "SPATIAL" heuristic false-fired on the Arabic month field `shhr`.)*

## E13 — Retrain on OBBI's own cell (domain-bug fix)            (2026-12-03)
- **Question:** the Phase 1 model was trained on cell 26.00/50.50, but OBBI snaps to 26.25/50.75. Does retraining on the station's own cell change the correction?
- **Prediction (maintainer, recorded before the result):** bigger afternoon correction, same error. Falsifiers: peak offset ≤ old 6.3 °C; RMSE moves > 0.2 °C from 1.44.
- **Method:** `phase1/_pull_training_era5.py` (now 26.25/50.75) + `phase1/train_correction.py`. Same split: train JJA 2022, test JJA 2023, 2208 h each. Land fraction from ERA5 `land_sea_mask`: old cell **18%**, new cell **11%**.
- **Result:** test RMSE raw 3.18 → flat 2.12 → **hour-of-day 1.25 °C** (old cell: 3.60 → 2.52 → 1.44). Peak offset **−5.25 °C** at 10 UTC (old −6.29). Night offsets ~0.5 °C larger (ERA5 cooler at night here).
- **Verdict:** prediction half wrong — the correction got *smaller*, not bigger, despite less land. Error "same" survived by 0.01 °C on our own threshold (−0.19). The new cell's raw ERA5 is already closer to OBBI, so **land fraction alone does not predict the bias** — a warning for any transfer rule based on land fraction only (S27/S28). Smoke test: OBBI 2023-07-19 13 UTC raw 35.3 → corrected 39.0 vs observed ~44 — the mean-bias hot-tail under-correction, visible on the hottest day.
- **Reproduce:** `.venv/bin/python phase1/_pull_training_era5.py && .venv/bin/python phase0/fetch_obbi_metar.py && .venv/bin/python phase1/train_correction.py`
- **Caveats:** two summers only. OBBI sits ~1 km past the cell edge (50.63 vs 50.625), so "its own cell" is a near-tie with 26.25/50.50.

## E15 — Ten summers, leave-one-year-out            (2026-12-03)
- **Question:** with 10 summers instead of 2, what is the honest error of the hour-of-day correction at OBBI's cell, how much does it vary by year, and does more data shrink the hot-tail under-correction?
- **Prediction (recorded before the result):** hot tail does *not* shrink — more years of the same mean-bias method can't fix a structural flaw. Maintainer: no separate guess.
- **Method:** `phase1/_pull_training_era5.py` + `phase0/fetch_obbi_metar.py` (per-summer caches, JJA 2016–2025) + `phase1/train_correction.py`. 22,070 paired hours. Leave-one-year-out: train on 9 summers, test on the 10th, ×10. Hot tail = test hours with OBBI ≥ its 95th percentile. Shipped model trained on all 10.
- **Result:** hour-of-day RMSE **1.35 °C mean, range 1.24–1.56** (raw 3.19, flat 2.23). Hot-tail bias **−2.25 °C mean, −1.6 to −2.9, negative every year**. Offsets stable (−5.14 .. −0.11 vs −5.25 .. −0.29 from 2 summers). 2023 test with 9 training summers: 1.24 vs 1.25 with 1 — more training data did not lower the error.
- **Verdict:** the 1.25 °C headline (E13) was a good year, not the typical one; the honest figure is ~1.35 °C, ±0.15 by year. More data buys *stable offsets*, not lower error — the residual is day-to-day weather a climatology can't see (E09 again). Hot-tail prediction confirmed: a consistent ~2 °C cool miss on the hottest hours, every year → needs a different method (quantile mapping, or features of the hot day), not more of the same. **[Retracted by E16: the miss is mostly outcome conditioning; on predicted-hot hours the model is within +0.26 °C.]**
- **Reproduce:** `.venv/bin/python phase1/_pull_training_era5.py && .venv/bin/python phase0/fetch_obbi_metar.py && .venv/bin/python phase1/train_correction.py`
- **Caveats:** JJA only (API now refuses to correct other months). 2016 OBBI reports hourly, later years half-hourly; snapped to hourly either way.

## E16 — Hot tail: mean bias vs quantile mapping            (2026-12-05)
- **Question:** does per-hour quantile mapping (QM) fix E15's −2.25 °C hot-tail under-correction, and at what cost?
- **Predictions (recorded before the result):** maintainer: QM *lowers* overall RMSE. Claude: QM raises RMSE slightly, closes the distribution gap, and the observed-hot-hours bias stays clearly negative for both methods (outcome conditioning).
- **Method:** `phase1/experiment_hot_tail.py`. Same 10 summers, leave-one-year-out. Three hot-tail metrics, because selecting hours by the *observed* extreme biases any predictor cool: bias on obs-top-5% hours, bias on predicted-top-5% hours, and p95(corrected) − p95(obs).
- **Result (mean of 10 held-out summers):** RMSE mean 1.35 vs **QM 1.51 (worse every year)**. Obs-hot bias −2.25 vs −1.80. **Pred-hot bias +0.26 vs +1.57.** p95 gap −0.77 vs **−0.04**.
- **Verdict:** maintainer's prediction wrong; Claude's right. More important: **E15's "hot tail" was mostly a metric artifact** — when the mean model predicts its hottest hours it is within +0.26 °C; the −2.25 comes from conditioning on observed extremes (the unpredictable kick). QM matches the distribution but over-forecasts heat by 1.6 °C when it predicts it (false alarms). **Keep mean bias for point values; QM is the right tool for distribution products** (e.g. hours above 45 °C per summer). E15's verdict "needs a different method" is retracted.
- **Reproduce:** `.venv/bin/python -m phase1.experiment_hot_tail`
- **Caveats:** OBBI METAR temps are whole degrees, so p95 gaps move in ~1 °C steps per year; the 10-year means are smoother. QM per hour uses ~830 training values per hour.

## E14 — Regional transfer test (does OBBI's correction work elsewhere?)            (2026-12-05)
- **Question:** BOWG applies OBBI's offsets to 5 Bahrain cells without ground truth. How much error does that act pick up at stations that *do* have thermometers?
- **Predictions (recorded before the result):** maintainer: at Dhahran it **hurts**, "since the geography is different". Claude: hurts at Dhahran, overheating afternoons (its cell is 50% land vs OBBI's 11%), possibly no better than raw.
- **Method:** `phase1/experiment_transfer.py`. Stations OEDR (Dhahran, cell 26.25/50.25, 50% land) and OTHH (Doha Hamad, cell 25.25/51.50, 57% land), JJA 2016–2025, leave-one-year-out. Per station: raw ERA5; **transfer** (OBBI's offsets, trained without the test year); **local** (the station's own offsets). Station QC: obs > 6 °C from their 5-hour median dropped (OEDR 17, OTHH 1, OBBI 1).
- **Result (RMSE °C, mean of 10 held-out summers):** OEDR raw 3.33 → **transfer 1.68** → local 1.33 (penalty +0.36). OTHH raw 1.70 → **transfer 3.53** → local 1.36 (penalty +2.17); at Doha, OBBI's offsets overheat 11:00–16:00 local by +5 to +6 °C.
- **Verdict:** both predictions **wrong** for Dhahran: transfer halves its error. At Doha transfer doubles the error vs doing nothing. **Land fraction again fails to predict the bias** (second time after E13): Dhahran's 50%-land cell is as cool-biased as OBBI's; Doha's 57% cell is nearly unbiased. What does predict it is unknown (sea breeze, station siting, model land surface are candidates). Consequence: a transferred correction can halve or double the error, and we can't yet tell which in advance. The API's "likely better than raw" claim for the 5 Bahrain transfer cells was **removed**.
- **Reproduce:** pull ERA5 + METAR for both stations (see the script's docstring), then `.venv/bin/python -m phase1.experiment_transfer`
- **Caveats:** two analogue stations only, neither in Bahrain. Bahrain's transfer cells are ≤30 km from OBBI, closer than either.

## E17 — Why stations differ: model side or thermometer side?            (2026-12-05)
- **Question:** E14 found OBBI's correction halves the error at Dhahran but doubles it at Doha. Is Doha different because (A) ERA5's box runs hotter there, or (B) its thermometer runs cooler?
- **Predictions (recorded before the result):** maintainer: **(A)**, possibly urban heating around the 2022 World Cup. Claude: (A), low confidence.
- **Method:** `phase1/experiment_diurnal_decomp.py`. Mean JJA day per station (ERA5 box vs thermometer, by local hour) and afternoon error per year, 2016–2025, E14 caches.
- **Result (14:00 local, °C, ERA5 box / thermometer):** OBBI 34.0 / 38.9; Dhahran 38.1 / 43.2; Doha **40.0** / 39.1. OBBI's box is nearly flat all day (33.3–34.0, sea-like); Doha's has a full land-style cycle. Doha's afternoon error is +0.6 to +1.3 every year, with no trend.
- **Verdict:** maintainer's (A) is **right**. OBBI and Doha thermometers read the same afternoons, but ERA5's Doha box runs 6 °C hotter, so the failure is entirely on the model side. Dhahran's E14 "success" was a **coincidence**: its box runs 4 °C hotter than OBBI's *and* its (inland, desert) thermometer runs 4 °C hotter, so they cancel. The urban-heating mechanism isn't supported: ERA5 has no city surface, so city heat would raise the thermometer and *enlarge* the error, and Doha's summer error shows no drift (the World Cup was Nov–Dec, outside JJA anyway). Open question: Dhahran and Doha boxes have similar land fractions (50/57%) yet Doha's runs 2 °C hotter, which points to how ERA5 describes the land (soil, vegetation, moisture).
- **Reproduce:** `.venv/bin/python -m phase1.experiment_diurnal_decomp`
- **Caveats:** urban heat shows most at night; an annual afternoon mean is a weak test of it.

## E18 — Why does ERA5's Doha box run hotter? Land description, energy budget, dewpoint, timing            (2026-12-05)
- **Question:** E17 found ERA5's Doha box runs 2 °C hotter on summer afternoons than Dhahran's (similar land fraction) and 6 °C hotter than OBBI's. Why?
- **Predictions (recorded before the result):** both: ERA5 gives Doha **drier soil**, so more energy heats the air. Maintainer added: check **dewpoint**, which "may explain things differently", and check whether report **timing** differs between stations.
- **Method:** `phase1/experiment_land_surface.py`. JJA 2023, 4 afternoon + 4 night hours/day, all three cells read from the same ERA5 chunks. Static fields, soil water layer 1, sensible and latent heat flux (hourly accumulations converted to upward W/m²), 10 m wind, 2 m dewpoint; station dewpoint and report minutes from raw METAR.
- **Result:**
  - Soil water ≈ 0 in all three cells (0.000–0.004 m³/m³). ERA5 soil type: OBBI and Dhahran "none/water", Doha "medium-fine". Vegetation 0 everywhere.
  - Afternoon sensible / latent heat (W/m²): **OBBI −7 / 161; Dhahran 94 / 108; Doha 140 / 64**. Bowen ratio ~0 / 0.9 / 2.2.
  - Afternoon dewpoint, ERA5 vs station (°C): **OBBI 26.8 vs 20.6; Dhahran 21.6 vs 9.9; Doha 20.2 vs 21.2**. Night: 27.0 vs 22.7; 22.6 vs 16.3; 23.4 vs 21.3.
  - Report minutes: OBBI :00 and :30 (50/50); Dhahran and Doha :00 only.
- **Verdict:**
  - **Drier soil: wrong** (soil is ~0 everywhere). The mechanism behind it holds: Doha's box sends most energy into heating air (Bowen 2.2), OBBI's box behaves as pure sea (sensible heat slightly negative; its 11% land contributes nothing visible), Dhahran sits between. Effective "landness" differs far more than land fraction (57% vs 50%) suggests. Candidate explanation, **not tested**: classification blurred by regridding from ERA5's native grid to ARCO's 0.25°.
  - **Dewpoint (maintainer's idea): the key result.** The humidity error tracks the temperature error: where ERA5 is too cool it is also far too humid (OBBI +6 °C, Dhahran +12 °C dewpoint); where temperature is right, humidity is right (Doha). ERA5 places a **marine air mass** over these coastal land stations. Dhahran's good temperature transfer (E14) would **not** hold for humidity.
  - **Timing: ruled out.** Every station reports on the hour, so snapping adds no offset.
- **Reproduce:** `.venv/bin/python -m phase1.experiment_land_surface`
- **Caveats:** one summer; ERA5 fluxes are box averages, so the sea part of each box dominates its latent heat; ARCO's 0.25° fields are regridded, so static fields may be interpolated.

## E19 — Does BOWG beat Open-Meteo, what most people already use?            (2026-12-05)
- **Question:** at OBBI, is BOWG's corrected series more accurate than the free Open-Meteo historical archive?
- **Predictions (recorded before the result):** maintainer: Open-Meteo does **worse**, "since we still haven't resolved the core problem". Claude: Open-Meteo **matches or comes close** (RMSE 1.3–1.8 °C), assuming its default blends in ERA5-Land.
- **Method:** `phase1/experiment_openmeteo_benchmark.py`. OBBI, JJA 2016–2025, hourly, against the station. Raw ERA5 (ARCO); BOWG scored leave-one-year-out; Open-Meteo archive models `best_match` (default), `era5_land`, `era5`, `ecmwf_ifs` (~9 km, from 2017). Scored on shared hours (2017–2025, 19,868 h).
- **Result (RMSE / afternoon bias / 04:00-local bias, °C):** raw ERA5 3.22 / −4.6 / −0.3; Open-Meteo ERA5 3.23 / −4.6 / −0.3; Open-Meteo ERA5-Land 2.76 / −3.2 / −1.6; **Open-Meteo default 1.75 / −0.4 / −1.8**; **BOWG 1.36 / 0.0 / 0.0**. Open-Meteo's default is identical to `ecmwf_ifs` from 2017 at this point. On its own hours (2016–2025) the default scores 1.84.
- **Verdict:** maintainer's prediction **right**: BOWG is ~22% more accurate than the free default. Claude's premise **wrong**: the default at OBBI is the ~9 km ECMWF IFS analysis, not ERA5-Land, and ERA5-Land is itself 3 °C too cool in the afternoon. The 9 km model mostly fixes the afternoon marine problem (resolution helps; supports the KAUST 5 km comparison) but runs ~1.8 °C too cold at night; BOWG corrects every hour. Candidate next experiment: apply BOWG's correction to IFS 9 km. Caveat: operational IFS changes versions over time, unlike ERA5.
- **Reproduce:** `.venv/bin/python -m phase1.experiment_openmeteo_benchmark`
- **Caveats:** one station; Open-Meteo snaps OBBI's coordinates to each model's own grid cell; Open-Meteo's model selection for `best_match` may change over time.

## E20 — BOWG's correction applied to the ~9 km ECMWF IFS analysis            (2026-12-05)
- **Question:** E19 showed the 9 km IFS analysis (Open-Meteo's default at OBBI) gets afternoons nearly right raw. Does an hour-of-day correction on top of it beat BOWG's 1.36 °C?
- **Predictions (recorded before the result):** maintainer: **about the same** (1.25–1.45 °C), asking whether "even just 9 km can make a difference". Claude: about the same, maybe a small win (~1.3); forward-in-time test somewhat worse due to model upgrades.
- **Method:** `phase1/experiment_ifs_correction.py`. OBBI, JJA 2017–2025. Hour-of-day mean-bias correction on IFS, validated leave-one-year-out and **forward in time** (each summer corrected using earlier summers only). Raw IFS error by year and hour to expose model-version drift.
- **Result (RMSE °C, mean over summers):** IFS raw 1.75; **IFS + correction 1.37 (LOYO), 1.35 (forward)**; BOWG on ERA5 1.36. Per year, each wins some summers (IFS: 2022, 2024; ERA5: 2018, 2021). Raw IFS night bias ~−1.9 °C every summer 2017–2024, then **−1.0 in 2025**; that summer the correction trained on earlier years made IFS slightly worse than raw (1.47 vs 1.45).
- **Verdict:** both predictions **right**. Resolution matters a great deal for *raw* data (1.75 vs 3.22 °C) but not after correction: two very different models converge on ~1.35 °C. The limit is now the **method** (a climatological hour-of-day offset), not the model: the remaining error is day-to-day weather neither model sees at OBBI. The 2025 jump is consistent with an IFS upgrade in late 2024, and shows the risk of correcting an operational model; keep BOWG on ERA5 (frozen model). Next candidate: average the two corrected series, in case their day-to-day errors are partly independent.
- **Reproduce:** `.venv/bin/python -m phase1.experiment_ifs_correction`
- **Caveats:** one station; the 2025 shift is attributed to a model upgrade by timing only.

## E21 — Average corrected ERA5 and corrected 9 km IFS            (2026-12-05)
- **Question:** E20 found both corrected models stall at ~1.35 °C. If their remaining day-to-day errors are partly independent, does averaging the two beat that floor?
- **Predictions (recorded before the result):** maintainer: none given. Claude: a small gain, ~1.25–1.30 °C, since the models share physics and observations.
- **Method:** `phase1/experiment_ensemble.py`. OBBI, JJA 2017–2025, 19,868 h. Both corrections leave-one-year-out; equal-weight average; correlation of the two error series.
- **Result:** error correlation **r = 0.60** (theory for averaging two equal predictors: × √((1+r)/2) = × 0.90). RMSE: BOWG 1.36, IFS corrected 1.37, **average 1.22 °C**. The average beats **both** components in **every one of 9 summers**. By hour: ERA5 better at night (02:00 local 1.12 vs 1.48), IFS better by day (10:00 local 1.32 vs 1.70).
- **Verdict:** the ~1.35 floor is a single-model floor, not a hard one: two partly independent models cancel ~10% of the residual, exactly as the correlation predicts. Claude's prediction slightly too pessimistic. Next candidate: **hour-dependent weights** (ERA5 at night, IFS by day), validated leave-one-year-out to avoid overfitting.
- **Product implication (not acted on):** serving the average adds a second source (operational IFS via Open-Meteo) and inherits its upgrade drift (E20). Needs a DECISIONS entry before any API change.
- **Reproduce:** `.venv/bin/python -m phase1.experiment_ensemble`
- **Caveats:** one station; IFS available from 2017; Open-Meteo's terms and ECMWF open-data licensing to check before serving.

## E22 (marine O1) — Does ERA5 see Bahrain's coastal sea temperature?            (2026-12-05)
- **Question:** in summer, is ERA5's sea-surface temperature (SST) around Bahrain warmer, cooler or about the same as the 1 km satellite analysis (NASA MUR)? And what does the 28 km grid blur away nearshore?
- **Predictions (recorded before the result):** maintainer: **about the same**, "if it's mostly sea around its grid". Claude: cell averages about the same (|bias| < 0.5 °C), since ERA5 takes its SST from a satellite analysis (OSTIA) rather than simulating it; but shallow nearshore water 1–2 °C warmer in MUR than the ERA5 cell it sits in.
- **Method:** `phase1/experiment_sst_coastal.py`. JJA 2016–2025, daily at 09 UTC. Box 25.6–26.7 N, 50.2–51.0 E. ERA5 SST (ARCO) per 0.25° cell vs MUR averaged over the same cell footprint; MUR pixels split by distance to land.
- **Result (7 summers, 2016–2022, 644 days; NOAA ERDDAP was down for 2023–2025):**
  - **MUR has no land mask for Bahrain.** It reports a "sea" temperature over the island while masking Saudi Arabia and Qatar. On one July day this fake sea was ~34.9 °C over Riffa and Awali (~2 °C above the surrounding sea); averaged over summer it is 32.8 °C, close to the real sea. Bahrain's islands are therefore masked with Natural Earth 10 m land (6 islands, 577 MUR pixels).
  - **Per cell (after masking):** ERA5 minus MUR bias −0.08 to +0.24 °C, RMSE 0.43–0.54 °C, day-to-day correlation 0.96–0.97 in every cell. Largest (+0.13 to +0.24) in the southern and western cells near Bahrain and the Saudi coast; fully offshore cells |bias| ≤ 0.08.
  - **By distance to land (MUR minus ERA5, summer mean):** 0–2 km −0.12; 2–5 km −0.12; 5–10 km −0.15; 10–20 km −0.13; >20 km −0.04 °C. No nearshore warm signal.
  - Warmest water: Gulf of Salwa (~25.96 N, 50.95 E), summer mean ≥ 33.15 °C, captured by ERA5 too.
- **Verdict:** maintainer's prediction (**about the same**) **right**, offshore and nearshore. Claude's cell-average prediction right; Claude's nearshore prediction (1–2 °C warmer in MUR) **wrong**. At the scale satellite analyses resolve, ERA5's sea is right around Bahrain; its errors over Bahrain are in the air over land (E18), not the sea. MUR itself varies only 0.2–0.3 °C within a 0.25° cell, so small shallow hot spots (e.g. Tubli Bay, tidal flats) are below what this test can see. Side finding: a widely used 1 km SST analysis treats Bahrain as sea; anyone averaging "SST around Bahrain" from it must mask the island.
- **Next:** finer data for shallow bays (Landsat thermal, ~100 m, or in-water measurements); fill in 2023–2025 when ERDDAP is back.
- **Reproduce:** `.venv/bin/python -m phase1.experiment_sst_coastal`
- **Caveats:** MUR is an interpolated analysis, smoother than raw satellite pixels near coasts; Natural Earth's coastline is coarse and may miss recent reclamation; both datasets are foundation SST (no afternoon skin warming); 09 UTC daily only.

## E23 — Does ERA5's land-sea mask put Bahrain's land where it really is?            (2026-12-05)
- **Question:** the landing-page map labelled each cell with ERA5's sea share, but the drawn coastline visibly disagreed (the maintainer spotted it: the cell over Zallaq and Awali looked half land, not 18%). How does ERA5's land fraction compare with the real coastline, cell by cell?
- **Predictions:** none recorded; this was measured as soon as the mismatch was noticed.
- **Method:** `phase1/experiment_coastline_vs_mask.py`. ERA5 `land_sea_mask` (ARCO, 2023-07-01) vs the share of each 0.25° cell (centred on its grid point) inside Bahrain's geoBoundaries ADM0 outline (OpenStreetMap-derived, includes reclaimed land), sampled 120 × 120.
- **Result (land share, ERA5 vs real):** 26.25 N 50.50 E 11% vs 35%; 26.25 N 50.75 E (OBBI) 11% vs 7%; 26.00 N 50.50 E 18% vs **55%**; 26.00 N 50.75 E 20% vs **1%**; 25.75 N 50.50 E 5% vs 5%; 25.75 N 50.75 E 13% vs 6%. Total over the six cells: ERA5 0.78 cells of land, real 1.09.
- **Verdict:** ERA5 doesn't only under-count Bahrain's land (about 30% less in total); it smears it. The cell that is really half land gets 18%, while a cell of open sea south-east of Sitra gets 20%. The likely cause is that ERA5 works on a coarser native grid (~31 km) and is interpolated to 0.25°, blurring the coastline. So "ERA5 treats Bahrain as X% sea" understates the problem in the west and overstates land elsewhere. Consistent with E13: land fraction alone does not predict a cell's bias.
- **Reproduce:** `.venv/bin/python -m phase1.experiment_coastline_vs_mask`
- **Addendum (same day, from the pre-launch audit):** ECMWF's definition of the land-sea mask (parameter 172) says grid boxes with a value of 0.5 or below "can only be comprised of a water surface". Every Bahrain cell is 20% or less, so in the model's physics Bahrain is very likely treated as water, not as a land-sea blend. This fits E18 (sea-like energy budget over OBBI). The 18% vs 20% contrast shows how blurred the mask is, but it does not drive the physics. Caveat: the 0.25° values are interpolated from the ~31 km native grid, where the threshold applies.
- **Caveats:** OSM coastline as of January 2023 (later reclamation missing); the ADM0 outline is land only, but small piers or causeways count as land; the interpolation explanation is inferred, not checked against ERA5's native grid.

## E24 / E25 — Beyond Bahrain: the Maldives (control) and Malta (replication)            (2026-12-07)
- **Question:** BOWG's explanation is that ERA5 treats a small *hot* island as sea and so misses afternoon land heating. Two tests of it outside the Gulf. **E24, the Maldives (VRMM, Velana airport, Hulhulé):** the island is also invisible to ERA5 (cell 4.25 N 73.50 E is 0% land, as are all its neighbours), but the real air there is nearly sea air too, so the explanation predicts a small error with little afternoon pattern. **E25, Malta (LMML, Luqa airport):** cell 35.75 N 14.50 E is 12% land (OBBI's is 11%; no Malta cell exceeds 15%), with hot dry summers, so the explanation predicts Bahrain's afternoon cool bias. Falsified if VRMM shows a Bahrain-sized afternoon cool bias, or LMML shows none.
- **Predictions (recorded before the result):** **E24 Maldives:** maintainer: raw error **similar to OBBI's (3.19 °C), maybe a bit smaller**, as temperature extremes are lower. Claude: **much smaller, ~1 °C, little hour-of-day pattern**, no strong afternoon cool bias. **E25 Malta:** maintainer: **same pattern as Bahrain, smaller** (afternoon cool bias, raw RMSE ~1.5–2.5 °C), as Malta's land heats less. Claude: same, ~2 °C.
- **Method:** `phase1/experiment_other_islands.py`. JJA 2016–2025 (same window as OBBI, so directly comparable; at VRMM this is the south-west monsoon, the wet season). ERA5 2 m temperature from ARCO at each station's nearest grid point; METAR via Iowa Environmental Mesonet; same spike QC as E14. Raw RMSE and mean bias by local hour; each station's own hour-of-day correction, leave-one-year-out.
- **Result (JJA 2016–2025, °C; bias = ERA5 − thermometer):**

  | Station | Raw RMSE | Afternoon bias (worst hour) | Night bias | Thermometer day–night range | ERA5 day–night range | Own correction RMSE |
  |---|---|---|---|---|---|---|
  | OBBI (Bahrain) | 3.19 | −5.1 (12:00) | −0.3 to −0.9 | 5.6 | 0.7 | 1.35 |
  | VRMM (Maldives) | 2.06 | −3.0 (13:00) | −0.9 to −1.1 | 2.5 | 0.7 | 0.93 |
  | LMML (Malta) | 3.19 | −4.7 (14:00) | **+1.1 to +1.8** | 7.6 | 1.2 | 1.48 |

- **Verdict:** **E24 Maldives:** maintainer's prediction (similar to OBBI, a bit smaller) is **closer**; Claude's (~1 °C, little pattern) is **wrong**. Even a ~2 km island's thermometer warms 2.5 °C by day while ERA5's sea-like cell barely moves, giving a −3 °C midday bias. **E25 Malta:** both predicted the afternoon cool bias (right) but a *smaller* error than Bahrain (**wrong**: identical 3.19 °C). Neither predicted Malta's night-time **warm** bias: real land cools at night, ERA5's sea doesn't, so the error flips sign. **Main finding:** in all three cells ERA5's day–night range is sea-like (0.7–1.2 °C) whatever the real one is, so the raw error tracks the real day–night swing, not how hot the climate is. Malta is milder than Bahrain but swings more (7.6 vs 5.6 °C), so its error is as large. This supports BOWG's explanation (island land treated as sea) in two new places, and refines it: ERA5 misses the *swing*, in both directions. BOWG's hour-of-day correction cuts the error by 54–56% at all three stations.
- **Reproduce:** pull inputs (see the script's docstring), then `.venv/bin/python -m phase1.experiment_other_islands`
- **Caveats:** one station per island; airport thermometers sit beside runways (tarmac may add midday heat, especially on tiny Hulhulé, much of it reclaimed land). VRMM's constant ~−1 °C night bias is unexplained (candidates: siting, ERA5's sea-air temperature there). JJA is the Maldives' wet monsoon; other seasons untested. Night bias at OBBI stays negative because Gulf nights stay hot and humid.

## E26 — GCC station panel: what predicts ERA5's error?            (2026-12-07)
- **Question:** E14 found land share doesn't predict the bias linearly (Dhahran 50% cool-biased, Doha 57% nearly unbiased); E25 suggested the real day–night swing does. ECMWF treats a cell as water if it is 50% land or less, so the land/water switch, not the share, may be what matters. 14 stations, JJA 2023–2025 (screen): coastal cells treated as water (Dhahran OEDR 50%, Dubai OMDB 42%, Jeddah OEJN 42%), coastal cells treated as land (Jubail OEJB 79%, Kuwait OKBK 52%, Doha OTHH 57%, Abu Dhabi OMAA 90%, Muscat OOMS 90%), interior 100%-land cells (Dammam KFIA OEDF, Al-Ahsa OEAH, Riyadh OERK, Qassim OEGS, Al Ain OMAL), plus a coast-to-interior line Dhahran → Dammam KFIA → Al-Ahsa → Riyadh. Falsified (for the switch) if water-treated cells are not clearly more cool-biased in the afternoon than land-treated ones.
- **Predictions (recorded before the result):** maintainer: interior stations run **too warm** in the afternoon (ERA5's desert heats more than the airport thermometer). Claude: interior **about right** (~1–1.5 °C, no strong afternoon pattern); water-treated cells (≤ 50%) carry Bahrain's afternoon cool bias, land-treated ones don't.
- **Method:** `phase1/experiment_gcc_panel.py`. JJA 2023–2025 (screen, 3 summers), nearest ERA5 grid point, same spike QC as E14. Land share read from ERA5's `land_sea_mask`; distance to coast from Natural Earth 10 m. Changes from the plan: Jubail (OEJB) dropped (IEM has only ~100 observations per summer); Kuwait airport is filed as OKKK, not OKBK. OBBI, VRMM, LMML and WSSS included for comparison (16 stations).
- **Result (JJA 2023–2025, °C; bias = ERA5 − thermometer; afternoon = 12:00–15:00 local, night = 00:00–05:00):**

  | Station | ERA5 land | Model sees | Coast km | Raw RMSE | Afternoon bias | Night bias | Real day–night range | ERA5 range |
  |---|---|---|---|---|---|---|---|---|
  | OBBI Bahrain | 0.106 | water | 2 | 3.17 | −4.8 | −0.6 | 5.5 | 0.7 |
  | OEDR Dhahran/Khobar | **0.4998** | water | 8 | 3.16 | −4.7 | +1.2 | 12.2 | 6.0 |
  | OEJN Jeddah | 0.42 | water | 4 | 2.62 | −3.5 | −1.0 | 7.8 | 4.6 |
  | OMDB Dubai | 0.42 | water | 4 | 2.10 | −1.5 | −2.0 | 7.3 | 7.2 |
  | OKKK Kuwait | 0.524 | land | 12 | 3.61 | −4.6 | −1.1 | 13.4 | 8.7 |
  | OTHH Doha | 0.570 | land | 1 | 1.73 | +0.6 | −1.4 | 7.0 | 9.1 |
  | OMAA Abu Dhabi | 0.90 | land | 8 | 1.30 | +0.7 | −0.9 | 9.7 | 11.0 |
  | OOMS Muscat | 0.90 | land | 4 | 2.56 | **+2.8** | +0.7 | 4.2 | 6.6 |
  | OEDF Dammam KFIA | 1.00 | land | 24 | 1.14 | −0.5 | +0.8 | 14.7 | 13.2 |
  | OEAH Al-Ahsa | 1.00 | land | 81 | 1.47 | −1.4 | −0.9 | 14.6 | 14.0 |
  | OMAL Al Ain | 1.00 | land | 99 | 1.32 | −0.8 | −0.4 | 12.2 | 11.4 |
  | OERK Riyadh | 1.00 | land | 349 | 1.03 | −0.1 | −0.8 | 13.9 | 14.3 |
  | OEGS Qassim | 1.00 | land | 515 | 1.08 | +0.3 | +0.3 | 15.8 | 15.4 |

  GCC + Bahrain means: water-treated cells raw 2.76, afternoon −3.6; land-treated 1.69, afternoon −0.3. Interior 1.21 vs coast 2.53. Correlation with afternoon bias over all 16 stations: land share r = +0.72; water flag −0.70; distance to coast +0.33; real day–night range +0.10.
- **Verdict:** maintainer's "interior too warm" **wrong**; Claude's "interior about right" **right** (raw 1.0–1.5 °C; only Al-Ahsa has a small, all-day cool offset). The land/water switch **largely holds**: every cell treated as water has an afternoon cool bias, and most land-treated cells don't. It resolves E14's puzzle: Dhahran's cell is 0.4998 land, just under the line, so the model runs it as water, and Doha's (0.570) as land. Two exceptions, both close to the line: Kuwait (0.524, treated as land, yet −4.6 in the afternoon) and Dubai (0.42, treated as water, yet ERA5's day–night range matches reality and its bias is a flat −1.5 to −2). A likely reason is that the threshold applies on ERA5's native ~31 km grid and the 0.25° values are interpolated (E23 caveat): a 0.25° value near 0.5 doesn't reliably say what the model ran (**inferred, not checked**). Inland, the cool bias is gone by Dammam KFIA, 24 km from the coast, where the cell is fully land. Muscat is the opposite case: ERA5 runs ~3 °C **too warm** in the afternoon, probably because its land cell includes hot rocky ground inland while the airport gets the sea breeze (inferred). **Correction to E25:** "the error follows the real day–night swing" holds only where ERA5 treats the cell as water. Inland the real swing is the biggest in the panel (14–16 °C), yet ERA5 reproduces it and the error is small. What matters is whether ERA5 runs the cell as land.
- **Reproduce:** pull inputs (see the script's docstring), then `.venv/bin/python -m phase1.experiment_gcc_panel`
- **Caveats:** a 3-summer screen, one station per city; the land/water label uses the 0.25° mask, not the native-grid mask the model uses; "distance to coast" is to the nearest Natural Earth coastline vertex (~1 km accuracy). Bias at a station also includes siting (runways, cities), which this can't separate.

## E27 — Singapore (WSSS, Changi)            (2026-12-07)
- **Question:** Changi's cell (1.25 N 104.00 E) is 21% land, so ERA5 treats it as sea, like OBBI (11%). Tropical and humid, real day–night swing ~6–7 °C. Does it show Bahrain's afternoon cool bias, and does the swing predict the size (E25)?
- **Predictions (recorded before the result):** maintainer: raw error **about the same as OBBI (~3 °C)**, too cool in the afternoon. Claude: same pattern, **smaller (~2–2.5 °C)**, as cloud and rain damp afternoon heating.
- **Method:** run inside E26's panel (`phase1/experiment_gcc_panel.py`), JJA 2023–2025.
- **Result:** raw RMSE **1.86 °C**; afternoon bias −2.3 °C (worst −2.4 at 14:00); nights +0.4 to +0.7 (ERA5 slightly warm). Real day–night range 3.3 °C, ERA5's 0.9.
- **Verdict:** maintainer's "about the same as OBBI" **wrong**; Claude's "same pattern, smaller" **right on the pattern**, a little high on the size (1.86 vs 2–2.5). Singapore shows Bahrain's signature: a cell treated as water, a sea-like ERA5 day, a cool afternoon. Smaller because Changi's real day–night swing in June–August is only ~3.3 °C, not the 6–7 °C assumed in the question (that figure was a climatological guess and was too high for this airport and season). Among water-treated cells the error does follow the real swing (VRMM 2.9 → 2.2, WSSS 3.3 → 1.9, OBBI 5.5 → 3.2, LMML 7.9 → 3.3), which is what E25 saw.
- **Caveats:** one station on the island's east tip; JJA is the south-west monsoon there; the question's 6–7 °C range was not checked before recording predictions.

## E28 — The Maldives' cold nights            (2026-12-07)
- **Question:** E24 found ERA5 ~1 °C too cold all night at VRMM (Malé). Is that ERA5's air over the Maldives sea, or the airport (runway, reclaimed land, the city next door)? Test: Gan (VRMG, ~550 km south, data from 2019) and Hanimaadhoo (VRMH, from 2024).
- **Predictions (recorded before the result):** maintainer: Gan shows **the same ~1 °C cold night**, so it's ERA5's sea air. Claude: same, low confidence.
- **Method:** `phase1/experiment_maldives_night.py`. Same pairing and QC as E24. Gan's June–August record before 2024 is almost empty in IEM (0–4 observations per summer, despite the station listing from 2019), so Gan and Hanimaadhoo use JJA 2024–2025 only, compared with VRMM over the same years. VRMM night bias by year 2016–2025. ERA5 sea surface temperature and total precipitation at each cell (same ARCO store); nights split by ERA5's own rain at the cell (dry < 0.1 mm, wet > 1 mm). Night = 21:00–05:00 local, midday = 11:00–14:00.
- **Result (JJA 2024–2025, °C, bias = ERA5 − thermometer):** night bias VRMM −0.90, **Gan +0.30**, Hanimaadhoo −0.71; midday −3.19, −2.57, −2.55; raw RMSE 2.21, 1.86, 1.79. VRMM's night bias is steady over 2016–2025 (−0.80 to −1.24, trend +0.26 °C/decade, i.e. shrinking slightly). Night means vs ERA5 SST: the thermometer is **below** the sea at all three (VRMM −0.56, Hanimaadhoo −0.63, Gan −2.31); ERA5's 2 m air is 1.35–2.0 below its own SST everywhere. Nights on which ERA5 rains have a colder bias at all three stations (dry → wet: VRMM −0.64 → −1.26; Gan +0.86 → −0.32; Hanimaadhoo −0.15 → −0.95); on wet nights ERA5 cools ~1.1–1.5 °C, the thermometer ~0.3–0.5.
- **Verdict:** maintainer's "Gan shows the same cold night" **wrong**, and Claude's "same" **wrong** too: Gan's nights are slightly warm-biased. It isn't only the airport, either: Hanimaadhoo, a small island with no city, has ~75% of VRMM's cold night, the bias is stable over a decade, and VRMM's night air is cooler than the sea (no site warm effect). Best reading: the cold night is mostly on ERA5's side, at the central and northern atolls, and deepens when ERA5 rains (ERA5's air cools more in its own rain than the real air does). Gan, at 0.7° S, doesn't share it; there the thermometer itself is cooler relative to the sea, and the data can't tell whether that is Gan's real climate, its siting, or ERA5's sea there being too warm. VRMM's extra ~0.2 °C over Hanimaadhoo could be a site effect, but is within the noise.
- **Reproduce:** pull inputs (see the script's docstring), then `.venv/bin/python -m phase1.experiment_maldives_night`
- **Caveats:** two summers at Gan and Hanimaadhoo; one station per atoll; whole-degree METAR; "wet" is ERA5's rain, not observed rain; JJA only; ERA5's SST is a foundation temperature with no daily cycle, and Gan's 30.0 °C SST is unchecked against an independent product. The claim that ERA5's 1.4–2.0 °C air–sea gap is too large for a tropical ocean is general knowledge, not checked against a source.

## E29 — The 50%-land line over 10 summers (Dhahran, Kuwait, Doha, Dubai)            (2026-12-08)
- **Question:** E26's 3-summer screen found two exceptions to the land/water rule near ECMWF's 50% threshold: Kuwait (OKKK, 0.524, treated as land, yet −4.6 °C in the afternoon) and Dubai (OMDB, 0.420, treated as water, yet no afternoon cool bias). With JJA 2016–2025, do they stay exceptions (pointing to the 0.25° mask misdescribing what the model ran), or fall in line (3-summer noise)? Dhahran (0.4998) and Doha (0.570) are the rule-following references.
- **Predictions (recorded before the result):** maintainer: **both stay exceptions**. Claude: both stay exceptions.
- **Method:** `phase1/experiment_threshold_10y.py` (reuses E26's loader and QC). ERA5 for Kuwait and Dubai 2016–2022 pulled through the CDS time-series route (DECISIONS 2026-12-08); other years from earlier caches. Afternoon bias per year; each station's own hour-of-day correction, leave-one-year-out.
- **Result (JJA 2016–2025, °C):**

  | Station | ERA5 land | Model sees | Raw RMSE | Afternoon bias (range over 10 years) | Night bias | Real / ERA5 day–night range | Own correction RMSE |
  |---|---|---|---|---|---|---|---|
  | OEDR Dhahran | 0.4998 | water | 3.33 | −5.0 (−4.4 to −6.1) | +1.1 | 12.4 / 5.8 | 1.33 |
  | OKKK Kuwait | 0.524 | land | 3.51 | −4.6 (−4.4 to −4.9) | −0.9 | 13.3 / 8.6 | 1.65 |
  | OTHH Doha | 0.570 | land | 1.70 | +0.7 (+0.3 to +1.1) | −1.0 | 7.0 / 8.9 | 1.36 |
  | OMDB Dubai | 0.420 | water | 2.07 | −1.3 (−1.1 to −1.6) | −2.0 | 7.4 / 7.6 | 1.26 |

- **Verdict:** both predictions **right**: the two exceptions hold in every one of 10 summers, so they are not noise. Kuwait behaves like a water cell (cool afternoons, ERA5's day–night range 5 °C short of reality) though its 0.25° land share is 0.524; Dubai behaves like a land cell (ERA5's day–night range matches reality; a flat, all-day cool offset of ~1.3–2 °C, not an afternoon dip) though its share is 0.420. So near 0.5, the 0.25° mask doesn't reliably say how the model ran the cell. Most likely explanation (**inferred, not checked**): the 0.25° mask is interpolated from ERA5's native ~31 km grid, where the 0.5 threshold is applied, and the native point nearest each station falls on the other side of the line. The land/water rule from E26 stands for cells clearly on one side. BOWG's hour-of-day correction works at all four (1.26–1.65 °C).
- **Reproduce:** pull inputs (see the script's docstring), then `.venv/bin/python -m phase1.experiment_threshold_10y`
- **Caveats:** one station per city; the native-grid explanation needs ERA5's land-sea mask on its native reduced Gaussian grid, which hasn't been read yet. Dubai's all-day offset may also include siting (a large, built-up airport).

## Planned (not yet run)

**E10b — Additional Bahraini METAR stations.** Question: does Iowa Mesonet carry more
than OBBI (e.g. Sakhir / other airfields)? Cheap query; each adds a free hourly anchor.

**E11 — Open satellite thermal over Bahrain.** Question: does open
EO thermal data resolve the island as distinct land, and how does satellite *skin*
temp relate to OBBI *air* temp? Approach (**decided route: Microsoft Planetary
Computer** — open STAC, no account, via `pystac-client` + `odc-stac`/`rioxarray`):
pull clear-sky Land Surface Temperature over Bahrain (start with Landsat ~100 m
and/or MODIS ~1 km), (1) confirm the island appears distinctly vs the 25 km smear,
(2) co-locate LST against OBBI air temp to characterize the skin↔air relationship
and its scatter. Caveats baked in (S30): skin ≠ air temp, clear-sky only, overpass
snapshots, resolution-vs-revisit tradeoff. Bahrain NSSA sovereign-satellite data +
licensing investigated separately. Dependency `pystac-client`+`odc-stac` pending a
decision. Prerequisite for E12.

**E12 — Three-way fusion (the cell, for real).** Question: can ERA5 (time) +
stations (true air temp) + satellite (spatial pattern) be fused into an
uncertainty-quantified estimate across the ungauged island? Approach: combine the
three, validate with leave-one-station-out + temporal holdout (no leakage). This is
the research core — see [BOWG-Vision](BOWG-Vision.md). Likely needs `sklearn` (decision pending).
