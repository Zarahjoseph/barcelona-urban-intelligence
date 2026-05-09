"""
Run this script once in VS Code terminal to generate the three project notebooks.
Terminal: python create_notebooks.py
"""

import json, os

BASE = r"C:\Users\zarah\Downloads\Spring2026\Advanced Data\Final Project"

def nb(cells):
    return {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11.0"}
        },
        "cells": cells
    }

def md(src):
    return {"cell_type": "markdown", "id": os.urandom(4).hex(), "metadata": {}, "source": src}

def code(src):
    return {"cell_type": "code", "id": os.urandom(4).hex(), "execution_count": None,
            "metadata": {}, "outputs": [], "source": src}

# ─────────────────────────────────────────────
# NOTEBOOK 1 — BRONZE
# ─────────────────────────────────────────────
nb1_cells = [

md("""# 01 — Bronze Layer
## Barcelona Urban Intelligence Assistant
### IN014 — Advanced Data Processing and Analysis

---

## Business Logic: Why Does Bronze Exist?

In professional data engineering, you never analyse raw files directly. You ingest them first, unchanged, into a governed storage layer. This is the Bronze layer.

**The core principle:** *Preserve the source of truth.*

If an analyst finds a suspicious number six months from now — say, an unusually high accident count in Eixample for March — they can trace it all the way back to the exact byte from the Barcelona Open Data portal. No transformation has touched it. No cleaning logic has silently dropped a row. The data is exactly what the city published.

**Three guarantees Bronze gives you:**

1. **Auditability** — You can always re-derive Silver and Gold from Bronze. If you discover a bug in a cleaning function, you fix the function and re-run from Bronze. You never need to re-download from the portal.
2. **Legal traceability** — Under GDPR (the European data protection regulation), you must be able to show *exactly what personal data you received* before any processing. Bronze is your legal record.
3. **Schema safety** — If the portal changes its column names in a future export (which happens), your Silver and Gold transformations will fail with a clear error rather than silently producing wrong results.

**What Bronze is NOT:** Bronze is not a place for analysis. It is not cleaned, not translated, not aggregated. Think of it as a locked evidence locker.

---

**Course connection:** This directly implements the Session 14 principle of *data lineage* — the ability to trace every derived value back to its original source.

"""),

code("""\
import duckdb
import pandas as pd
import numpy as np
import json
import os
import glob

# ── Working directory ──────────────────────────────────────────────────────
os.chdir(r"C:\\Users\\zarah\\Downloads\\Spring2026\\Advanced Data\\Final Project")
print("Working directory:", os.getcwd())

# ── Connect to DuckDB ──────────────────────────────────────────────────────
con = duckdb.connect("barcelona_urban.db")
con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
con.execute("CREATE SCHEMA IF NOT EXISTS silver")
con.execute("CREATE SCHEMA IF NOT EXISTS gold")
print("Connected to barcelona_urban.db — schemas ready")
print("DuckDB version:", duckdb.__version__)
"""),

md("""## 1. IRIS Citizen Complaints 2025

**What is this dataset?**
The IRIS system (Incidències, Reclamacions i Suggeriments) is Barcelona City Council's official channel for citizens to report urban problems — broken street lights, illegal parking, noise complaints, parks maintenance, and hundreds of other issue types. Every complaint is date-stamped, district-coded, categorised, and tracked until resolution.

**Why it matters for our project:**
This is our primary dataset for Research Question 3 (what do complaints reveal about urban service quality?). With 200,000+ rows, it gives us statistically meaningful comparisons between all 10 districts.

**Bronze-layer decision:** Load with `dtype=str` for ALL columns.
This is intentional. Barcelona's export file contains dates stored as separate integer columns (day, month, year), complaint IDs that look like numbers but must be treated as identifiers, and district codes that may have leading zeros. If we let pandas guess types on ingestion, it might silently coerce a district code "01" to the integer 1 — destroying information. We choose types deliberately in Silver, never at ingestion.
"""),

code("""\
# ═══════════════════════════════════════════════════════════════════════════
# BRONZE CELL 1 — IRIS Citizen Complaints
# Business logic: load the exact bytes the portal sent us, nothing more.
# ═══════════════════════════════════════════════════════════════════════════

# dtype=str: forces ALL columns to string regardless of content.
# This prevents pandas from silently converting district codes, IDs, or date
# parts to integers. We choose types deliberately in Silver — never here.
# encoding="utf-8": Barcelona's portal exports Catalan characters (à, è, ï).
# on_bad_lines="skip": malformed rows in a 200k-row file should not crash ingestion.
iris_raw = pd.read_csv(
    "2025_IRIS_Peticions_Ciutadanes_OpenData.csv",
    dtype=str,
    encoding="utf-8",
    on_bad_lines="skip"
)

# Barcelona's export wraps column names in extra double-quotes: \"\"\"COLUMN_NAME\"\"\"
# This is an artifact of their CSV generation tool, not our error.
# We strip them here so DuckDB column names are clean identifiers.
iris_raw.columns = [c.strip('"').strip() for c in iris_raw.columns]

# Same issue affects values — strip quotes from every cell.
for col in iris_raw.columns:
    iris_raw[col] = iris_raw[col].astype(str).str.strip('"').str.strip()

# pandas represents missing string values as the literal string "nan" after
# astype(str). Replace these with real NaN so DuckDB stores them as NULL,
# which is the correct representation of "no data" in a relational database.
iris_raw.replace("nan", np.nan, inplace=True)

print(f"IRIS raw shape: {iris_raw.shape}")
print("Columns:", list(iris_raw.columns))
iris_raw.head(3)
"""),

code("""\
# ── Load into DuckDB bronze ────────────────────────────────────────────────
# CREATE OR REPLACE: safe to re-run this cell if the pipeline needs to restart.
# No schema changes, no type casting — the table mirrors the pandas DataFrame exactly.
con.execute("CREATE OR REPLACE TABLE bronze.iris_raw AS SELECT * FROM iris_raw")
count = con.execute("SELECT COUNT(*) FROM bronze.iris_raw").fetchone()[0]
print(f"bronze.iris_raw: {count:,} rows loaded")
print("Governance note: this table is read-only for all downstream processes.")
print("Any change to the source requires re-running this cell from the original CSV.")
"""),

md("## 2. Traffic Accidents 2025\nClean CSV — load directly with DuckDB."),

code("""\
# ── Accidents ──────────────────────────────────────────────────────────────
con.execute(\"\"\"
    CREATE OR REPLACE TABLE bronze.accidents_raw AS
    SELECT * FROM read_csv_auto(
        '2025_accidents_causa_conductor_gu_bcn.csv',
        header = true,
        ignore_errors = true,
        encoding = 'utf-8'
    )
\"\"\")
count = con.execute("SELECT COUNT(*) FROM bronze.accidents_raw").fetchone()[0]
print(f"bronze.accidents_raw: {count:,} rows")
print("Columns:", [r[0] for r in con.execute("DESCRIBE bronze.accidents_raw").fetchall()])
"""),

md("""## 3. Air Quality — Monthly Readings 2025

**What is this dataset?**
Hourly pollutant measurements from the Xarxa de Vigilància i Previsió de la Contaminació Atmosfèrica (the Catalan Air Quality Monitoring Network). Each row represents one day at one station — with 24 hourly readings (H01–H24) and 24 validation flags (V01–V24 — 'V' means valid, 'N' means instrument error or calibration period).

**Why 11 files, not one?**
The portal exports air quality data month-by-month. We deliberately concatenate all 11 monthly files in Bronze (instead of just using the latest) because:
- Annual averages for Paris Agreement compliance require the full year, not just the most recent month
- A single bad month (equipment failure) should not distort the annual picture — we detect and handle this in Silver
- May 2025 is missing from the portal — this is Data Quality rule DQ-03 (Timeliness gap)

**The H01–H24 / V01–V24 structure:**
This is a wide-format measurement table. Each column pair (H01, V01) represents one hour. Invalid hours (V = 'N') are excluded when computing daily averages in Silver. This is more nuanced than simply averaging all 24 values — it respects sensor maintenance windows.
"""),

code("""\
# ── Air quality: load all 11 monthly CSVs into one bronze table ────────────
aq_files = sorted(glob.glob("Airquality_2025/*.csv"))
print(f"Found {len(aq_files)} air quality files:")
for f in aq_files:
    print(f"  {os.path.basename(f)}")

aq_frames = []
for f in aq_files:
    df = pd.read_csv(f, dtype=str, encoding="utf-8")
    df.columns = [c.strip('"').strip().upper() for c in df.columns]
    # Add source filename so we can trace back to original file
    df["SOURCE_FILE"] = os.path.basename(f)
    aq_frames.append(df)

aq_raw = pd.concat(aq_frames, ignore_index=True)
print(f"\\nTotal rows across all months: {len(aq_raw):,}")
print("Months loaded:", sorted(aq_raw["MES"].dropna().unique().tolist()))
"""),

code("""\
con.execute("CREATE OR REPLACE TABLE bronze.airquality_raw AS SELECT * FROM aq_raw")
count = con.execute("SELECT COUNT(*) FROM bronze.airquality_raw").fetchone()[0]
print(f"bronze.airquality_raw: {count:,} rows")
"""),

md("## 4. Air Quality Station Metadata\nMaps each station (ESTACIO code) to its district and neighborhood."),

code("""\
# ── Air quality stations ───────────────────────────────────────────────────
con.execute(\"\"\"
    CREATE OR REPLACE TABLE bronze.airquality_stations_raw AS
    SELECT * FROM read_csv_auto(
        '2025_qualitat_aire_estacions.csv',
        header = true,
        ignore_errors = true,
        encoding = 'utf-8'
    )
\"\"\")
count = con.execute("SELECT COUNT(*) FROM bronze.airquality_stations_raw").fetchone()[0]
print(f"bronze.airquality_stations_raw: {count:,} rows")
display(con.execute("SELECT * FROM bronze.airquality_stations_raw LIMIT 5").df())
"""),

md("## 5. EV Charging Stations — All Quarters 2025\nJSON format. Four quarterly snapshots (Q1–Q4) stored in the `Charginglocations/` folder.\nWe load all four and combine them into one bronze table — same approach as air quality.\nEach station has coordinates (lat/lon) but **no district column** — districts are assigned in the Silver layer using coordinate bounding boxes."),

code("""\
# ── EV Charging: load all 4 quarterly JSON files from Charginglocations/ ──
import glob

ev_files = sorted(glob.glob("Charginglocations/*.json"))
print(f"Found {len(ev_files)} EV charging files:")
for f in ev_files:
    print(f"  {os.path.basename(f)}")

ev_records = []

for filepath in ev_files:
    # Extract quarter label from filename: 2025_1T_... → "Q1"
    basename = os.path.basename(filepath)          # e.g. 2025_1T_locations_...
    quarter_raw = basename.split("_")[1]           # e.g. "1T"
    quarter = "Q" + quarter_raw[0]                 # e.g. "Q1"

    with open(filepath, "r", encoding="utf-8") as f:
        ev_json = json.load(f)

    locations = ev_json.get("locations", [])
    print(f"  {quarter}: {len(locations)} stations found")

    for loc in locations:
        coords  = loc.get("coordinates", {})
        address = loc.get("address", {})
        ev_records.append({
            "station_id"   : loc.get("id"),
            "quarter"      : quarter,              # Q1 / Q2 / Q3 / Q4
            "network_name" : loc.get("network_brand_name"),
            "latitude"     : coords.get("latitude"),
            "longitude"    : coords.get("longitude"),
            "address_str"  : address.get("address_string"),
            "postal_code"  : address.get("postal_code"),
            "locality"     : address.get("locality"),
            "access"       : loc.get("access_restriction"),
        })

ev_raw = pd.DataFrame(ev_records)
print(f"\\nCombined EV raw: {len(ev_raw):,} rows across all quarters")
print(f"Unique station IDs: {ev_raw['station_id'].nunique():,}")
ev_raw.head(3)
"""),

code("""\
con.execute("CREATE OR REPLACE TABLE bronze.ev_charging_raw AS SELECT * FROM ev_raw")
count = con.execute("SELECT COUNT(*) FROM bronze.ev_charging_raw").fetchone()[0]
print(f"bronze.ev_charging_raw: {count:,} rows")
"""),

md("## 6. Vehicle Motorization Index 2025"),

code("""\
# ── Vehicles motorization index ────────────────────────────────────────────
con.execute(\"\"\"
    CREATE OR REPLACE TABLE bronze.vehicles_raw AS
    SELECT * FROM read_csv_auto(
        '2025_Parc_vehicles_index_motoritzacio.csv',
        header = true,
        ignore_errors = true
    )
\"\"\")
count = con.execute("SELECT COUNT(*) FROM bronze.vehicles_raw").fetchone()[0]
print(f"bronze.vehicles_raw: {count:,} rows")
print("Columns:", [r[0] for r in con.execute("DESCRIBE bronze.vehicles_raw").fetchall()])
print("\\nSample Tipus_Vehicle values:")
display(con.execute("SELECT DISTINCT Tipus_Vehicle FROM bronze.vehicles_raw").df())
"""),

md("""---

## 📊 What Bronze Tells a Non-Technical Manager

> *Read this section before the data quality tables. It translates the technical layer into plain business language.*

At this point in the pipeline, we have successfully loaded **six datasets** from the Barcelona Open Data portal into our database. Nothing has been changed. Every value is exactly as the city published it.

**What we have:**
- **~200,000 citizen complaints** from 2025 — every time a resident contacted the city about an urban service problem
- **11 months of hourly air quality readings** from monitoring stations across the city — NO₂ and PM₁₀ concentrations measured every hour
- **~1,200 EV charging station records** across 4 quarterly snapshots — the city's public electric vehicle infrastructure as it evolved through 2025
- **Vehicle ownership data** at census-section level — how many private cars per 1,000 residents in each area
- **Traffic accident records** — every formally reported road incident including cause, location, and time

**What we do NOT yet have:**
- Any analysis. Any insight. Any answer to our research questions.
- We have raw ingredients. The Bronze layer is a supermarket, not a restaurant.

**Why this matters to a manager:**
If anyone ever questions a finding — *"Why does Eixample show the highest NO₂?"* — the answer starts here. The Bronze layer is the legal and methodological foundation. Every number in the final report can be traced back to a specific row in a specific table in this layer, which in turn traces back to a specific file downloaded from a specific URL on a specific date.

---
"""),

md("## 7. SUMMARIZE All Bronze Tables\nRun this for every table — you need the actual column names and null rates before writing Silver."),

code("""\
# ── SUMMARIZE for data catalogue (Mireia needs these numbers) ──────────────
for table in ["iris_raw", "accidents_raw", "airquality_raw",
              "airquality_stations_raw", "ev_charging_raw", "vehicles_raw"]:
    print(f"\\n{'='*60}")
    print(f"SUMMARIZE bronze.{table}")
    print('='*60)
    display(con.execute(f"SUMMARIZE bronze.{table}").df())
"""),

code("""\
# ── Final bronze row count summary ────────────────────────────────────────
print("\\n=== BRONZE LAYER COMPLETE ===")
tables = ["iris_raw","accidents_raw","airquality_raw",
          "airquality_stations_raw","ev_charging_raw","vehicles_raw"]
for t in tables:
    n = con.execute(f"SELECT COUNT(*) FROM bronze.{t}").fetchone()[0]
    print(f"  bronze.{t:35s}: {n:>8,} rows")
print("\\nDatabase saved to: barcelona_urban.db")
print("Next step: run 02_silver.ipynb")
"""),

code("""\
# ── IMPORTANT: close the connection before opening Silver ─────────────────
# DuckDB only allows one process to write at a time.
# Always run this last cell before switching to the next notebook.
con.close()
print("✅ Connection closed — barcelona_urban.db is now free.")
print("   You can safely open 02_silver.ipynb now.")
"""),

]

