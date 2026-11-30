# Barcelona Urban Intelligence

**Say you want to buy an electric car in Barcelona. Are there enough public chargers in your district?**

Barcelona publishes a lot of open data: citizen complaints, road accidents, air quality, EV charging points and car ownership. But every dataset lives on its own portal, in its own format and language, so a question like this has no quick answer.

This project combines five of those datasets into one database with **one row per district**, and checks each district against the city's own [Urban Mobility Plan 2024–2030 (PMU)](https://www.barcelona.cat/mobilitat/ca/news-and-documents/news/the-new-pmu-2) and the EU ban on new petrol and diesel cars from 2035.

Final project for *Advanced Data Processing and Analysis*, Bachelor in Business Intelligence & Data Analytics, La Salle – Universitat Ramon Llull (2026). Grade: 9.6/10.

![Pipeline](images/pipeline.png)

## Research questions

1. Which districts face the biggest risk from the 2035 ban on new petrol and diesel cars?
2. Do the most polluted districts also have the worst EV charging infrastructure?
3. What do citizen complaints tell us about which districts get the slowest city services?

## Key findings

| | |
|---|---|
| ![EV pressure](images/ev_pressure.png) | ![NO2](images/no2.png) |

- **Nou Barris** has only 6 public charging points and the highest EV charging pressure of all districts, about 3.6× Eixample.
- All 8 districts with an air quality station stay **below the EU limit for NO₂** (40 µg/m³), but only Sarrià-Sant Gervasi meets the stricter **WHO guideline** (10 µg/m³).
- A citizen complaint takes **11.2 days** to resolve in Sants-Montjuïc on average, against **6.8 days** in Sant Martí. How a complaint is filed (channel and type) explains more of the difference than the district itself.

![Resolution time](images/resolution_days.png)

## How it works

The data goes through three layers (a *medallion architecture*) inside one DuckDB file:

| Layer | What happens | Notebook |
|---|---|---|
| **Bronze** | Raw data stored exactly as published, so every number can be traced back to its source: 287,304 complaints, 8,072 accidents, 22,960 air quality readings, 544 charger records, 6,398 vehicle records | `01_bronze` |
| **Silver** | District names matched across datasets, one date format, Catalan labels translated, chargers assigned to districts using the official boundary polygons (point-in-polygon), personal data in complaint texts masked as `[NAME]`, `[PHONE]`, `[EMAIL]`, seven data quality checks | `02_silver` |
| **Gold** | One row per district with all metrics, plus fact and dimension tables for the analysis: Vision Zero road-risk score, NO₂ compliance (EU and WHO), EV transition gap score, resolution times | `03_gold` |

On top of the gold layer:

- **`04_rag_index`**: a search assistant over three policy documents (PMU 2024–2030, EU Smart and Sustainable Mobility Strategy, Barcelona Climate Plan). Multilingual embeddings (`intfloat/multilingual-e5-base`) in a FAISS index, re-ranked with a cross-encoder (`BAAI/bge-reranker-v2-m3`). Every answer cites the document and page.
- **`05_ml_analysis`**: linear regression on what drives complaint resolution time, K-Means clustering of the 10 districts into 4 policy profiles, and multilingual sentiment analysis of complaint texts.
- **`06_visualisations`**: complaints over time, a resolution-time heatmap, and complaint volume vs. resolution speed.

## Known data gaps

We report these instead of hiding them:

- **31% of complaints** (89,892) have no district and are excluded from the district analysis.
- **Nou Barris and Sant Andreu** have no air quality station, so they have no NO₂ values. Three other districts have no PM10 sensor; their PM10 values are city-average estimates.
- **Car ownership** for Ciutat Vella, Gràcia, Les Corts and Sarrià-Sant Gervasi was missing on the portal and uses the city average.
- The **EV transition gap score** (car ownership index ÷ public charging points) is a relative score for comparing districts, not a literal number of cars per charger.

## Run it yourself

```bash
git clone https://github.com/Zarahjoseph/barcelona-urban-intelligence.git
cd barcelona-urban-intelligence
pip install -r requirements.txt
jupyter lab
```

- The finished database is included as `data/barcelona_urban.db`, so notebooks 04–06 run straight away. Open it read-only: `duckdb.connect("../data/barcelona_urban.db", read_only=True)`.
- To rebuild everything from scratch, download the raw files listed in [`data/README.md`](data/README.md) into `data/` and run notebooks 01 → 03 in order.

## Repository structure

```
barcelona-urban-intelligence/
├── README.md
├── requirements.txt
├── data/
│   ├── README.md              # where to download each raw dataset
│   └── barcelona_urban.db     # bronze, silver and gold layers (DuckDB)
├── images/                    # charts used in this README
└── notebooks/
    ├── 01_bronze.ipynb
    ├── 02_silver.ipynb
    ├── 03_gold.ipynb
    ├── 04_rag_index.ipynb
    ├── 05_ml_analysis.ipynb
    └── 06_visualisations.ipynb
```

## Team

| | |
|---|---|
| **Zarah Joseph** | Project idea and research questions; data pipeline (bronze, silver, gold) and database design |
| **Silvia Faro Veltens** | Machine learning and the RAG search assistant |
| **Mireia Corrons Alemany** | Visualisations |
| **Claudia Moliner Calvet** | Data governance and report |

## Data and licence

All data comes from [Open Data BCN](https://opendata-ajuntament.barcelona.cat/), Ajuntament de Barcelona, 2025 releases. Personal data in complaint texts was masked before any analysis.
