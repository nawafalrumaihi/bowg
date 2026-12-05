# Related work

Papers and datasets that bear on BOWG, with what each found and how it relates. A reading list first; a source for citations second.

**Status key:**
- **Read (full)**: full text summarized for this list.
- **Abstract only**: full text was paywalled; treat the summary as provisional.
- **Not yet read**: found in a search, worth reading.

Summaries marked *AI-read* were produced by an AI reading agent on 2026-12-05. Check them against the paper before citing.

---

## Coarse grids and coastal heat

### Carniel, Wille, Brunner, Francis & Fischer (2026). *Coarse climate model grids underestimate coastal humid-heat extremes.* Science Advances 12(44), eael4020.
<https://www.science.org/doi/10.1126/sciadv.ael4020>. Open copy: Europe PMC, PMC13721960.
**Status:** read (full), *AI-read*.

- **What:** km-scale models (ICON, IFS-FESOM, ~9 km) vs ERA5 vs 85 Arabian Peninsula stations, 1990–2019, using extreme **wet-bulb** temperature (TW99).
- **Found:** ERA5 underestimates extreme humid heat by ~1–3 °C, and by more than 4 °C locally on the eastern and southern Persian Gulf coasts. Averaging a 13 km field up to coarser grids lowers coastal extremes by 2–4 °C, up to 8 °C locally.
- **Mechanism:** coarse grids, station-vs-cell elevation, coastal exposure, moist onshore flow and sea breezes off shallow warm seas.
- **Relation to BOWG:** independent support for BOWG's diagnosis that coarse cells blend coast with sea and erase coastal extremes. Wet-bulb, not dry-bulb; no correction offered. A key reference if BOWG adds a heat-stress index.

## Station-based correction of ERA5

### Rasmussen (2026). *Multivariate bias correction of ERA5 using in-situ observations for planning and engineering.* Environmental Research: Climate 5, 025026. Dataset: SCOPE-ERA5 v2.0, Zenodo, doi:10.5281/zenodo.19865854.
<https://iopscience.iop.org/article/10.1088/2752-5295/ae63ee/pdf> · <https://zenodo.org/records/19865854>
**Status:** read (full paper; dataset landing page only), *AI-read*.

- **What:** ERA5 (via ARCO) corrected at ~15,700 stations worldwide with multivariate quantile mapping (MBCn), **daily** values, 1979–2025.
- **Found:** ERA5 underestimates the daily temperature range by about 1.08 K on average, most at **coastal** stations. Errors in hot and cold extremes exceed ±4 K at many coastal stations.
- **Relation to BOWG:** the closest prior art. Same core observation (ERA5 squashes the coastal daily cycle), but daily rather than hourly, global rather than Bahrain-specific, access-restricted, and licensed non-commercial (CC BY-NC). Whether it includes OBBI is **unconfirmed**. A possible benchmark for daily highs and lows if access is granted.

## Reanalysis validation over the Arabian Peninsula

### Ullah, Alabduoli, Ullah, Al-Ghamdi, Alhebsi, Almazroui, Assiri, Azeem, Abuelgasim & Hagan (2024). *Comparison of 2-m surface temperature data between reanalysis and observations over the Arabian Peninsula.* Atmospheric Research 311, 107725.
<https://doi.org/10.1016/j.atmosres.2024.107725>
**Status:** abstract only (paywalled), *AI-read*.

- **What:** ERA5, ERA5-Land and MERRA-2 vs stations, 1990–2022, including extreme-temperature indices.
- **Found (abstract):** reanalyses miss hot and cold days; agreement is weakest in summer; biases are **negative inland, positive along coasts**; ERA5-Land does best on extremes.
- **Relation to BOWG:** the "warm at the coast" result appears to contradict BOWG at Bahrain but matches BOWG's Doha finding (E14, E17). Coastal error seems to depend on the site. **Worth reading in full**, especially for station-level results.

## Regional high-resolution reanalysis (KAUST)

### Arabian Peninsula Reanalysis (APR): Hoteit group, KAUST
**Status:** papers not read in full (paywalls); details from metadata, abstracts and one open paper, *AI-read*.

- **What:** WRF regional reanalysis at **5 km**, with 3DVAR data assimilation every 6 hours and **hourly** output, 1980–2019 (later extended). Domain 23–81°E, 6°S–36°N, which includes Bahrain. At 5 km, Bahrain would get several land-dominated cells, which ERA5's 0.25° grid lacks.
- **Key papers:**
  - Dasari, Viswanadhapalli, Langodan, Abualnaja, Desamsetti, Vankayalapati, Luong & Hoteit (2022). *High-resolution climate characteristics of the Arabian Gulf based on a validated regional reanalysis.* Meteorological Applications 29(5), e2102. Open access, CC BY-NC-ND 4.0. <https://doi.org/10.1002/met.2102> (open mirror: <https://websevak.ncmrwf.gov.in/publications/2022/13-2022.pdf>). Reportedly finds ~3 °C summer minimum-temperature errors over Kuwait and Doha (unconfirmed).
  - Gandham, Dasari, …, Hoteit (2026). Scientific Reports. Describes the APR configuration; validates 100 m wind. <https://www.nature.com/articles/s41598-026-44961-z>
  - Hoteit et al. (2025). Earth's Future 13, e2025EF006296. The Saudi Climate Change Center (KAUST and Saudi Arabia's National Center for Meteorology), which plans a public data portal for high-resolution downscaled climate data. <https://doi.org/10.1029/2025EF006296>
- **Data access:** not openly downloadable as of 2026-12-05. Papers state "available from the corresponding author upon reasonable request".
- **Relation to BOWG:** the natural higher-resolution comparison for the OBBI correction: does a 5 km reanalysis already fix the marine air-mass problem (E18)? Any data received under restricted terms must stay out of this public repo.

## Not yet read

- **Surface heat fluxes over the northern Arabian Gulf and the northern Red Sea: ERA5 and MERRA-2** (Atmosphere, 2019). Evaluates ERA5's energy budget over the Gulf; summer errors mainly in latent heat and wind. Relevant to E18, which found ERA5's latent heat dominates OBBI's box. <https://doi.org/10.3390/atmos10090504>
- **Dasari et al. (2022). High-resolution climate characteristics of the Arabian Gulf based on a validated regional reanalysis.** Meteorological Applications. A finer-grid regional reanalysis; reports ~3 °C night-time errors over Kuwait and Doha in summer. <https://rmets.onlinelibrary.wiley.com/doi/10.1002/met.2102>
- **Error in ERA5 2m temperature identified using GraphCast** (2026, arXiv). A recurring ERA5 error caused by assimilating station reports whose times don't line up with the model. E18 found BOWG's stations all report on the hour, so this mechanism doesn't affect our pairing; it could still affect ERA5 itself. <https://arxiv.org/abs/2601.04701>
- **WeatherReal: a benchmark based on in-situ observations for evaluating weather models** (arXiv). Finds ERA5 under-represents daily temperature variability. <https://arxiv.org/pdf/2409.09371>