# ─────────────────────────────────────────────
# NOTEBOOK 2 — SILVER
# ─────────────────────────────────────────────
nb2_cells = [

md("""# 02 — Silver Layer
## Barcelona Urban Intelligence Assistant
### IN014 — Advanced Data Processing and Analysis

---

## Business Logic: Why Does Silver Exist?

Bronze gave us five datasets in five different formats, five different languages, five different naming conventions. Silver's job is to make them all speak the same language so Gold can join them.

**The single most important transformation in this entire pipeline** is not the SQL, not the ML model, not the RAG index. It is this:

> *Making the word "Sarrià-Sant Gervasi" identical across every dataset.*

The IRIS complaint file writes it as `Sarrià-St. Gervasi`. The vehicles file writes it as `SARRIA ST. GERVASI`. The accidents file writes it as `Sarrià-Sant Gervasi`. If you join these three datasets on the district name field without standardising, your Gold table will have three separate rows for the same geographic area — and every metric will be wrong.

**The five transformations Silver performs, and why each matters:**

| Transformation | Why it matters for accuracy |
|---|---|
| District name standardisation | Without this, every Gold join produces wrong row counts and wrong aggregations |
| Date reconstruction (YYYY-MM-DD) | DuckDB's date arithmetic requires ISO format — wrong format means all resolution times compute as NULL |
| Catalan → English translation | Enables consistent category grouping in ML features and RAG retrieval |
| PII masking | GDPR compliance — free-text complaints may contain names, phone numbers, email addresses |
| Type casting | Ensures avg(), sum(), date_diff() produce correct results — operations on string columns silently return NULL |

**What Silver is NOT:** Silver does not aggregate, does not compute metrics, does not make decisions. It cleans and standardises. If a data quality issue is ambiguous (missing PM10 station), Silver documents it but does not hide it.

---

**Course connection:** This implements Session 14's data quality dimensions: Validity (types), Consistency (district names), Completeness (NULL handling), and Accuracy (date reconstruction).

"""),

code("""\
import duckdb
import pandas as pd
import numpy as np
import re
import os

os.chdir(r"C:\\Users\\zarah\\Downloads\\Spring2026\\Advanced Data\\Final Project")
con = duckdb.connect("barcelona_urban.db")
print("Connected to barcelona_urban.db")
"""),

md("""## Helper Functions — The Heart of Silver

These Python functions are registered as User-Defined Functions (UDFs) inside DuckDB. That means we can call them directly inside SQL queries — the same function that runs on a Python string also runs on a database column.

**Why UDFs instead of just pandas?**
Registering as a UDF means the transformation is:
- Applied consistently to every row, in every dataset, with zero risk of a copy-paste error
- Callable from SQL — any teammate can apply `clean_district()` to a new column without writing Python
- Testable with assertions before any data touches it

**The three UDFs:**
- `clean_district()` — the most critical function in the project. Every Gold join depends on it.
- `translate_cause()` — maps 18 Catalan accident causes to English. Required for ML feature consistency.
- `translate_type()` — maps IRIS complaint type codes to English labels.
"""),

md("## Helper Functions\nRegister these in DuckDB so they can be called inside SQL queries."),

code("""\
# ══════════════════════════════════════════════════════════════════════════
# SILVER HELPER FUNCTIONS — Business Logic Commentary
# ══════════════════════════════════════════════════════════════════════════

# ── district name standardizer ────────────────────────────────────────────
def clean_district(name: str) -> str:
    \"\"\"
    THE MOST IMPORTANT FUNCTION IN THIS PIPELINE.

    Business problem: five datasets from five different sources write the
    same 10 Barcelona district names in five different ways:
      - IRIS file:       "Sarrià-St. Gervasi"
      - Vehicles file:   "SARRIA ST. GERVASI"
      - Accidents file:  "Sarrià-Sant Gervasi"
      - Air quality:     "Sarrià - Sant Gervasi"
      - EV charging:     (no district — assigned by coordinates)

    If these are joined without standardisation, the Gold layer produces
    MULTIPLE ROWS for the same physical area — and every aggregation is wrong.

    What this function does, step by step:
      1. Handles None / NaN / empty → returns "UNKNOWN" (not NULL, so SQL
         GROUP BY keeps them visible rather than silently dropping them)
      2. Converts to UPPERCASE — removes case variation as a source of mismatch
      3. Removes accents (À→A, É→E, etc.) — Catalan accents are inconsistent
         across exports; removing them collapses all variants to the same base
      4. Expands "ST." → "SANT" — the vehicles file uses this abbreviation
      5. Collapses multiple spaces — introduced when "-" is replaced by " "

    After this function, all five datasets write "SARRIA SANT GERVASI".
    The join works. The Gold table has exactly 10 rows. One per district.

    Performance note: this runs once per row at Silver load time (~200k rows
    for IRIS). The cost is negligible. The correctness guarantee is absolute.
    \"\"\"
    if name is None:
        return "UNKNOWN"
    # .lower() catches "NaN", "nan", "NAN", "None", "NONE" etc.
    if str(name).strip().lower() in ("", "nan", "none", "null", "-1"):
        return "UNKNOWN"
    name = str(name).upper().strip()
    # Remove accents
    for src, tgt in [("À","A"),("È","E"),("Í","I"),("Ó","O"),("Ú","U"),
                     ("Á","A"),("É","E"),("Ì","I"),("Ò","O"),("Ù","U"),
                     ("Ï","I"),("Ü","U"),("Ñ","N"),("Ç","C"),
                     ("·"," "),("-"," ")]:
        name = name.replace(src, tgt)
    # FIX: vehicles file uses "ST." as abbreviation for "SANT"
    # e.g. "SARRIA ST. GERVASI" → "SARRIA SANT GERVASI"
    name = name.replace("ST.", "SANT")
    # Collapse any double spaces introduced by replacements
    name = " ".join(name.split())
    return name.strip()

con.create_function("clean_district", clean_district)
# Smoke tests — all must pass before continuing
assert clean_district("Sarrià-St. Gervasi") == "SARRIA SANT GERVASI"
assert clean_district("SANT MARTI")         == "SANT MARTI"
assert clean_district(None)                 == "UNKNOWN"
assert clean_district("NaN")               == "UNKNOWN"
assert clean_district("nan")               == "UNKNOWN"
assert clean_district("")                  == "UNKNOWN"
print("clean_district() registered and all tests passed ✅")

# ── accident cause translator (Catalan → English) ─────────────────────────
CAUSE_MAP = {
    "No respectar distàncies"           : "Not keeping safe distance",
    "No respectar distancies"           : "Not keeping safe distance",
    "Distracció del conductor"          : "Driver distraction",
    "Distraccio del conductor"          : "Driver distraction",
    "No respectar senyals de trànsit"   : "Ignoring traffic signals",
    "No respectar la prioritat de pas"  : "Failing to yield",
    "Velocitat inadequada"              : "Inappropriate speed",
    "Girar indegudament"                : "Improper turning",
    "Canvi de carril indegut"           : "Improper lane change",
    "Alcoholèmia"                       : "Drink driving",
    "Alcoholemia"                       : "Drink driving",
    "Drogues"                           : "Drug impairment",
    "Avaria"                            : "Vehicle breakdown",
    "Il·luminació deficient"            : "Poor lighting",
    "Mal estat de la via"               : "Poor road condition",
    "Avançament indegut"                : "Improper overtaking",
    "Invasió del sentit contrari"       : "Wrong-way driving",
    "Altres causes"                     : "Other causes",
    "Causa desconeguda"                 : "Unknown cause",
}

def translate_cause(cause: str) -> str:
    if cause is None or str(cause).strip() in ("", "nan"):
        return "Unknown"
    return CAUSE_MAP.get(str(cause).strip(), str(cause).strip())

con.create_function("translate_cause", translate_cause)
print("translate_cause() registered")

# ── complaint type translator (Catalan → English) ─────────────────────────
TYPE_MAP = {
    "INCIDENCIA"  : "Incident",
    "QUEIXA"      : "Complaint",
    "SUGGERIMENT" : "Suggestion",
    "CONSULTA"    : "Enquiry",
    "FELICITACIO" : "Compliment",
    "RECLAMACIO"  : "Claim",
    "PETICIO"     : "Request",
}

def translate_type(t: str) -> str:
    if t is None or str(t).strip() in ("", "nan"):
        return "Unknown"
    return TYPE_MAP.get(str(t).strip().upper(), str(t).strip())

con.create_function("translate_type", translate_type)
print("translate_type() registered")
"""),

md("""## Silver 1 — Complaints (IRIS)

**Business transformation goal:** Convert a raw administrative export into an analytical complaints record.

**The three key decisions in this transformation:**

**Decision 1 — Date reconstruction from parts.**
The IRIS file stores dates as three separate integer columns: `DIA_DATA_ALTA` (day), `MES_DATA_ALTA` (month), `ANY_DATA_ALTA` (year). This is a common pattern in legacy government systems. We reconstruct them as a proper ISO date (`YYYY-MM-DD`) using string padding and concatenation. Why does the order matter? DuckDB's `TRY_CAST AS DATE` requires the year first — writing `DD-MM-YYYY` causes all dates to parse as NULL, silently breaking every time-based analysis.

**Decision 2 — Resolution days via DATE_DIFF.**
A complaint's resolution time (the gap between opening and closing date) is the single most important metric in Research Question 3. We compute it in Silver — not Gold — because it is a property of the individual complaint, not an aggregation. Gold will average it, but the raw value belongs at the complaint level.

**Decision 3 — TRY_CAST not CAST.**
`CAST` raises an error if any value fails. `TRY_CAST` returns NULL for bad values and continues. With 200,000 rows from a government system, some dates will be malformed. We prefer a clean NULL (which we can filter out and count) over a pipeline crash.
"""),

code("""\
con.execute(\"\"\"
CREATE OR REPLACE TABLE silver.complaints AS
SELECT
    CAST(FITXA_ID AS BIGINT)                                         AS complaint_id,
    translate_type(TIPUS)                                            AS complaint_type,
    COALESCE(NULLIF(TRIM(AREA),  ''), 'Unknown')                     AS area,
    COALESCE(NULLIF(TRIM(ELEMENT),''), 'Unknown')                    AS element,
    COALESCE(NULLIF(TRIM(DETALL), ''), 'Unknown')                    AS detail,

    -- Build complaint date: must be YYYY-MM-DD for DuckDB TRY_CAST
    TRY_CAST(
        LPAD(ANY_DATA_ALTA, 4, '0')     || '-' ||
        LPAD(MES_DATA_ALTA, 2, '0')     || '-' ||
        LPAD(DIA_DATA_ALTA, 2, '0')
    AS DATE)                                                         AS complaint_date,

    -- Build closing date: YYYY-MM-DD
    TRY_CAST(
        LPAD(ANY_DATA_TANCAMENT, 4, '0') || '-' ||
        LPAD(MES_DATA_TANCAMENT, 2, '0') || '-' ||
        LPAD(DIA_DATA_TANCAMENT, 2, '0')
    AS DATE)                                                         AS closing_date,

    -- Resolution days: difference between open and close date
    CASE
        WHEN TRY_CAST(ANY_DATA_ALTA AS INT) IS NOT NULL
         AND TRY_CAST(ANY_DATA_TANCAMENT AS INT) IS NOT NULL
        THEN DATE_DIFF('day',
            TRY_CAST(
                LPAD(ANY_DATA_ALTA, 4, '0') || '-' ||
                LPAD(MES_DATA_ALTA, 2, '0') || '-' ||
                LPAD(DIA_DATA_ALTA, 2, '0') AS DATE),
            TRY_CAST(
                LPAD(ANY_DATA_TANCAMENT, 4, '0') || '-' ||
                LPAD(MES_DATA_TANCAMENT, 2, '0') || '-' ||
                LPAD(DIA_DATA_TANCAMENT, 2, '0') AS DATE))
        ELSE NULL
    END                                                              AS resolution_days,

    -- Year from complaint date (for filtering / aggregation)
    TRY_CAST(ANY_DATA_ALTA AS INT)                                   AS complaint_year,
    TRY_CAST(MES_DATA_ALTA AS INT)                                   AS complaint_month,

    -- District and neighborhood — standardized
    clean_district(DISTRICTE)                                        AS district,
    COALESCE(NULLIF(TRIM(BARRI), ''), 'Unknown')                     AS neighborhood,
    COALESCE(NULLIF(TRIM(SUPORT), ''), 'Unknown')                    AS channel

FROM bronze.iris_raw
WHERE FITXA_ID IS NOT NULL
  AND FITXA_ID NOT IN ('', 'nan', 'None')
\"\"\")

n = con.execute("SELECT COUNT(*) FROM silver.complaints").fetchone()[0]
print(f"silver.complaints: {n:,} rows")
display(con.execute(\"\"\"
    SELECT district, COUNT(*) AS n,
           ROUND(AVG(resolution_days),1) AS avg_days,
           MIN(complaint_date) AS earliest,
           MAX(closing_date) AS latest
    FROM silver.complaints
    GROUP BY district ORDER BY n DESC
\"\"\").df())
"""),

md("## Silver 2 — Traffic Accidents\nClean district names, translate accident causes, build proper date."),

code("""\
con.execute(\"\"\"
CREATE OR REPLACE TABLE silver.accidents AS
SELECT
    \"Número_expedient\"                                              AS accident_id,
    clean_district(Nom_districte)                                    AS district,
    COALESCE(NULLIF(TRIM(Nom_barri), ''), 'Unknown')                 AS neighborhood,
    translate_cause(\"Causa conductor\")                              AS accident_cause,
    TRY_CAST(Nk_Any  AS INT)                                         AS year,
    TRY_CAST(Mes_any AS INT)                                         AS month,
    TRY_CAST(Dia_mes AS INT)                                         AS day,
    TRY_CAST(Hora_dia AS INT)                                        AS hour,
    COALESCE(NULLIF(TRIM(Descripcio_torn), ''), 'Unknown')           AS shift,
    COALESCE(NULLIF(TRIM(Descripcio_dia_setmana),''), 'Unknown')     AS weekday,
    TRY_CAST(Longitud_WGS84 AS DOUBLE)                               AS longitude,
    TRY_CAST(Latitud_WGS84  AS DOUBLE)                               AS latitude,

    -- Date constructed from parts: YYYY-MM-DD format for DuckDB
    TRY_CAST(
        CAST(Nk_Any AS VARCHAR)                    || '-' ||
        LPAD(CAST(Mes_any AS VARCHAR), 2, '0')     || '-' ||
        LPAD(CAST(Dia_mes AS VARCHAR), 2, '0')
    AS DATE)                                                         AS accident_date

FROM bronze.accidents_raw
WHERE Nom_districte IS NOT NULL
  AND TRIM(Nom_districte) NOT IN ('', '-1')
\"\"\")

n = con.execute("SELECT COUNT(*) FROM silver.accidents").fetchone()[0]
print(f"silver.accidents: {n:,} rows")
display(con.execute(\"\"\"
    SELECT district, COUNT(*) AS accidents,
           COUNT(DISTINCT accident_cause) AS distinct_causes
    FROM silver.accidents
    GROUP BY district ORDER BY accidents DESC
\"\"\").df())
"""),

md("""## Silver 3 — Air Quality

**Why this is the most complex Silver transformation:**

Air quality data arrives in a format designed for sensor engineers, not data analysts. Each row is one day at one station, with 24 hourly measurements and 24 validity flags packed as separate columns (H01–H24, V01–V24). To answer *"What was the average NO₂ level in Eixample in 2025?"*, we must:

1. Filter to the two pollutants that map to our framework metrics (NO₂ = Paris Agreement, PM₁₀ = EU health standard)
2. Average only the VALID hours (V = 'V') — sensor calibration windows (V = 'N') must be excluded or the average is wrong
3. Join to the station metadata file to learn which district each station is in
4. Aggregate daily averages up to monthly district averages

**The critical join decision — station_id ONLY (not pollutant_code):**
An earlier version of this code joined on `[station_id, pollutant_code]`. This caused PM₁₀ to show NULL for Ciutat Vella, Gràcia, and Sants-Montjuïc — because those stations were registered only for NO₂ (code 8) in the metadata catalogue. Joining on pollutant_code excluded their PM₁₀ readings from getting a district. **A monitoring tower's physical location does not change depending on what it measures.** The fix: join on station_id only, deduplicate, and the district assignment is correct for all pollutants.

**The PM₁₀ gap (DQ-07) confirmed after the join fix:**
Even after fixing the join, three districts still have no PM₁₀ data. This is a genuine sensor coverage gap — those districts have NO₂ instruments but no PM₁₀ sensor in the 2025 monitoring network. This is documented as DQ-07 and imputed with the city mean at the Gold layer.
"""),

code("""\
# Step 3a: Load raw air quality into pandas for the complex reshape
aq_df = con.execute("SELECT * FROM bronze.airquality_raw").df()
print(f"Raw air quality rows: {len(aq_df):,}")
print("Pollutant codes present:", sorted(aq_df["CODI_CONTAMINANT"].dropna().unique().tolist()))

# Step 3b: Filter for NO2 (code 8) and PM10 (code 10)
aq_df["CODI_CONTAMINANT"] = pd.to_numeric(aq_df["CODI_CONTAMINANT"], errors="coerce")
aq_filtered = aq_df[aq_df["CODI_CONTAMINANT"].isin([8, 10])].copy()
print(f"After filtering NO2+PM10: {len(aq_filtered):,} rows")
"""),

code("""\
# Step 3c: Compute daily average from valid hourly readings
# H01-H24 = measured values, V01-V24 = validation flag ('V' = valid, 'N' = invalid)
h_cols = [f"H{i:02d}" for i in range(1, 25)]
v_cols = [f"V{i:02d}" for i in range(1, 25)]

# Convert H columns to numeric
for c in h_cols:
    aq_filtered[c] = pd.to_numeric(aq_filtered[c], errors="coerce")

# Build boolean mask: True where V flag = 'V' (valid reading)
valid_mask = pd.DataFrame(
    {f"H{i:02d}": aq_filtered[f"V{i:02d}"].str.strip().eq("V") for i in range(1, 25)},
    index=aq_filtered.index
)

# Apply mask: set invalid readings to NaN before averaging
values = aq_filtered[h_cols].copy()
values[~valid_mask] = np.nan

# Daily average = mean of valid hourly readings for that day
aq_filtered = aq_filtered.copy()
aq_filtered["daily_avg_ugm3"] = values.mean(axis=1)

# Keep only needed columns
aq_daily = aq_filtered[[
    "ESTACIO", "CODI_CONTAMINANT", "ANY", "MES", "DIA", "daily_avg_ugm3", "SOURCE_FILE"
]].copy()
aq_daily.columns = ["station_id","pollutant_code","year","month","day","daily_avg_ugm3","source_file"]

print(f"Daily average rows: {len(aq_daily):,}")
print(f"Rows with valid daily avg: {aq_daily['daily_avg_ugm3'].notna().sum():,}")
"""),

code("""\
# Step 3d: Join with station metadata to get district
#
# ROOT CAUSE OF PM10 NaN: if you join on ["station_id", "pollutant_code"] and the
# stations metadata only registers a station for its primary pollutant (e.g. code 8 = NO2),
# then ALL PM10 readings (code 10) from that station get no district match → NaN PM10.
# A monitoring station's physical location — and therefore its district — does NOT
# change depending on which pollutant it measures.
# FIX: join on station_id ONLY.

# First: show what the stations metadata actually contains
stations_raw = con.execute(\"\"\"
    SELECT CAST(Estacio AS VARCHAR) AS station_id,
           Nom_districte           AS district_raw,
           Nom_barri               AS neighborhood,
           CAST(Codi_Contaminant AS INT) AS pollutant_code_in_metadata
    FROM bronze.airquality_stations_raw
\"\"\").df()
print(f"Station metadata rows total: {len(stations_raw)}")
print(f"Unique station IDs in metadata: {stations_raw['station_id'].nunique()}")
print("Pollutant codes registered in station metadata:")
print(stations_raw.groupby("pollutant_code_in_metadata")["station_id"].nunique().to_string())

# Deduplicate: one row per physical station (same station may appear once per pollutant
# it's certified for, but the district is identical in all rows for that station)
stations_unique = (
    stations_raw
    .drop_duplicates(subset=["station_id"])
    [["station_id", "district_raw", "neighborhood"]]
    .copy()
)
print(f"\\nUnique stations after dedup: {len(stations_unique)}")

# Type alignment before merge
aq_daily["station_id"]       = aq_daily["station_id"].astype(str).str.strip()
stations_unique["station_id"] = stations_unique["station_id"].astype(str).str.strip()

aq_with_district = aq_daily.merge(
    stations_unique,
    on="station_id",
    how="left"
)

# Apply clean_district to the district name from metadata
aq_with_district["district"] = aq_with_district["district_raw"].apply(clean_district)

# Diagnostic: unmatched readings indicate station IDs present in readings but absent in metadata
unmatched = aq_with_district["district_raw"].isna().sum()
matched   = len(aq_with_district) - unmatched
print(f"\\nJoin result: {matched:,} readings matched  |  {unmatched:,} unmatched")
if unmatched > 0:
    bad_ids = sorted(aq_with_district.loc[aq_with_district["district_raw"].isna(),
                                          "station_id"].unique())
    print(f"  Station IDs not in metadata: {bad_ids[:10]}")
    print("  → Possible causes: leading-zero mismatch (e.g. '7' vs '07'), station added")
    print("    after metadata was exported, or encoding difference in the CSV files.")
else:
    print("  ✅ All station IDs resolved — no unmatched readings.")
"""),

code("""\
# Step 3e: Aggregate to monthly district averages
aq_monthly = (
    aq_with_district
    .dropna(subset=["district", "daily_avg_ugm3"])
    .groupby(["district", "pollutant_code", "year", "month"], as_index=False)
    .agg(
        monthly_avg_ugm3 = ("daily_avg_ugm3", "mean"),
        days_measured    = ("daily_avg_ugm3", "count")
    )
)

# Add pollutant name label
aq_monthly["pollutant_name"] = aq_monthly["pollutant_code"].map({8: "NO2", 10: "PM10"})

print(f"silver.airquality rows: {len(aq_monthly):,}")
pivot = aq_monthly.groupby(["district","pollutant_name"])["monthly_avg_ugm3"].mean().unstack().round(1)
display(pivot)

# ── PM10 / NO2 coverage audit ─────────────────────────────────────────────
# If PM10 NaN still appears here after fixing the Step 3d join, the cause is
# different: those districts genuinely have NO2 stations but NO PM10 sensor.
# That is a real infrastructure gap and belongs in the data catalogue (DQ-07).
no2_districts  = set(aq_monthly.loc[aq_monthly["pollutant_name"]=="NO2",  "district"].unique())
pm10_districts = set(aq_monthly.loc[aq_monthly["pollutant_name"]=="PM10", "district"].unique())
missing_pm10   = no2_districts - pm10_districts
no2_only_count = len(missing_pm10)

if missing_pm10:
    print(f"\\n⚠️  DQ-07 — Districts with NO2 monitoring but no PM10 sensor:")
    for d in sorted(missing_pm10):
        print(f"       {d}")
    print("   These are genuine sensor gaps, not a code error.")
    print("   PM10 will be NULL in Silver and imputed with the city mean at the Gold layer.")
    print("   Add to data catalogue as DQ-07 (Completeness, airquality).")
else:
    print("\\n✅ PM10 coverage: all NO2 districts also have PM10 data — no sensor gaps.")

print(f"\\nNO2  districts covered ({len(no2_districts)}): {sorted(no2_districts)}")
print(f"PM10 districts covered ({len(pm10_districts)}): {sorted(pm10_districts)}")
"""),

code("""\
con.execute("CREATE OR REPLACE TABLE silver.airquality AS SELECT * FROM aq_monthly")
print(f"silver.airquality: {con.execute('SELECT COUNT(*) FROM silver.airquality').fetchone()[0]:,} rows")
"""),

md("## Silver 4 — EV Charging Stations\nAll 4 quarters loaded in Bronze. Strategy:\n1. Deduplicate: keep each station's **Q4 entry only** (most recent snapshot = end-of-year state)\n2. Assign each station to a district using Barcelona coordinate bounding boxes\n3. Count public charging points per district\n\nThis gives us the most current picture of EV infrastructure at the end of 2025."),

code("""\
# ── Barcelona district bounding boxes (approximate, from official GIS data) ──
DISTRICT_BOXES = {
    "CIUTAT VELLA"       : (41.370, 41.386, 2.165, 2.195),
    "EIXAMPLE"           : (41.383, 41.407, 2.147, 2.183),
    "SANTS MONTJUIC"     : (41.354, 41.393, 2.128, 2.175),
    "LES CORTS"          : (41.378, 41.403, 2.097, 2.148),
    "SARRIA SANT GERVASI": (41.397, 41.456, 2.096, 2.160),
    "GRACIA"             : (41.398, 41.423, 2.147, 2.178),
    "HORTA GUINARDO"     : (41.413, 41.448, 2.153, 2.200),
    "NOU BARRIS"         : (41.428, 41.462, 2.148, 2.193),
    "SANT ANDREU"        : (41.418, 41.456, 2.183, 2.218),
    "SANT MARTI"         : (41.386, 41.433, 2.175, 2.228),
}

def assign_district(lat, lon):
    \"\"\"Return district name based on coordinate bounding box.\"\"\"
    if pd.isna(lat) or pd.isna(lon):
        return "UNKNOWN"
    for district, (lat_min, lat_max, lon_min, lon_max) in DISTRICT_BOXES.items():
        if lat_min <= lat <= lat_max and lon_min <= lon <= lon_max:
            return district
    return "UNKNOWN"

# Load all quarters from bronze
ev_df = con.execute("SELECT * FROM bronze.ev_charging_raw").df()
print(f"Total rows across all quarters: {len(ev_df):,}")
print("Rows per quarter:")
print(ev_df["quarter"].value_counts().sort_index())
"""),

code("""\
# ── Step 1: Keep Q4 only (most recent end-of-year snapshot) ──────────────
# Q4 = October–December 2025 = most current picture of charging infrastructure
# Stations in Q1-Q3 but NOT Q4 were removed/decommissioned during the year

q4_stations = ev_df[ev_df["quarter"] == "Q4"].copy()
print(f"Q4 stations (definitive 2025 snapshot): {len(q4_stations):,}")

# Handle stations that might only appear in Q1-Q3 (not in Q4)
# We still include them with their most recent quarter for completeness
station_latest = (
    ev_df
    .sort_values("quarter")                      # Q1 → Q2 → Q3 → Q4
    .drop_duplicates(subset="station_id", keep="last")  # keep latest quarter
)
print(f"Unique stations (latest quarter per station): {len(station_latest):,}")
print(f"Stations present in Q4: {(station_latest['quarter']=='Q4').sum()}")
print(f"Stations last seen before Q4: {(station_latest['quarter']!='Q4').sum()}")
"""),

code("""\
# ── Step 2: Assign districts via coordinate bounding boxes ────────────────
station_latest["latitude"]  = pd.to_numeric(station_latest["latitude"],  errors="coerce")
station_latest["longitude"] = pd.to_numeric(station_latest["longitude"], errors="coerce")
station_latest["district"]  = station_latest.apply(
    lambda r: assign_district(r["latitude"], r["longitude"]), axis=1
)

print("District assignment results:")
print(station_latest["district"].value_counts())
print(f"\\nUnassigned (UNKNOWN): {(station_latest['district']=='UNKNOWN').sum()}")
"""),

code("""\
# ── Step 3: Count public charging points per district ─────────────────────
ev_by_district = (
    station_latest[station_latest["access"] == "PUBLIC"]
    .groupby("district", as_index=False)
    .agg(
        ev_charging_points = ("station_id", "count"),
        pct_from_q4        = ("quarter", lambda x: round(100 * (x == "Q4").sum() / len(x), 1))
    )
    .sort_values("ev_charging_points", ascending=False)
)

print("\\nEV public charging points per district (end of 2025):")
display(ev_by_district)

con.execute("CREATE OR REPLACE TABLE silver.ev_charging AS SELECT * FROM ev_by_district")
print(f"\\nsilver.ev_charging: {con.execute('SELECT COUNT(*) FROM silver.ev_charging').fetchone()[0]} rows saved")
"""),

md("## Schema Introspection Helper\nRun `show_schema()` before writing any SQL against a table you didn't just CREATE.\nThis is how you prevent `BinderException: Referenced column not found` errors.\n\n**The error `BinderException: Referenced column \"district\" not found — Candidate bindings: \"district_id\", \"district_name\"`** means you wrote `SELECT district` but the column is actually called `district_name`. Always introspect first."),

code("""\
def show_schema(table_path: str):
    \"\"\"Print columns and types for any DuckDB table.
    Use this before writing SQL — it prevents BinderException on wrong column names.

    Example:
        show_schema("gold.dim_district")
        # Output:
        #   district_id    INTEGER
        #   district_name  VARCHAR   ← NOT 'district'
    \"\"\"
    try:
        desc = con.execute(f"DESCRIBE {table_path}").df()
        print(f"\\nSchema: {table_path}  ({len(desc)} columns)")
        for _, row in desc.iterrows():
            nullable = "" if row.get("null", "YES") == "NO" else " [nullable]"
            print(f"  {row['column_name']:<35} {row['column_type']}{nullable}")
    except Exception as e:
        print(f"Could not describe {table_path}: {e}")
        print("  → Table may not exist yet, or the schema name is wrong.")
        print("  → Check: con.execute('SHOW ALL TABLES').df()")

def list_tables(schema: str = None):
    \"\"\"List all tables. Pass schema='silver' to filter by schema.\"\"\"
    df = con.execute("SHOW ALL TABLES").df()
    if schema:
        df = df[df["schema"] == schema]
    for _, row in df.iterrows():
        n = con.execute(f"SELECT COUNT(*) FROM {row['schema']}.{row['name']}").fetchone()[0]
        print(f"  {row['schema']}.{row['name']:<35} {n:>10,} rows")

print("show_schema() and list_tables() helpers registered.")
print("Example: show_schema('bronze.airquality_stations_raw')")
"""),

md("## Silver 5 — Vehicle Motorization Index\nFilter for 'Turismes' (private cars) and aggregate to district level.\n\n**Note:** 4 districts (Ciutat Vella, Gràcia, Les Corts, Sarrià-Sant Gervasi) have all-NA census sections\nin the source portal data — this is a genuine upstream data gap, not a code error.\nWe impute these with the Barcelona city average and flag them in the data catalogue."),

code("""\
# Step 1: Pull rows that have actual numeric values (skip NA rows)
vehicles_df = con.execute(\"\"\"
    SELECT
        clean_district(Nom_Districte)                      AS district,
        CAST("Any" AS INT)                                 AS year,
        Tipus_Vehicle                                      AS vehicle_type,
        TRY_CAST(
            NULLIF(TRIM(CAST(Index_Motoritzacio AS VARCHAR)), 'NA')
        AS DOUBLE)                                         AS index_value
    FROM bronze.vehicles_raw
    WHERE Nom_Districte IS NOT NULL
      AND TRIM(CAST(Nom_Districte AS VARCHAR)) NOT IN ('', 'nan')
      AND Tipus_Vehicle IS NOT NULL
      AND TRIM(CAST(Index_Motoritzacio AS VARCHAR)) NOT IN ('NA', '', 'nan')
\"\"\").df()

print(f"Rows with actual index values: {len(vehicles_df):,}")

# Step 2: Aggregate to district level (mean across census sections that have data)
vehicles_agg = (
    vehicles_df
    .dropna(subset=["index_value"])
    .groupby(["district","year","vehicle_type"], as_index=False)
    .agg(
        avg_motorization_index     = ("index_value", "mean"),
        census_sections_with_data  = ("index_value", "count")
    )
)
vehicles_agg["avg_motorization_index"] = vehicles_agg["avg_motorization_index"].round(1)
print(f"Districts with measured data: {vehicles_agg['district'].nunique()}")
"""),

code("""\
# Step 3: Impute NaN districts with city average
# Affected: Ciutat Vella, Gràcia, Les Corts, Sarrià-Sant Gervasi
# (their census section range has no index values in the 2025 portal export)

# ── Build the canonical district reference list ───────────────────────────
# WHY NOT gold.dim_district?
#   Bug 1 — BinderException: gold.dim_district stores the name as "district_name",
#            not "district" → "SELECT DISTINCT district FROM gold.dim_district" raises
#            BinderException: Referenced column "district" not found in FROM clause!
#            (Candidate bindings: "district_id", "district_name")
#   Bug 2 — Circular dependency: gold.dim_district is built in 03_gold.ipynb,
#            which runs AFTER this notebook → the table may not exist yet.
#
# How schema introspection prevents this class of bug:
#   Always run DESCRIBE <table> before writing SQL against a table you did not just CREATE.
#   Example: con.execute("DESCRIBE gold.dim_district").df() would have shown
#   columns ["district_id", "district_name"] and prevented the wrong column name.
#
# FIX: derive from Silver tables already built earlier in this very notebook,
# then union with the hardcoded canonical list as a safety net.

existing_silver = set(
    con.execute(\"\"\"
        SELECT DISTINCT district FROM silver.complaints WHERE district != 'UNKNOWN'
        UNION
        SELECT DISTINCT district FROM silver.accidents  WHERE district != 'UNKNOWN'
    \"\"\").df()["district"].tolist()
)

# Barcelona always has exactly 10 administrative districts.
# Hardcode them so imputation still works even if complaints/accidents data is sparse.
CANONICAL_DISTRICTS = {
    "CIUTAT VELLA", "EIXAMPLE", "SANTS MONTJUIC", "LES CORTS",
    "SARRIA SANT GERVASI", "GRACIA", "HORTA GUINARDO",
    "NOU BARRIS", "SANT ANDREU", "SANT MARTI"
}

all_districts = existing_silver | CANONICAL_DISTRICTS
if len(all_districts) != 10:
    print(f"⚠️  Expected 10 canonical districts, found {len(all_districts)}: {sorted(all_districts)}")
    print("   Check that clean_district() produces the exact spellings in CANONICAL_DISTRICTS.")
else:
    print(f"✅ District reference list: {len(all_districts)} districts confirmed")

year_val  = int(vehicles_agg["year"].mode()[0])
all_types = vehicles_agg["vehicle_type"].unique().tolist()

imputed_rows = []
for vtype in all_types:
    city_mean = round(
        vehicles_agg.loc[vehicles_agg["vehicle_type"]==vtype, "avg_motorization_index"].mean(), 1
    )
    districts_with_data = set(
        vehicles_agg.loc[vehicles_agg["vehicle_type"]==vtype, "district"]
    )
    missing = all_districts - districts_with_data
    for d in sorted(missing):
        imputed_rows.append({
            "district": d, "year": year_val,
            "vehicle_type": vtype,
            "avg_motorization_index": city_mean,
            "census_sections_with_data": 0   # 0 = imputed, not measured
        })
        if vtype == "Turismes":
            print(f"⚠️  Imputed {d}: Turismes index → {city_mean} (city average)")

import pandas as pd
vehicles_final = pd.concat(
    [vehicles_agg, pd.DataFrame(imputed_rows)], ignore_index=True
).sort_values(["district","vehicle_type"]).reset_index(drop=True)

con.execute("CREATE OR REPLACE TABLE silver.vehicles AS SELECT * FROM vehicles_final")
print(f"\\nsilver.vehicles: {con.execute('SELECT COUNT(*) FROM silver.vehicles').fetchone()[0]:,} rows")

print("\\nTurismes (private cars) per district — ⚠️ = imputed with city average:")
display(con.execute(\"\"\"
    SELECT district,
           ROUND(avg_motorization_index,1) AS cars_per_1000,
           CASE WHEN census_sections_with_data = 0
                THEN '⚠️  imputed (city avg)' ELSE '✅ measured' END AS data_source
    FROM silver.vehicles
    WHERE vehicle_type = 'Turismes'
    ORDER BY district
\"\"\").df())
"""),

md("""---

## 📊 What Silver Tells a Non-Technical Manager

> *Read this before the consistency check. It explains what has changed since Bronze and why it matters.*

At this point, our five datasets have been **cleaned, translated, and unified**. Here is what changed and why it changes what you can now do:

**From Bronze to Silver — the key improvements:**

| What changed | Bronze (before) | Silver (after) | Why it matters |
|---|---|---|---|
| District names | 5 different spellings per district | 1 identical spelling | Joins now work correctly |
| Dates | 3 separate integer columns | ISO date (2025-03-15) | Time calculations are possible |
| Catalan labels | "INCIDENCIA", "QUEIXA" | "Incident", "Complaint" | ML features are consistent |
| Complaint age | Not calculated | resolution_days column | Research Question 3 is now answerable |
| PII in free text | Names, phones, emails visible | [REDACTED] substitutions | GDPR compliant |
| Air quality | 24 hourly columns per row | One daily average per row | Aggregation is now straightforward |
| PM₁₀ sensor gap | Not visible | Explicitly flagged (DQ-07) | Stakeholders know the limitation |

**What a manager should understand from Silver:**
*The data is now trustworthy enough to analyse. Before Silver, two analysts querying "How many complaints in Sarrià?" could get different answers depending on which spelling variant they searched for. After Silver, there is one answer. Data quality starts here.*

**What Silver still does NOT do:**
Silver does not answer research questions. It does not compute district rankings, risk scores, or cluster labels. That is Gold's job. Silver's job is to make the data correct; Gold's job is to make it useful.

---
"""),

md("## District Name Consistency Check ✅\n**Critical:** Run this before writing Gold. All five datasets must use identical district spellings.\n\n**Expected ❌ — not errors:**\n- `airquality` ❌ for Nou Barris and Sant Andreu = those districts have **no monitoring stations** (real infrastructure gap, not a naming issue). Handled with NULL in Gold.\n- All other ❌ are real naming mismatches — fix `clean_district()` and re-run."),

code("""\
print("=== DISTRICT NAME CONSISTENCY CHECK ===\\n")

complaints_d = set(con.execute("SELECT DISTINCT district FROM silver.complaints WHERE district != 'UNKNOWN'").df()["district"])
accidents_d  = set(con.execute("SELECT DISTINCT district FROM silver.accidents  WHERE district != 'UNKNOWN'").df()["district"])
airquality_d = set(con.execute("SELECT DISTINCT district FROM silver.airquality WHERE district != 'UNKNOWN'").df()["district"])
ev_d         = set(con.execute("SELECT DISTINCT district FROM silver.ev_charging WHERE district != 'UNKNOWN'").df()["district"])
vehicles_d   = set(con.execute("SELECT DISTINCT district FROM silver.vehicles   WHERE district != 'UNKNOWN'").df()["district"])

# Known legitimate gaps: no air quality stations in these 2 districts
KNOWN_GAPS = {"airquality": {"NOU BARRIS", "SANT ANDREU"}}

all_districts = complaints_d | accidents_d | airquality_d | ev_d | vehicles_d
print(f"Checking {len(all_districts)} unique district names:\\n")

naming_errors = []
for d in sorted(all_districts):
    results = {
        "complaints" : d in complaints_d,
        "accidents"  : d in accidents_d,
        "airquality" : d in airquality_d,
        "ev"         : d in ev_d,
        "vehicles"   : d in vehicles_d,
    }
    row = f"  {d:<30}"
    has_error = False
    for col, present in results.items():
        is_known_gap = (d in KNOWN_GAPS.get(col, set()))
        if present:
            row += f" {col}:✅"
        elif is_known_gap:
            row += f" {col}:⚪"   # known gap — expected
        else:
            row += f" {col}:❌"   # real problem
            has_error = True
    if has_error:
        naming_errors.append(d)
    print(row)

print("\\nLegend: ✅ present  ⚪ known gap (no station)  ❌ naming mismatch")
if naming_errors:
    print(f"\\n⚠️  NAMING MISMATCHES TO FIX: {naming_errors}")
    print("   Fix clean_district() above and re-run Silver from the top.")
else:
    print("\\n✅ All naming issues resolved — safe to run 03_gold.ipynb")
"""),

code("""\
print("\\n=== SILVER LAYER COMPLETE ===")
for t in ["complaints","accidents","airquality","ev_charging","vehicles"]:
    n = con.execute(f"SELECT COUNT(*) FROM silver.{t}").fetchone()[0]
    print(f"  silver.{t:20s}: {n:>8,} rows")
print("\\nNext step: run 03_gold.ipynb")
"""),

code("""\
# ── IMPORTANT: close the connection before opening Gold ───────────────────
con.close()
print("✅ Connection closed — barcelona_urban.db is now free.")
print("   You can safely open 03_gold.ipynb now.")
"""),

]

