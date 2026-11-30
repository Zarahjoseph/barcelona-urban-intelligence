# Data

`barcelona_urban.db` already contains all three layers (bronze, silver, gold). You only need the raw files below if you want to rebuild the database from scratch with notebooks 01–03.

Download the 2025 files from Open Data BCN and put them in this folder, keeping these names:

| Dataset | File / folder name | Source |
|---|---|---|
| IRIS citizen complaints 2025 | `2025_IRIS_Peticions_Ciutadanes_OpenData.csv` | [IRIS](https://opendata-ajuntament.barcelona.cat/data/ca/dataset/iris) |
| Traffic accidents by cause 2025 | `2025_accidents_causa_conductor_gu_bcn.csv` | [Accidents](https://opendata-ajuntament.barcelona.cat/data/en/dataset/accidents_causa_conductor_gu_bcn) |
| Air quality, monthly detail 2025 | folder `Airquality_2025/` (one CSV per month) | [Air quality detail](https://opendata-ajuntament.barcelona.cat/data/en/dataset/qualitat-aire-detall-bcn) |
| Air quality stations | `2025_qualitat_aire_estacions.csv` | [Stations](https://opendata-ajuntament.barcelona.cat/data/en/dataset/qualitat-aire-estacions-bcn) |
| EV charging points, 4 quarters 2025 | folder `Charginglocations/` (one JSON per quarter) | [EV charging points](https://opendata-ajuntament.barcelona.cat/data/en/dataset/informacio-punts-recarrega-electric) |
| Vehicle motorization index 2025 | `2025_Parc_vehicles_index_motoritzacio.csv` | [Vehicles](https://opendata-ajuntament.barcelona.cat/data/en/dataset/est_vehicles_index_motor) |

The district boundary polygons are downloaded automatically in `02_silver` from [Districtes i barris](https://opendata-ajuntament.barcelona.cat/data/es/dataset/20170706-districtes-barris).
