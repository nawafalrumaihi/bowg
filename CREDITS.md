# Credits

BOWG is built on other people's data, software and research. This file lists every source the project uses, with the attribution each one asks for. If you use BOWG's results, please cite these sources as well as BOWG itself (see [`CITATION.cff`](CITATION.cff)).

New sources are added here in the same pull request that first uses them (see [`CONTRIBUTING.md`](CONTRIBUTING.md)).

## Data served by the API

**ERA5 reanalysis** (2 m air temperature): produced by ECMWF for the Copernicus Climate Change Service (C3S).
- Required notice: *Contains modified Copernicus Climate Change Service information (2016–2026). Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.*
- Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as listed in the Copernicus Climate Data Store catalogue for ERA5 single levels.
- Cite: Hersbach, H., Bell, B., Berrisford, P., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146, 1999–2049. <https://doi.org/10.1002/qj.3803>
- Dataset: Copernicus Climate Change Service (2018). ERA5 hourly data on single levels from 1940 to present. <https://doi.org/10.24381/cds.adbb2d47>
- Point time series for experiments (`phase1/_pull_era5_timeseries.py`): Copernicus Climate Change Service (2025). ERA5 hourly time-series data on single levels from 1940 to present. ECMWF. <https://doi.org/10.24381/1cf1ad76>

**ARCO-ERA5** (the cloud copy of ERA5 that BOWG reads): Google Research.
- Cite: Carver, R. W., and Merose, A. (2023). ARCO-ERA5: An Analysis-Ready Cloud-Optimized Reanalysis Dataset. 22nd Conference on AI for Environmental Science, American Meteorological Society, 4A.1. <https://ams.confex.com/ams/103ANNUAL/meetingapp.cgi/Paper/415842>
- Repository: <https://github.com/google-research/arco-era5>

## Ground truth

**Bahrain International Airport (OBBI) observations** (METAR): observations made by **Bahrain's Meteorological Directorate**. BOWG's correction is calibrated on them; without this station the project would not exist.
- Accessed through the **Iowa Environmental Mesonet** (IEM) ASOS/METAR archive, Iowa State University: <https://mesonet.agron.iastate.edu/>

## Data used in experiments only

**Other airport observations** (METAR, accessed through the Iowa Environmental Mesonet as above), each made by the national weather service that runs the station:
- Saudi Arabia: Dhahran (OEDR, E14, E17, E18, E26), Dammam King Fahd International (OEDF), Al-Ahsa (OEAH), Riyadh King Khalid International (OERK), Qassim (OEGS), Jeddah (OEJN) (E26): **National Center for Meteorology**, Saudi Arabia.
- Kuwait International Airport (OKKK, E26): **Meteorological Department**, Directorate General of Civil Aviation, Kuwait.
- United Arab Emirates: Abu Dhabi (OMAA), Dubai (OMDB), Al Ain (OMAL) (E26): **National Center of Meteorology**, UAE.
- Muscat, Oman (OOMS, E26): **Oman Meteorology**, Civil Aviation Authority.
- Singapore Changi (WSSS, E27): **Meteorological Service Singapore**.
- Doha Hamad, Qatar (OTHH, E14, E17, E18, E26): **Qatar Meteorology Department**, Civil Aviation Authority.
- Maldives: Velana (VRMM, E24, E28), Gan (VRMG) and Hanimaadhoo (VRMH) (E28): **Maldives Meteorological Service**.
- Luqa, Malta (LMML, E25): **Malta Meteorological Office**, Malta International Airport.

**Open-Meteo** historical weather API (E01, E19–E21): Zippenfenig, P. (2024). Open-Meteo.com Weather API. Zenodo. <https://doi.org/10.5281/zenodo.7970649>. Data licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); weather data by [Open-Meteo.com](https://open-meteo.com/). The models compared through it:
- **ECMWF IFS** analysis (~9 km): ECMWF open data, CC BY 4.0.
- **ERA5-Land**: Muñoz-Sabater, J., et al. (2021). ERA5-Land: a state-of-the-art global reanalysis dataset for land applications. *Earth System Science Data*, 13, 4349–4383. <https://doi.org/10.5194/essd-13-4349-2021>. Dataset: <https://doi.org/10.24381/cds.e2161bac>. Contains modified Copernicus Climate Change Service information.

**MUR sea-surface temperature** (E22): JPL MUR MEaSUREs Project (2015). GHRSST Level 4 MUR Global Foundation Sea Surface Temperature Analysis, version 4.1. PO.DAAC, CA, USA. <https://doi.org/10.5067/GHGMR-4FJ04>
- Method: Chin, T. M., Vazquez-Cuervo, J., and Armstrong, E. M. (2017). A multi-scale high-resolution analysis of global sea surface temperature. *Remote Sensing of Environment*, 200, 154–169. <https://doi.org/10.1016/j.rse.2017.07.029>
- Accessed through **NOAA CoastWatch ERDDAP** (West Coast Node, dataset `jplMURSST41`): <https://coastwatch.pfeg.noaa.gov/erddap/>

**Bahrain coastline** (E23 and the landing-page map): geoBoundaries ADM0 for Bahrain, derived from OpenStreetMap.
- © OpenStreetMap contributors. Data licensed under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/): <https://www.openstreetmap.org/copyright>
- Cite: Runfola, D., et al. (2020). geoBoundaries: A global database of political administrative boundaries. *PLOS ONE*, 15(4), e0231866. <https://doi.org/10.1371/journal.pone.0231866>
- Downloaded from <https://www.geoboundaries.org/> (gbOpen, BHR ADM0).

**Natural Earth** land polygons, 1:10m (E22, E26): public domain. Made with Natural Earth: <https://www.naturalearthdata.com/>

**NOAA Integrated Surface Database** (searched for other Bahrain stations): Smith, A., Lott, N., and Vose, R. (2011). The Integrated Surface Database: Recent Developments and Partnerships. *Bulletin of the American Meteorological Society*, 92, 704–708. <https://doi.org/10.1175/2011BAMS3015.1>

## Software

BOWG depends on open-source software, including:
- **xarray**: Hoyer, S., and Hamman, J. (2017). xarray: N-D labeled Arrays and Datasets in Python. *Journal of Open Research Software*, 5(1). <https://doi.org/10.5334/jors.148>
- **NumPy**: Harris, C. R., et al. (2020). Array programming with NumPy. *Nature*, 585, 357–362. <https://doi.org/10.1038/s41586-020-2649-2>
- **pandas**: McKinney, W. (2010). Data Structures for Statistical Computing in Python. *Proceedings of the 9th Python in Science Conference*, 56–61. <https://doi.org/10.25080/Majora-92bf1922-00a>
- **Zarr**, **gcsfs**, **netCDF4**, **FastAPI**, **Uvicorn**, **HTTPX**, **Requests**, and **cdsapi**: see [`requirements.txt`](requirements.txt) for versions.

## Research that shaped the approach

Published work BOWG builds on or compares itself with is listed, with notes, in [`docs/RELATED-WORK.md`](docs/RELATED-WORK.md).

## Project documents

- Code of conduct adapted from the [Contributor Covenant](https://www.contributor-covenant.org), version 2.1.
- Changelog format from [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## People and tools

- **Maintainer:** Nawaf Alrumaihi ([@nawafalrumaihi](https://github.com/nawafalrumaihi)): direction, hypotheses, predictions and review of every result.
- **AI assistance:** much of the code and documentation was written with [Claude Code](https://claude.com/claude-code) (Anthropic), under the maintainer's direction. Commits it co-authored are marked as such.
- **Contributors:** anyone whose contribution is merged is credited in the pull request and, for substantial work, here.