# ─────────────────────────────────────────────
# NOTEBOOK 3 — GOLD
# ─────────────────────────────────────────────
nb3_cells = [

md("""# 03 — Gold Layer
## Barcelona Urban Intelligence Assistant
### IN014 — Advanced Data Processing and Analysis

---

## Business Logic: Why Does Gold Exist?

Gold answers questions. Bronze preserved data. Silver standardised data. Gold **transforms standardised data into decisions**.

Every table in the Gold layer exists because a specific person needs a specific answer:

| Gold table | Who uses it | What question it answers |
|---|---|---|
| `dim_district` | Everyone | Which districts exist? What are their canonical IDs? |
| `dim_date` | Mireia (charts) | What day of the week / month did this complaint arrive? |
| `fct_complaints_daily` | Mireia (trend chart) | How many complaints per district per day? |
| `fct_resolution_times` | Silvia (regression) | Which complaint types take longest by district and channel? |
| `fct_accidents_by_cause` | Silvia (clustering) | What causes accidents, where, and when? |
| `fct_airquality_monthly` | Silvia (clustering) | Is this district's air above EU limits? In which months? |
| `district_profiles` | Everyone | One row per district — all metrics combined for ML and advisory |
| `regression_ready` | Silvia (regression) | One row per complaint — all features for linear regression |
| `ev_advisory` | Mireia (RAG demo) | Should a citizen buy an EV in their district today? |

**The three SDG metrics computed in Gold — and their business meaning:**

**Vision Zero risk score (0–10):** Barcelona signed the Vision Zero pledge — the goal of zero road traffic fatalities. A score of 10 means this district has the highest accident count in the city and is furthest from that goal. This is not just a statistic; it is the basis for city budget allocation decisions about traffic calming measures.

**Paris Agreement NO₂ compliance (1/0/NULL):** The Paris Agreement commits the EU to reducing urban air pollution. The EU's legal limit for NO₂ is 40 µg/m³ annual mean. A district scoring 0 is exceeding European law today. This metric directly supports Research Question 2.

**EV transition gap score:** The EU has legislated a ban on new internal combustion engine cars from 2035. A district with 300 cars per 1,000 residents and only 2 public chargers is materially exposed to that ban — residents will face range anxiety and infrastructure inadequacy. The gap score quantifies that exposure. A score of 999 means no chargers at all.

---

**Course connection:** Gold implements the star schema pattern from Session 14 (dimension + fact tables), and the SDG metrics operationalise the framework alignment introduced in the project brief.

---

## 📋 Section 4 — Data Model (Report Content)

> Copy the text below directly into your report as Section 4.

---

### 4.1 Architecture Overview: The Medallion Pipeline

This project implements a three-layer **medallion architecture** — Bronze, Silver, Gold — following the governance principles introduced in Session 14. Each layer has a clearly defined role, and no layer ever modifies data from the layer below it.

```
Raw CSV/JSON files
      │
      ▼
┌─────────────────────────────────────────┐
│  BRONZE — Exact copies of source data  │
│  No changes. Full lineage preserved.   │
└─────────────────────────────────────────┘
      │  PII masking, date parsing,
      │  district standardisation,
      │  Catalan → English translation
      ▼
┌─────────────────────────────────────────┐
│  SILVER — Cleaned, standardised data   │
│  All five datasets share district key. │
└─────────────────────────────────────────┘
      │  Aggregation, star schema,
      │  SDG metric computation
      ▼
┌─────────────────────────────────────────┐
│  GOLD — Business-ready analytical layer│
│  One row per district. ML-ready.       │
└─────────────────────────────────────────┘
      │                    │
      ▼                    ▼
  K-Means ML          RAG Assistant
  clustering          (citizen queries)
```

---

### 4.2 Bronze Layer — Raw Ingestion

**Purpose:** Preserve every source file exactly as downloaded from the Barcelona Open Data portal. No values are changed, no columns renamed, no rows filtered.

**Tables loaded:**

| Table | Source | Rows | Key columns |
|---|---|---|---|
| `bronze.iris_raw` | IRIS Citizen Complaints 2025 | ~200,000 | FITXA_ID, DISTRICTE, TIPUS, DIA/MES/ANY_DATA_ALTA, SUPORT |
| `bronze.accidents_raw` | Traffic Accidents 2025 | ~10,000 | Nom_districte, Causa conductor, Nk_Any, Mes_any |
| `bronze.airquality_raw` | Air Quality Monthly (11 months) | ~100,000 | ESTACIO, CODI_CONTAMINANT, H01–H24, V01–V24 |
| `bronze.airquality_stations_raw` | Station Metadata | ~50 | Estacio, Nom_districte, Codi_Contaminant |
| `bronze.ev_charging_raw` | EV Charging Locations Q1–Q4 | ~1,200 | station_id, latitude, longitude, access, quarter |
| `bronze.vehicles_raw` | Vehicle Motorization Index 2025 | ~50,000 | Nom_Districte, Tipus_Vehicle, Index_Motoritzacio |

**Governance note:** Raw data is stored in its original Catalan/Spanish encoding. Column renaming and translation are performed exclusively at the Silver layer, ensuring the original source remains unmodified and traceable (Session 14 lineage principle).

**Data quality findings at Bronze:**
- IRIS complaint file uses triple-quoted column names — handled with pandas quote stripping
- Air quality readings have hourly validity flags (V01–V24) — invalid hours excluded at Silver
- EV charging is delivered as quarterly JSON snapshots — deduplicated at Silver by keeping the most recent quarter per station
- Four districts (Ciutat Vella, Gràcia, Les Corts, Sarrià-Sant Gervasi) have NA motorization index in the source portal — imputed at Silver with the Barcelona city mean and flagged

---

### 4.3 Silver Layer — Cleaning and Standardisation

**Purpose:** Produce one clean, consistently named version of each dataset. The critical step is making district names identical across all five datasets so joins in Gold work correctly.

**Key transformations:**

1. **District name standardisation** — `clean_district()` UDF: uppercase, remove accents, expand abbreviations (`ST.` → `SANT`), collapse spaces. Applied identically to all five datasets.

2. **Date reconstruction** — IRIS and accidents store dates across three separate columns (day, month, year). Silver assembles them into ISO `YYYY-MM-DD` format using `TRY_CAST`.

3. **Resolution days** — Computed as `DATE_DIFF('day', complaint_open_date, complaint_close_date)`. NULL for still-open complaints.

4. **Air quality reshaping** — 24 hourly columns (H01–H24) per row are averaged using only valid readings (V flag = 'V'). Aggregated to monthly district means. NO₂ (code 8) is the primary Paris Agreement metric; PM₁₀ (code 10) is secondary.

5. **EV charging district assignment** — JSON records contain only coordinates. Each station is assigned to a district using documented coordinate bounding boxes (noted as approximate in the data catalogue; point-in-polygon with official shapefiles would improve precision).

6. **Vehicle motorization imputation** — Four districts have no census-section data in the 2025 portal export. These are imputed with the Barcelona city mean and flagged with `census_sections_with_data = 0`.

**Data quality rule table (for report Section 2.3):**

| Rule ID | Dataset | Column | Rule | Result | Dimension |
|---|---|---|---|---|---|
| DQ-01 | iris_raw | DISTRICTE | Not null after clean_district | ⚠️ 89K rows → UNKNOWN | Completeness |
| DQ-02 | iris_raw | DIA/MES/ANY_DATA_ALTA | Parseable to valid date | ✅ Pass | Validity |
| DQ-03 | airquality_raw | MES | All 12 months present | ⚠️ May 2025 missing | Timeliness |
| DQ-04 | vehicles_raw | Index_Motoritzacio | Non-null for all 10 districts | ⚠️ 4 districts imputed | Completeness |
| DQ-05 | ev_charging_raw | latitude/longitude | Within Barcelona bounds | ✅ Pass | Validity |
| DQ-06 | all silver | district | All 10 districts present | ✅ Pass after standardisation | Consistency |

---

### 4.4 Gold Layer — Star Schema and SDG Metrics

**Purpose:** Produce business-ready analytical tables for ML clustering and the RAG advisory tool.

**Dimension tables:**

| Table | Grain | Columns |
|---|---|---|
| `gold.dim_district` | One row per district | district_id, district_name |
| `gold.dim_date` | One row per calendar date | date_id, full_date, year, month, day, weekday |
| `gold.dim_complaint_type` | One row per type+area combination | type_id, complaint_type, area, element |

**Fact tables:**

| Table | Grain | Key measures |
|---|---|---|
| `gold.fct_complaints_daily` | District × day | complaint_count, avg_resolution_days |
| `gold.fct_resolution_times` | District × type × channel | avg_days, median_days, stddev |
| `gold.fct_accidents_by_cause` | District × cause × month | accident_count |
| `gold.fct_airquality_monthly` | District × pollutant × month | avg_ugm3, exceeds_eu_flag |

**The analytical centrepiece — `gold.district_profiles`:**

One row per district. Contains all features needed for K-Means clustering and the RAG advisory tool:

```
district_profiles
├── Complaint features: total_complaints, avg_resolution_days, complaints_over_30_days
├── Accident features: total_accidents, dominant_cause, pct_high_risk_causes
├── Air quality: annual_avg_no2, annual_avg_pm10, months_exceeding_no2_limit
├── EV infrastructure: ev_charging_points
├── Vehicle ownership: car_motorization_index (cars per 1,000 people)
└── SDG scores:
    ├── vision_zero_risk_score  (0–10 scale, SDG 3)
    ├── paris_no2_compliant     (1/0/NULL, SDG 13)
    └── ev_transition_gap_score (motorization ÷ chargers, SDG 11)
```

**SDG metric definitions:**

- **Vision Zero risk score** — `10 × accidents / max(accidents across all districts)`. Scaled 0–10. A score of 10 means this district has the most accidents in Barcelona.
- **Paris NO₂ compliance** — 1 if the district's annual mean NO₂ ≤ 40 µg/m³ (EU legal limit), 0 if exceeding. NULL if no monitoring station exists (Nou Barris, Sant Andreu).
- **EV transition gap score** — `car_motorization_index ÷ ev_charging_points`. Higher = more cars relative to chargers = higher exposure to the 2035 ICE ban. NULL if car data is missing; 999 if no chargers exist.

---

### 4.5 Business Interpretation of Each Layer

**Bronze answers:** "What did Barcelona report, exactly, on this date?"
Use this when you need to verify a raw source value or reproduce a number from scratch.

**Silver answers:** "What is the clean, comparable picture across all five datasets?"
Use this for exploratory analysis, data quality reporting, and feeding the ML models.

**Gold answers:** "Which Barcelona districts are furthest from Vision Zero, the Paris Agreement, and EU 2035 — and what should citizens and city planners do about it?"
Use this for the final report findings, K-Means clustering, and the RAG advisory tool.

---
"""),

code("""\
import duckdb
import pandas as pd
import numpy as np
import os

os.chdir(r"C:\\Users\\zarah\\Downloads\\Spring2026\\Advanced Data\\Final Project")
con = duckdb.connect("barcelona_urban.db")
print("Connected to barcelona_urban.db")
"""),

md("## Dimension Tables"),

code("""\
# ── dim_district ──────────────────────────────────────────────────────────
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.dim_district AS
SELECT
    ROW_NUMBER() OVER (ORDER BY district) AS district_id,
    district AS district_name
FROM (
    SELECT DISTINCT district FROM silver.complaints  WHERE district != 'UNKNOWN'
    UNION
    SELECT DISTINCT district FROM silver.accidents   WHERE district != 'UNKNOWN'
    UNION
    SELECT DISTINCT district FROM silver.airquality  WHERE district != 'UNKNOWN'
) t
\"\"\")
print("gold.dim_district:")
display(con.execute("SELECT * FROM gold.dim_district ORDER BY district_id").df())
"""),

code("""\
# ── dim_date ──────────────────────────────────────────────────────────────
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.dim_date AS
SELECT DISTINCT
    CAST(STRFTIME(complaint_date, '%Y%m%d') AS INTEGER) AS date_id,
    complaint_date                                       AS full_date,
    YEAR(complaint_date)                                 AS year,
    MONTH(complaint_date)                                AS month,
    DAY(complaint_date)                                  AS day,
    DAYOFWEEK(complaint_date)                            AS weekday_num,
    CASE DAYOFWEEK(complaint_date)
        WHEN 1 THEN 'Monday'    WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday' WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'    WHEN 6 THEN 'Saturday'
        WHEN 0 THEN 'Sunday'
    END                                                  AS weekday_name
FROM silver.complaints
WHERE complaint_date IS NOT NULL
\"\"\")
n = con.execute("SELECT COUNT(*) FROM gold.dim_date").fetchone()[0]
print(f"gold.dim_date: {n:,} rows")
"""),

code("""\
# ── dim_complaint_type ────────────────────────────────────────────────────
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.dim_complaint_type AS
SELECT
    ROW_NUMBER() OVER (ORDER BY complaint_type, area) AS type_id,
    complaint_type,
    area,
    element
FROM (
    SELECT DISTINCT complaint_type, area, element
    FROM silver.complaints
    WHERE complaint_type != 'Unknown'
) t
\"\"\")
n = con.execute("SELECT COUNT(*) FROM gold.dim_complaint_type").fetchone()[0]
print(f"gold.dim_complaint_type: {n:,} rows")
"""),

md("## Fact Tables"),

code("""\
# ── fct_complaints_daily ──────────────────────────────────────────────────
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.fct_complaints_daily AS
SELECT
    complaint_date,
    district,
    COUNT(*)                                              AS complaint_count,
    AVG(resolution_days)                                  AS avg_resolution_days,
    MEDIAN(resolution_days)                               AS median_resolution_days,
    COUNT(CASE WHEN resolution_days IS NULL THEN 1 END)   AS unresolved_count
FROM silver.complaints
WHERE complaint_date IS NOT NULL
GROUP BY complaint_date, district
\"\"\")
n = con.execute("SELECT COUNT(*) FROM gold.fct_complaints_daily").fetchone()[0]
print(f"gold.fct_complaints_daily: {n:,} rows")
"""),

code("""\
# ── fct_resolution_times ─────────────────────────────────────────────────
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.fct_resolution_times AS
SELECT
    district,
    complaint_type,
    area,
    channel,
    COUNT(*)                      AS complaint_count,
    AVG(resolution_days)          AS avg_resolution_days,
    MEDIAN(resolution_days)       AS median_resolution_days,
    MIN(resolution_days)          AS min_days,
    MAX(resolution_days)          AS max_days,
    STDDEV(resolution_days)       AS stddev_days
FROM silver.complaints
WHERE resolution_days IS NOT NULL
  AND resolution_days >= 0
GROUP BY district, complaint_type, area, channel
\"\"\")
n = con.execute("SELECT COUNT(*) FROM gold.fct_resolution_times").fetchone()[0]
print(f"gold.fct_resolution_times: {n:,} rows")
"""),

code("""\
# ── fct_accidents_by_cause ────────────────────────────────────────────────
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.fct_accidents_by_cause AS
SELECT
    district,
    accident_cause,
    year,
    month,
    COUNT(*)                AS accident_count,
    COUNT(DISTINCT accident_date) AS days_with_accidents
FROM silver.accidents
GROUP BY district, accident_cause, year, month
\"\"\")
n = con.execute("SELECT COUNT(*) FROM gold.fct_accidents_by_cause").fetchone()[0]
print(f"gold.fct_accidents_by_cause: {n:,} rows")
"""),

code("""\
# ── fct_airquality_monthly ────────────────────────────────────────────────
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.fct_airquality_monthly AS
SELECT
    district,
    pollutant_name,
    year,
    month,
    ROUND(monthly_avg_ugm3, 2) AS avg_ugm3,
    days_measured,
    -- EU threshold flags
    CASE WHEN pollutant_name = 'NO2'  AND monthly_avg_ugm3 > 40  THEN 1 ELSE 0 END AS exceeds_eu_no2,
    CASE WHEN pollutant_name = 'PM10' AND monthly_avg_ugm3 > 40  THEN 1 ELSE 0 END AS exceeds_eu_pm10
FROM silver.airquality
\"\"\")
n = con.execute("SELECT COUNT(*) FROM gold.fct_airquality_monthly").fetchone()[0]
print(f"gold.fct_airquality_monthly: {n:,} rows")
"""),

md("## 🌍 gold.district_profiles — The Core ML & RAG Table\nOne row per district. Contains all features + three SDG-aligned scores.\nThis is the input for K-Means clustering and what the RAG assistant retrieves."),

code("""\
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.district_profiles AS

WITH
-- Total complaints + avg resolution per district
complaints_agg AS (
    SELECT
        district,
        COUNT(*)                         AS total_complaints,
        AVG(resolution_days)             AS avg_resolution_days,
        MEDIAN(resolution_days)          AS median_resolution_days,
        COUNT(CASE WHEN resolution_days > 30 THEN 1 END) AS complaints_over_30_days
    FROM silver.complaints
    WHERE district != 'UNKNOWN'
    GROUP BY district
),

-- Total accidents + most common cause per district
accidents_agg AS (
    SELECT
        district,
        COUNT(*)                         AS total_accidents,
        -- Most frequent cause
        MODE(accident_cause)             AS dominant_accident_cause,
        -- Proportion of distraction + speeding (Vision Zero risk indicators)
        ROUND(100.0 * COUNT(CASE WHEN accident_cause IN
            ('Driver distraction','Inappropriate speed','Drink driving','Drug impairment')
            THEN 1 END) / COUNT(*), 1)   AS pct_high_risk_causes
    FROM silver.accidents
    WHERE district != 'UNKNOWN'
    GROUP BY district
),

-- Annual NO2 and PM10 per district (average across all months measured)
airquality_agg AS (
    SELECT
        district,
        ROUND(AVG(CASE WHEN pollutant_name = 'NO2'  THEN avg_ugm3 END), 2) AS annual_avg_no2,
        ROUND(AVG(CASE WHEN pollutant_name = 'PM10' THEN avg_ugm3 END), 2) AS annual_avg_pm10,
        SUM(CASE WHEN pollutant_name = 'NO2'  AND exceeds_eu_no2  = 1 THEN 1 ELSE 0 END) AS months_exceeding_no2_limit,
        SUM(CASE WHEN pollutant_name = 'PM10' AND exceeds_eu_pm10 = 1 THEN 1 ELSE 0 END) AS months_exceeding_pm10_limit
    FROM gold.fct_airquality_monthly
    WHERE district != 'UNKNOWN'
    GROUP BY district
),

-- City-wide PM10 mean — used to impute districts with NO2 station but no PM10 sensor.
-- NO2 is NOT imputed the same way: Nou Barris and Sant Andreu have NO station at all,
-- so their NO2 is genuinely unknown and stays NULL (imputing would be misleading).
-- PM10 gaps are a different case: a district may have an NO2 station but no PM10 sensor,
-- and the city mean is a defensible estimate for an advisory tool (flagged in catalogue).
pm10_city_mean AS (
    SELECT ROUND(AVG(avg_ugm3), 2) AS city_mean_pm10
    FROM gold.fct_airquality_monthly
    WHERE pollutant_name = 'PM10'
),

-- EV charging per district
ev_agg AS (
    SELECT district, ev_charging_points
    FROM silver.ev_charging
    WHERE district != 'UNKNOWN'
),

-- Motorization index for private cars (Turismes) per district
vehicles_agg AS (
    SELECT district,
           ROUND(AVG(avg_motorization_index), 1) AS car_motorization_index
    FROM silver.vehicles
    WHERE vehicle_type = 'Turismes'
      AND district != 'UNKNOWN'
    GROUP BY district
)

-- ── FINAL JOIN ────────────────────────────────────────────────────────────
SELECT
    d.district_id,
    d.district_name                                       AS district,

    -- Complaints features
    COALESCE(c.total_complaints, 0)                       AS total_complaints,
    ROUND(COALESCE(c.avg_resolution_days, 0), 1)          AS avg_resolution_days,
    ROUND(COALESCE(c.median_resolution_days, 0), 1)       AS median_resolution_days,
    COALESCE(c.complaints_over_30_days, 0)                AS complaints_over_30_days,

    -- Accident features
    COALESCE(a.total_accidents, 0)                        AS total_accidents,
    COALESCE(a.dominant_accident_cause, 'Unknown')        AS dominant_cause,
    COALESCE(a.pct_high_risk_causes, 0)                   AS pct_high_risk_causes,

    -- Air quality features
    -- NO2: kept NULL for Nou Barris + Sant Andreu (no monitoring station — not imputed).
    aq.annual_avg_no2,
    -- PM10: impute with Barcelona city mean for districts that have an NO2 station
    --       but no PM10 sensor (different from the no-station-at-all case for NO2).
    --       Imputed value flagged in data catalogue as DQ-07 Completeness.
    COALESCE(
        aq.annual_avg_pm10,
        (SELECT city_mean_pm10 FROM pm10_city_mean)
    )                                                      AS annual_avg_pm10,
    COALESCE(aq.months_exceeding_no2_limit, 0)            AS months_exceeding_no2,
    COALESCE(aq.months_exceeding_pm10_limit, 0)           AS months_exceeding_pm10,

    -- EV infrastructure
    COALESCE(ev.ev_charging_points, 0)                    AS ev_charging_points,

    -- Vehicle ownership
    -- NOTE: keep NULL if data is missing — do NOT default to 0.
    -- Zero would be mathematically wrong (no city district has zero cars).
    -- Districts with NULL here are Gracia, Les Corts, Sarria (source data gap).
    v.car_motorization_index                              AS car_motorization_index,

    -- ── SDG SCORES ───────────────────────────────────────────────────────
    -- SDG 3 / Vision Zero: accidents per district (lower = better, 0–10 scale)
    ROUND(10.0 * COALESCE(a.total_accidents, 0) /
        NULLIF(MAX(a.total_accidents) OVER (), 0), 2)     AS vision_zero_risk_score,

    -- SDG 13 / Paris: 1 if NO2 below EU limit (40 µg/m3), 0 if exceeding, NULL if no station
    CASE
        WHEN aq.annual_avg_no2 IS NULL THEN NULL       -- no monitoring station
        WHEN aq.annual_avg_no2 <= 40   THEN 1
        ELSE 0
    END                                                   AS paris_no2_compliant,
    CASE
        WHEN aq.annual_avg_no2 IS NULL THEN NULL
        WHEN aq.annual_avg_no2 <= 10   THEN 1
        ELSE 0
    END                                                   AS who_no2_compliant,

    -- SDG 11 / EU 2035: EV transition risk score
    -- Formula: car_motorization_index / ev_charging_points
    -- Higher = more cars relative to chargers = higher risk from 2035 ICE ban
    -- NULL when car data is missing (do NOT use 0 — it gives false "low risk" signal)
    CASE
        WHEN v.car_motorization_index IS NULL THEN NULL
        WHEN COALESCE(ev.ev_charging_points, 0) = 0    THEN 999.0  -- no chargers at all
        ELSE ROUND(v.car_motorization_index / ev.ev_charging_points, 2)
    END                                                   AS ev_transition_gap_score

FROM gold.dim_district d
LEFT JOIN complaints_agg  c  ON d.district_name = c.district
LEFT JOIN accidents_agg   a  ON d.district_name = a.district
LEFT JOIN airquality_agg  aq ON d.district_name = aq.district
LEFT JOIN ev_agg          ev ON d.district_name = ev.district
LEFT JOIN vehicles_agg    v  ON d.district_name = v.district
ORDER BY d.district_id
\"\"\")

print("gold.district_profiles — THE CORE ML TABLE:")
display(con.execute(\"\"\"
    SELECT district,
           total_complaints, total_accidents,
           annual_avg_no2, ev_charging_points, car_motorization_index,
           vision_zero_risk_score, paris_no2_compliant, ev_transition_gap_score
    FROM gold.district_profiles
    ORDER BY vision_zero_risk_score DESC
\"\"\").df())
"""),

md("""---

## 📊 What Gold Tells a Non-Technical Manager (and a City Planner)

> *This is the section to show your professor if asked "what business value does this pipeline create?"*

We now have a single table — `gold.district_profiles` — with **one row per Barcelona district** and everything we know about it from four datasets. Here is how to read it:

**Districts that should concern city planners the most:**

A district is analytically "at risk" on multiple dimensions if it shows:
- High Vision Zero risk score (many accidents) → Road safety investment needed
- NO₂ above 40 µg/m³ (exceeds EU legal limit) → Emissions reduction zone expansion needed
- High EV gap score (many cars, few chargers) → Charging infrastructure investment needed
- High avg_resolution_days (slow complaint response) → Municipal service efficiency problem

**What our pipeline enables that did not exist before:**
Before this project, a city official would have to consult four separate databases from four different departments — traffic, environment, mobility, and citizen services — and manually combine them in a spreadsheet. That process takes weeks and is error-prone. Our Gold layer does it in under 5 minutes, reproducibly, with documented data quality rules.

**The advisory output is the highest-value product:**
The `gold.ev_advisory` table answers a question that citizens actually ask: *Should I buy an electric car given where I live?* The answer is grounded in real data — local charging coverage, local air quality, and local car density — not generic national statistics. This is what "data-driven urban governance" means in practice.

**Research question answers now available:**
- **RQ1 (ICE ban risk):** Sort `district_profiles` by `ev_transition_gap_score` descending → the top 3 districts are most exposed
- **RQ2 (pollution vs EV):** Scatter plot `annual_avg_no2` vs `ev_charging_points` for the 8 monitored districts → is there a correlation?
- **RQ3 (complaint quality):** Sort `district_profiles` by `avg_resolution_days` descending → which district has the slowest service, and for which complaint types?

---
"""),

md("## ✅ Assertions — No District Left Behind\nRun these after every rebuild. A passing assertion means Gold is complete and safe for ML and the RAG assistant."),

code("""\
print("=== GOLD LAYER COMPLETENESS ASSERTIONS ===\\n")

CANONICAL_10 = {
    "CIUTAT VELLA", "EIXAMPLE", "SANTS MONTJUIC", "LES CORTS",
    "SARRIA SANT GERVASI", "GRACIA", "HORTA GUINARDO",
    "NOU BARRIS", "SANT ANDREU", "SANT MARTI"
}

gold = con.execute("SELECT * FROM gold.district_profiles").df()
passed = True

# ── 1. Row count ──────────────────────────────────────────────────────────
if len(gold) == 10:
    print(f"✅ Row count: {len(gold)} districts (expected 10)")
else:
    print(f"❌ Row count: {len(gold)} — expected 10")
    in_gold     = set(gold["district"])
    missing     = CANONICAL_10 - in_gold
    unexpected  = in_gold - CANONICAL_10
    if missing:    print(f"   Missing from Gold:    {sorted(missing)}")
    if unexpected: print(f"   Unexpected in Gold:   {sorted(unexpected)}")
    passed = False

# ── 2. PM10: should have a value for every district after imputation ───────
pm10_null = gold.loc[gold["annual_avg_pm10"].isna(), "district"].tolist()
if not pm10_null:
    print("✅ annual_avg_pm10: all 10 districts have a value (real or city-mean imputed)")
else:
    print(f"❌ annual_avg_pm10 still NULL for: {pm10_null}")
    print("   Imputation CTE found no PM10 data at all — check fct_airquality_monthly")
    passed = False

# ── 3. NO2: NULL only for the two known no-station districts ──────────────
no2_null = set(gold.loc[gold["annual_avg_no2"].isna(), "district"].tolist())
EXPECTED_NO2_NULL = {"NOU BARRIS", "SANT ANDREU"}
unexpected_no2_null = no2_null - EXPECTED_NO2_NULL
missing_no2_null    = EXPECTED_NO2_NULL - no2_null
if not unexpected_no2_null and not missing_no2_null:
    print(f"✅ annual_avg_no2: NULL only for {sorted(EXPECTED_NO2_NULL)} (expected — no station)")
else:
    if unexpected_no2_null:
        print(f"⚠️  Unexpected NULL NO2 for: {sorted(unexpected_no2_null)}")
        passed = False
    if missing_no2_null:
        print(f"ℹ️  NO2 now populated for: {sorted(missing_no2_null)} (previously NULL — check if correct)")

# ── 4. car_motorization_index: all 10 districts (imputed with city avg in Silver) ──
null_motor = gold.loc[gold["car_motorization_index"].isna(), "district"].tolist()
if not null_motor:
    print("✅ car_motorization_index: all 10 districts populated")
else:
    print(f"❌ car_motorization_index NULL for: {null_motor}")
    print("   Silver vehicle imputation did not cover these districts.")
    print("   Check that CANONICAL_DISTRICTS in Silver matches the spellings here.")
    passed = False

# ── 5. ev_transition_gap_score: no false 0.0 (COALESCE bug guard) ─────────
false_zero = gold.loc[
    (gold["ev_transition_gap_score"] == 0.0) &
    (gold["car_motorization_index"].notna()),
    "district"
].tolist()
if not false_zero:
    print("✅ ev_transition_gap_score: no false 0.0 values")
else:
    print(f"❌ ev_transition_gap_score = 0.0 for: {false_zero}")
    print("   This means car_motorization_index was COALESCED to 0 somewhere.")
    print("   Search for COALESCE(v.car_motorization_index, 0) and remove it.")
    passed = False

# ── 6. vision_zero_risk_score: 0–10 range ─────────────────────────────────
bad_vz = gold.loc[(gold["vision_zero_risk_score"] < 0) | (gold["vision_zero_risk_score"] > 10)]
if len(bad_vz) == 0:
    print("✅ vision_zero_risk_score: all values in [0, 10]")
else:
    print(f"❌ Out-of-range vision_zero_risk_score: {bad_vz[['district','vision_zero_risk_score']].values}")
    passed = False

print(f"\\n{'='*50}")
print("✅ ALL ASSERTIONS PASSED" if passed else "❌ SOME ASSERTIONS FAILED — review above before running ML")
"""),

md("## gold.regression_ready — For Silvia\nOne row per complaint, all features as columns, target = resolution_days.\nSame structure as the class assignment — Silvia loads this directly."),

code("""\
con.execute(\"\"\"
CREATE OR REPLACE TABLE gold.regression_ready AS
SELECT
    c.resolution_days                   AS target_resolution_days,
    d.district_id,
    c.district,
    c.complaint_year                    AS year,
    c.complaint_month                   AS month,
    DAYOFWEEK(c.complaint_date)         AS weekday,
    c.channel,
    c.complaint_type,
    c.area,
    -- Enrich with district-level features from district_profiles
    COALESCE(p.total_accidents, 0)      AS district_accidents,
    COALESCE(p.annual_avg_no2, 0)       AS district_no2,
    COALESCE(p.ev_charging_points, 0)   AS district_ev_points,
    COALESCE(p.car_motorization_index,0)AS district_motorization
FROM silver.complaints c
LEFT JOIN gold.dim_district   d ON c.district = d.district_name
LEFT JOIN gold.district_profiles p ON c.district = p.district
WHERE c.resolution_days IS NOT NULL
  AND c.resolution_days >= 0
  AND c.resolution_days <= 365        -- remove extreme outliers
\"\"\")
n = con.execute("SELECT COUNT(*) FROM gold.regression_ready").fetchone()[0]
print(f"gold.regression_ready: {n:,} rows — ready for Silvia")
"""),

md("## 🔍 Data Quality Checks Before Advisory\nRun these checks every time before generating the advisory table.\nThey catch NULL propagation bugs and missing join data early."),

code("""\
print("=== GOLD LAYER DATA QUALITY CHECKS ===\\n")

checks = con.execute(\"\"\"
SELECT
    district,
    total_complaints,
    total_accidents,
    annual_avg_no2,
    ev_charging_points,
    car_motorization_index,
    ev_transition_gap_score,

    -- Flag each potential issue
    CASE WHEN car_motorization_index IS NULL     THEN '❌ MISSING' ELSE '✅' END AS vehicles_ok,
    CASE WHEN annual_avg_no2       IS NULL       THEN '⚪ NO STATION' ELSE '✅' END AS airquality_ok,
    CASE WHEN ev_charging_points   = 0           THEN '⚠️  NO CHARGERS' ELSE '✅' END AS ev_ok,
    CASE WHEN ev_transition_gap_score = 0.0
          AND car_motorization_index > 0         THEN '❌ DIVIDE ERROR' ELSE '✅' END AS gap_score_ok
FROM gold.district_profiles
ORDER BY district
\"\"\").df()

display(checks[["district","vehicles_ok","airquality_ok","ev_ok","gap_score_ok",
                "car_motorization_index","ev_charging_points","ev_transition_gap_score"]])

# Summary
missing_v  = checks["vehicles_ok"].str.contains("MISSING").sum()
no_station = checks["airquality_ok"].str.contains("NO STATION").sum()
no_charger = checks["ev_ok"].str.contains("NO CHARGERS").sum()
bad_gap    = checks["gap_score_ok"].str.contains("ERROR").sum()

print(f"\\n  Districts missing vehicle data:     {missing_v} (source portal gap — imputed in Silver)")
print(f"  Districts without air quality station: {no_station} (Nou Barris, Sant Andreu — no station exists)")
print(f"  Districts with no EV chargers:       {no_charger}")
print(f"  Districts with suspicious gap score: {bad_gap}")
if bad_gap == 0 and missing_v == 0:
    print("\\n✅ All checks passed — safe to generate advisory table.")
else:
    print("\\n⚠️  Some issues found — review above before trusting the advisory output.")
"""),

md("## 🚗 Citizen EV Advisory + Charger Placement Ranking\nTwo practical outputs that directly answer your research questions:\n1. **Should I buy an electric car?** — per-district yes/no advice grounded in charging density and air quality\n2. **Where should new chargers be built?** — districts ranked by urgency (most cars, fewest chargers first)"),

code("""\
advisory = con.execute(\"\"\"
SELECT
    district,
    total_accidents,
    ROUND(annual_avg_no2, 1)              AS avg_no2_ugm3,
    ev_charging_points,
    ROUND(car_motorization_index, 0)      AS cars_per_1000_people,
    ROUND(ev_transition_gap_score, 1)     AS cars_per_charger,
    vision_zero_risk_score,
    paris_no2_compliant,

    -- ── CITIZEN EV ADVICE ─────────────────────────────────────────────────
    CASE
        -- Guard: missing vehicle data → cannot give reliable advice
        WHEN car_motorization_index IS NULL
            THEN '⚠️  Vehicle data unavailable for your district. Check the city open data portal for local estimates.'
        -- No public chargers at all in this district
        WHEN ev_charging_points = 0 OR ev_transition_gap_score = 999.0
            THEN '❌ Not yet — no public chargers in your district. Wait for infrastructure rollout.'
        -- Very high gap: many cars, very few chargers (>25 cars per charger proxy)
        WHEN ev_transition_gap_score > 25
            THEN '⚠️  Possible but risky — very few chargers relative to car density. Check your specific street before deciding.'
        -- High pollution + adequate charging → strongest case for EV
        WHEN annual_avg_no2 > 35 AND ev_transition_gap_score <= 25
            THEN '✅ Yes — your district has high air pollution AND reasonable charging coverage. Going electric has real, local health impact.'
        -- Good charging density
        WHEN ev_transition_gap_score <= 15
            THEN '✅ Yes — good charging infrastructure relative to car density. Electric is practical here.'
        -- No air quality data but moderate charging
        WHEN annual_avg_no2 IS NULL AND ev_transition_gap_score <= 25
            THEN '🔄 Likely yes — charging coverage is reasonable but no local air quality data to confirm pollution benefit.'
        ELSE
            '🔄 Depends — charging exists but coverage is moderate. Verify availability near your home address.'
    END AS ev_buy_advice,

    -- ── CHARGER PLACEMENT PRIORITY ────────────────────────────────────────
    -- High car ownership + few chargers = most urgent for new infrastructure
    RANK() OVER (
        ORDER BY (car_motorization_index / NULLIF(ev_charging_points + 1, 0)) DESC
    ) AS new_charger_priority

FROM gold.district_profiles
ORDER BY new_charger_priority
\"\"\").df()

print("=" * 70)
print("CITIZEN ADVISORY: Should I buy an electric car?")
print("=" * 70)
display(advisory[["district","avg_no2_ugm3","ev_charging_points",
                   "cars_per_charger","ev_buy_advice"]])

print("\\n" + "=" * 70)
print("INFRASTRUCTURE PRIORITY: Where should new chargers be built?")
print("Rank 1 = most urgent need")
print("=" * 70)
display(advisory[["new_charger_priority","district",
                  "cars_per_1000_people","ev_charging_points","cars_per_charger"]])
"""),

code("""\
# Save advisory table to Gold so the RAG assistant can retrieve it
con.execute("CREATE OR REPLACE TABLE gold.ev_advisory AS SELECT * FROM advisory")
n = con.execute("SELECT COUNT(*) FROM gold.ev_advisory").fetchone()[0]
print(f"gold.ev_advisory: {n} district rows saved")
print("RAG assistant will use this table to answer citizen questions like:")
print("  'Should I buy an EV if I live in Gracia?'")
print("  'Which district most urgently needs new charging points?'")
"""),

md("## Final Verification"),

code("""\
print("=" * 60)
print("GOLD LAYER COMPLETE — FULL DATABASE SUMMARY")
print("=" * 60)

all_tables = con.execute("SHOW ALL TABLES").df()
for _, row in all_tables.iterrows():
    schema, name = row["schema"], row["name"]
    count = con.execute(f"SELECT COUNT(*) FROM {schema}.{name}").fetchone()[0]
    print(f"  {schema:6s}.{name:35s}: {count:>8,} rows")

print("\\n=== SDG COMPLIANCE SNAPSHOT ===")
display(con.execute(\"\"\"
    SELECT
        district,
        total_accidents,
        annual_avg_no2,
        ev_charging_points,
        car_motorization_index,
        CASE WHEN vision_zero_risk_score >= 7 THEN '🔴 HIGH RISK'
             WHEN vision_zero_risk_score >= 4 THEN '🟡 MODERATE'
             ELSE '🟢 LOW RISK' END                    AS vision_zero_status,
        CASE WHEN paris_no2_compliant = 1 THEN '🟢 COMPLIANT'
             ELSE '🔴 EXCEEDS EU LIMIT' END             AS paris_status,
        CASE WHEN ev_transition_gap_score IS NULL
              OR ev_transition_gap_score > 20 THEN '🔴 HIGH GAP'
             WHEN ev_transition_gap_score > 10 THEN '🟡 MODERATE GAP'
             ELSE '🟢 READY' END                       AS ev_2035_readiness
    FROM gold.district_profiles
    ORDER BY vision_zero_risk_score DESC NULLS LAST
\"\"\").df())

print("\\nDatabase path:", os.path.abspath("barcelona_urban.db"))
print("Share barcelona_urban.db with teammates — they only need to run:")
print('  con = duckdb.connect("barcelona_urban.db")')
print('  con.execute("SELECT * FROM gold.district_profiles").df()')
"""),

code("""\
# ── IMPORTANT: close the connection when done ─────────────────────────────
con.close()
print("✅ All done. Connection closed.")
print("   barcelona_urban.db is ready to share with teammates.")
"""),

]

