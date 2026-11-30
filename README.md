# Where Ships Wait: port congestion analytics from AIS data
 
Team Shtrudel. Big Data final project (Track 1). We rebuild port visits of ships from
NOAA AIS positions in three U.S. port areas (Los Angeles / Long Beach, Houston, New York /
New Jersey), measure how long ships wait at anchor, compare the 2021 congestion crisis
with 2024, and predict the wait on arrival.
 
> This README currently describes the **ingestion layer (Bozhena Sai)**. The other team members add
> their sections: `visits/` (Yustyna Hayevska), `analysis/` (Anna Kryvulia), `ml_dashboard/` (Oksana Dziuba).
 
## Repository layout
 
| Folder | Content | Owner |
|---|---|---|
| `ingestion/` | Download, bronze, silver, code tables, zones | Bozhena Sai |
| `zones/` | Hand-drawn port polygons (GeoJSON) and how to draw them | Bozhena Sai |
| `jobs/` | Databricks Job definition (template) | Bozhena Sai |
| `tests/` | Local tests (pytest) | Bozhena Sai |
| `visits/` | Visit reconstruction and gold star schema | Yustyna Hayevska |
| `analysis/` | EDA, 2021 vs 2024, manual check | Anna Kryvulia |
| `ml_dashboard/` | Features, Spark ML, AI/BI dashboard | Oksana Dziuba |
 
## Data flow (ingestion)
 
```
NOAA daily files (csv.zst or zip)
   │  01_download_and_bronze   stream, keep only the three port areas, write Parquet,
   │                           then Auto Loader (each file loaded exactly once)
   ▼
Volume  /Volumes/<catalog>/bronze/raw_ais/raw/<year>/ais-YYYY-MM-DD.parquet
   ▼
bronze_ais              raw values as strings, canonical column names
   │  02_silver         types, UTC time, data-quality rules
   ▼
silver_ais              clean points            silver_ais_quarantine   rejected rows + reason
                                                silver_dq_report        counts per rule and run
   03_zones_and_dimensions  →  dim_zone, dim_vessel_type, dim_nav_status, dim_date
```
 
The `ingestion/` folder has only five files: `config.py` (names, ports, thresholds),
`pipeline.py` (all logic, tested locally) and three notebooks that call it.
 
Table names and columns are fixed in `ingestion/config.py` and in the team document. Other team members import names from `config.py`.
 
## How to run on Databricks
 
1. Add this repository as a Git folder (Repos) in the workspace.
2. Open notebook `ingestion/01_download_and_bronze`, set `catalog`, `start_date`, `end_date`.
   Start with **one month**, then run the whole period. Re-running is safe: finished days are skipped.
3. Run `02_silver` for the same dates.
4. Draw the port polygons (see `zones/README.md`), then run `03_zones_and_dimensions`.
5. For one-click runs use `jobs/ingestion_job.json`. The 2021 period uses the same notebooks with different dates.
Local development: `pip install -r requirements.txt`, then `pytest tests` (needs Java for Spark).
 
## Design decisions (ingestion)
 
- **Filter while downloading.** A daily file for all U.S. waters is 130-300 MB compressed. We stream
  it, cut to the port bounding boxes (`config.PORT_AREAS`) and store a small Parquet file. Only the
  three ports are processed, which keeps everything fast and cheap.
- **Bronze keeps raw strings.** Nothing is lost or cast at this layer. The NOAA format changed in
  2025 (names, coordinate order, nulls instead of sentinels), so column names are mapped to one
  canonical schema in `ais_schema.py`; the original format is recorded in `source_format`.
- **Bronze is not partitioned.** After the port filter the table is small; partitioning small Delta
  tables creates many tiny files.
- **Hard rules quarantine the row, soft rules null the value.** A row with a wrong ship ID, time,
  position or speed cannot be trusted and goes to `silver_ais_quarantine` with `reject_reason`.
  A wrong draft, length, width, course or heading only loses that value (flag in `dq_flags`).
- **Silver is rewritten by date range** (`replaceWhere`), so reruns do not create duplicates.
Rules and thresholds are in `ingestion/pipeline.py` (section 2) and `ingestion/config.py`.
 
## Known limitations
 
- Jump detection catches single spike points; a run of several consecutive bad points is not detected,
  and the first and last point of a ship's track cannot be tested.
- Port bounding boxes in `config.py` are starting values; check them against the anchorage map.
- Container ships and bulk carriers share AIS type codes 70-79 (cargo); only cargo vs tanker is separable
  from `vessel_type_code`.
- The NOAA download and the Databricks notebooks have not been run end to end yet: the logic is tested on
  synthetic files only (`tests/`).
## Data sources
 
- NOAA / BOEM MarineCadastre, AIS Vessel Traffic: <https://hub.marinecadastre.gov/pages/vesseltraffic>,
  documentation repo <https://github.com/ocm-marinecadastre/ais-vessel-traffic>
- Daily files 2024: `https://noaaocm.blob.core.windows.net/ais/csv2/csv2024/ais-YYYY-MM-DD.csv.zst`
- Daily files 2021: `https://coast.noaa.gov/htdata/CMSP/AISDataHandler/2021/AIS_2021_MM_DD.zip`
- Data dictionary: <https://coast.noaa.gov/data/marinecadastre/ais/data-dictionary.pdf>
- Anchorage Areas: <https://marinecadastre.gov/downloads/data/mc/Anchorage.zip>
 