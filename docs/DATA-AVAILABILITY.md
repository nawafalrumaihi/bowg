# Data availability for Bahrain

What open data BOWG can use for Bahrain today, what is missing, and how to help.

## Station observations

Bahrain International Airport (OBBI) is the only open, usable hourly weather station for Bahrain. Its observations are made by Bahrain's Meteorological Directorate and archived openly worldwide (BOWG reads them through the Iowa Environmental Mesonet).

NOAA's Integrated Surface Database (ISD; Smith et al., 2011) lists six other Bahrain stations, but holds almost no data for them (checked 2026-12-05):

| ISD id | Station | Location | Observations archived |
|---|---|---|---|
| 411560 | Ras al-Bar | southern tip | 8 (2008–2010) |
| 411540 | Jabal ad-Dukhan | centre, highest point | 8 (2010–2011) |
| 411550 | F1 circuit, Sakhir | interior | 1 (2005) |
| 411510 | Jarim | north, offshore | 1 (2006) |
| 411520 | Hawar Island | south-east | 1 (2014) |
| 404270 / 411500 | Bahrain Intl (OBBI) | Muharraq | hourly, 1944–present |

The Iowa Environmental Mesonet lists only OBBI for Bahrain, and aggregators such as Meteostat repackage the same archives. So BOWG can calibrate and validate only at the airport. Testing the correction in Bahrain's interior needs more ground truth.

## Satellite data

Open thermal satellite data (Landsat ~100 m, ECOSTRESS ~70 m, Sentinel-3 / MODIS / VIIRS ~1 km) resolves Bahrain as distinct land. It measures surface (skin) temperature rather than air temperature 2 m above ground, sees only clear skies, and samples a few times a day at most, so it complements station data rather than replacing it. Using it is planned (E11 in [EXPERIMENTS.md](EXPERIMENTS.md)).

## How to help

If you hold, or know of, weather station data for Bahrain that can be shared openly (even a few summers from one site), BOWG would welcome a collaboration: the data would be credited in full, in [`CREDITS.md`](../CREDITS.md) and wherever results based on it appear. Open an issue on GitHub or email hello@bowg.dev.