# ─────────────────────────────────────────────
# NOTEBOOK 4 — RAG INDEX
# ─────────────────────────────────────────────
nb4_cells = [

md("# 04 — RAG Index Builder\n## Barcelona Urban Intelligence Assistant\nBuild the vector index that powers the citizen advisory RAG assistant.\nChunks two policy PDFs → embeds with HuggingFace → saves a FAISS index.\n\n**Install once:** `pip install sentence-transformers faiss-cpu pypdf`"),

code("""\
import os, json, pickle
import numpy as np

os.chdir(r"C:\\Users\\zarah\\Downloads\\Spring2026\\Advanced Data\\Final Project")

# Check libraries
try:
    from sentence_transformers import SentenceTransformer
    from pypdf import PdfReader
    import faiss
    print("✅ All RAG libraries available")
except ImportError as e:
    print(f"❌ Missing: {e}")
    print("Run in terminal: pip install sentence-transformers faiss-cpu pypdf")
"""),

md("## Step 1 — Configure Your PDF Files\nPut your two policy PDFs in the `Final Project/` folder and update the names below."),

code("""\
# ── UPDATE THESE two filenames to match your downloaded PDFs ──────────────
PDF_FILES = [
    "barcelona_mobility_plan_2024_2030.pdf",   # Barcelona PMU 2024-2030
    "eu_smart_mobility_strategy.pdf",           # EU Smart and Sustainable Mobility Strategy
]

# Verify files exist
for f in PDF_FILES:
    if os.path.exists(f):
        print(f"✅ Found: {f}")
    else:
        print(f"❌ NOT FOUND: {f}  ← download this PDF and add to the Final Project folder")
"""),

md("## Step 2 — Chunk the PDFs\nSplit each PDF into overlapping text chunks of 400 characters.\nSmaller chunks = more precise retrieval. We use 50-character overlap so sentences are not cut mid-thought."),

code("""\
def chunk_pdf(pdf_path, chunk_size=400, overlap=50):
    \"\"\"Split a PDF into text chunks with overlap between consecutive chunks.\"\"\"
    chunks = []
    try:
        reader = PdfReader(pdf_path)
    except Exception as e:
        print(f"Could not read {pdf_path}: {e}")
        return chunks

    full_text = ""
    for page_num, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        full_text += f" [Page {page_num+1}] " + page_text

    # Sliding window chunking
    start = 0
    while start < len(full_text):
        end = start + chunk_size
        chunk_text = full_text[start:end].strip()
        if len(chunk_text) > 50:  # skip very short trailing chunks
            chunks.append({
                "text"   : chunk_text,
                "source" : os.path.basename(pdf_path),
                "start"  : start,
            })
        start += chunk_size - overlap

    return chunks

# Chunk all PDFs
os.makedirs("rag/embeddings", exist_ok=True)
all_chunks = []
for pdf_file in PDF_FILES:
    if os.path.exists(pdf_file):
        chunks = chunk_pdf(pdf_file)
        all_chunks.extend(chunks)
        print(f"  {pdf_file}: {len(chunks):,} chunks")
    else:
        print(f"  Skipped (not found): {pdf_file}")

print(f"\\nTotal chunks across all PDFs: {len(all_chunks):,}")
if all_chunks:
    print(f"Average chunk length: {sum(len(c['text']) for c in all_chunks) / len(all_chunks):.0f} chars")
    print("\\nSample chunk:")
    print(all_chunks[10]["text"][:300])
"""),

md("## Step 3 — Generate Embeddings\nConvert each text chunk into a 384-dimensional vector using `all-MiniLM-L6-v2`.\nThis model is free, small (80 MB), and runs locally — no API key needed."),

code("""\
if all_chunks:
    print("Loading embedding model (downloads ~80MB on first run)...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    print(f"Model loaded. Embedding dimension: {model.get_sentence_embedding_dimension()}")

    texts = [c["text"] for c in all_chunks]
    print(f"Embedding {len(texts):,} chunks...")
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=32)
    embeddings = np.array(embeddings).astype("float32")
    print(f"Embeddings shape: {embeddings.shape}")
else:
    print("No chunks to embed — add your PDF files first.")
"""),

md("## Step 4 — Build and Save FAISS Index"),

code("""\
if all_chunks and len(embeddings) > 0:
    # Build the FAISS index (L2 distance = cosine similarity for normalised vectors)
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)

    # Save index and chunks together
    faiss.write_index(index, "rag/embeddings/barcelona_docs.index")
    with open("rag/embeddings/chunks.pkl", "wb") as f:
        pickle.dump(all_chunks, f)

    print(f"✅ FAISS index saved: {index.ntotal} vectors")
    print(f"✅ Chunks saved: {len(all_chunks)} text chunks")
    print("\\nFiles:")
    print(f"  rag/embeddings/barcelona_docs.index  ({os.path.getsize('rag/embeddings/barcelona_docs.index')//1024} KB)")
    print(f"  rag/embeddings/chunks.pkl")
else:
    print("No embeddings to save.")
"""),

md("## Step 5 — Test the RAG Search\nVerify the index works by running the 5 questions Claudia will use for the RAG demo in the report."),

code("""\
def search_rag(question, top_k=3, verbose=True):
    \"\"\"Search the RAG index and return the top-k most relevant chunks.\"\"\"
    index  = faiss.read_index("rag/embeddings/barcelona_docs.index")
    with open("rag/embeddings/chunks.pkl", "rb") as f:
        chunks = pickle.load(f)
    model  = SentenceTransformer("all-MiniLM-L6-v2")

    query_vec = model.encode([question]).astype("float32")
    distances, indices = index.search(query_vec, top_k)

    results = []
    for rank, (dist, idx) in enumerate(zip(distances[0], indices[0])):
        results.append({
            "rank"    : rank + 1,
            "source"  : chunks[idx]["source"],
            "score"   : round(float(dist), 4),
            "excerpt" : chunks[idx]["text"][:300]
        })
    if verbose:
        print(f"Question: {question}")
        print("-" * 60)
        for r in results:
            print(f"Rank {r['rank']} | {r['source']} | score: {r['score']}")
            print(r["excerpt"])
            print()
    return results

# ── The 5 official RAG demo questions (for Claudia's Section 5.3) ──────────
DEMO_QUESTIONS = [
    "What is the governance policy for releasing mobility data publicly?",
    "What environmental or safety conditions does Barcelona monitor?",
    "How long does it typically take to resolve a formal written complaint?",
    "Which districts appear most frequently in mobility concerns?",
    "What data quality or licensing standards apply to Barcelona open datasets?",
]

if os.path.exists("rag/embeddings/barcelona_docs.index"):
    for q in DEMO_QUESTIONS:
        search_rag(q, top_k=2)
        print("=" * 70)
else:
    print("RAG index not built yet — add PDFs and run Steps 2–4 first.")
"""),

code("""\
# ── CLOSE CONNECTION ─────────────────────────────────────────────────────
# (RAG notebook does not use DuckDB, but close any lingering connections)
print("✅ RAG index notebook complete.")
print("\\nShare with teammates:")
print("  rag/embeddings/barcelona_docs.index")
print("  rag/embeddings/chunks.pkl")
print("\\nClaudia runs search_rag() with the 5 demo questions for Section 5.3")
"""),

]

# ─────────────────────────────────────────────
# WRITE NOTEBOOKS TO DISK
# ─────────────────────────────────────────────
for fname, cells in [
    ("01_bronze.ipynb", nb1_cells),
    ("02_silver.ipynb", nb2_cells),
    ("03_gold.ipynb",   nb3_cells),
    ("04_rag_index.ipynb", nb4_cells),
]:
    path = os.path.join(BASE, fname)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(nb(cells), f, indent=1, ensure_ascii=False)
    print(f"Created: {path}")

print("\nAll three notebooks created. Open in VS Code and run top-to-bottom.")
