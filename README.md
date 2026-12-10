# Where Ships Wait: port congestion analytics from AIS data
 
Team Shtrudel. Big Data final project (Track 1). We rebuild port visits of ships from
NOAA AIS positions in three U.S. port areas (Los Angeles / Long Beach, Houston, New York /
New Jersey), measure how long ships wait before berthing, compare the 2021 congestion crisis
with 2024, and predict the wait on arrival.

## Repository layout
 
| Folder | Content | Owner |
|---|---|---|
| `ingestion/` | Download, bronze, silver, code tables, zones | Bozhena Sai |
| `zones/` | Port polygons derived from AIS (GeoJSON) and how they are built | Bozhena Sai |
| `jobs/` | Databricks Job definition | Bozhena Sai |
| `visits/` | Visit reconstruction and gold star schema | Anna Kryvulia |
| `analysis/` | Wait-time analysis, 2021 vs 2024, reliability check of visits, report, slides | Yustyna Hayevska |
| `docs/` | Technical architecture (data flow, design decisions, how to run) | Role C |
| `ml_dashboard/` | Features, Spark ML, AI/BI dashboard | Oksana Dziuba |
 
## Data flow (ingestion)
 
```
NOAA daily files (csv.zst)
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
   │  03_zones_and_dimensions   NOAA anchorages + port polygons derived from silver_ais
   ▼
dim_zone, dim_vessel_type, dim_nav_status, dim_date
```
 
The `ingestion/` folder has five files: `config.py` (names, ports, thresholds),
`pipeline.py` (all logic) and three notebooks that call it.
 
Table names and columns are fixed in `ingestion/config.py` and in the team document. Other team
members import names from `config.py`.
 
## How to run on Databricks
 
1. Add this repository as a Git folder (Repos) in the workspace.
2. Open notebook `ingestion/01_download_and_bronze`, set `catalog`, `start_date`, `end_date`.
   Start with **one month**, then run the whole period. Re-running is safe: finished days are skipped.
   On Databricks Free Edition keep `workers` at 3 or less, otherwise the notebook runs out of memory.
3. Run `02_silver` for the same dates, at most one quarter per run.
4. Run `03_zones_and_dimensions`: it builds the anchorages and derives the port polygons from AIS.
5. The full pipeline runs as one Databricks Job, `where-ships-wait-ingestion` (16 tasks), for 2021 and
   2024: download, silver per quarter, zones, then visits and the model. Re-running it is safe.
 
## Data in the tables
 
| Period | Days | Clean points in `silver_ais` | Rejected by quality rules |
|---|---|---|---|
| 2021 | 365 | 345,200,691 | 0.03-0.05% per quarter |
| 2024 | 366 | 392,200,002 | 0.05-0.15% per quarter |
 
`dim_zone` holds 62 official anchorages and 29 port polygons (LA_LB 3, HOU 14, NYNJ 12).
 
## Design decisions (ingestion)
 
- **Filter while downloading.** A daily file for all U.S. waters is 130-300 MB compressed. We stream
  it, cut to the port bounding boxes (`config.PORT_AREAS`) and store a small Parquet file. Only the
  three ports are processed, which keeps everything fast and cheap.
- **Bronze keeps raw strings.** Nothing is lost or cast at this layer. NOAA has used two file formats
  (different column names, coordinate order and nulls instead of sentinels), so column names are mapped
  to one canonical schema in `config.py`; the original format is recorded in `source_format`.
- **Bronze is not partitioned.** After the port filter the table is small; partitioning small Delta
  tables creates many tiny files.
- **Hard rules quarantine the row, soft rules null the value.** A row with a wrong ship ID, time,
  position or speed cannot be trusted and goes to `silver_ais_quarantine` with `reject_reason`.
  A wrong draft, length, width, course or heading only loses that value (flag in `dq_flags`).
- **Silver is rewritten by date range** (`replaceWhere`), so reruns do not create duplicates.
- **Port polygons come from the data.** No official dataset has port or berth areas. We take points
  of cargo ships and tankers that report "moored" and do not move, keep ~500 m grid cells where at
  least 5 different ships lay moored, merge them into polygons and cut out the official anchorages.
  Places where ships lie moored but which are not berths are excluded in `config.PORT_POLYGON_EXCLUDE`.
 
Rules and thresholds are in `ingestion/pipeline.py` (section 2) and `ingestion/config.py`.
 
## Known limitations
 
- Jump detection catches single spike points; a run of several consecutive bad points is not detected.
  The first and last point of a ship's track cannot be tested, and because silver was built per
  quarter this also applies at each quarter boundary (a few points per ship).
- Draft is filled in only about 48% of AIS rows, so draft-based analysis covers a subset of visits.
- Port polygons are derived from AIS (places where cargo ships and tankers lie moored), not drawn by
  hand, and their names (`HOU port 7`) are generic. The Houston area also includes Texas City,
  Galveston and Freeport.
- Container ships and bulk carriers share AIS type codes 70-79 (cargo); only cargo vs tanker is
  separable from `vessel_type_code`.
 
## Analysis

`analysis/` answers three questions from `ships.gold.fct_port_visit` (33,962 visits, 2021 and 2024):
**Q1** how long do ships wait before berthing (at anchor or at sea outside the zones) and how does the queue behave; **Q2** what is waiting associated with
(port, vessel type, length, month, weekday, hour); **Q3** is the same calendar period different in 2021 and 2024.
Rules used everywhere: `is_partial` visits are excluded, the headline uses all visits, `max_gap_hours <= 6` is the
robustness check, results are *associations*, not causes. Every table says whether it covers all visits or only
visits that waited (`wait_hours > 0`).

| Output | File |
|---|---|
| Report (2-5 pages) | `analysis/Analysis_report.md` |
| Detailed results with tables and limitations | `analysis/results_Q1.md`, `analysis/results_Q2_Q3.md` |
| Slides for the presentation (5 slides with speaker notes) | `analysis/slides_role_C.pptx` |
| Tables and figures | `analysis/tables/`, `analysis/figures/` |
| List of problems found in visits, for the visit builder | `analysis/tables/errors_for_role_B.csv` |

### Reproduce the analysis

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABRICKS_HOST=...  DATABRICKS_HTTP_PATH=...  DATABRICKS_TOKEN=...   # only for steps 01 and 09
cd analysis
python 01_export_data.py            # SELECT-only export of fct_port_visit, fct_port_visit_before_review and dim_vessel to analysis/data/ (git-ignored)
python 02_q1_wait_distribution.py   # Q1 tables and figures
python 03_q1_queue_dynamics.py      # Q1 queue per day
python 04_write_results_q1.py       # results_Q1.md
python 05_q3_same_months.py         # Q3
python 06_q2_associations.py        # Q2
python 07_draft_berth.py            # draft and berth time (supplementary)
python 08_manual_check_sample.py    # stratified sample of 45 visits (fixed seed), drawn from the table before the fixes
python 09_manual_check_review.py    # 30 visits: SELECT points and zones, maps, automatic checks (use --no-fetch with the cache)
python 11_second_review_facts.py    # second look at the 10 most doubtful visits (facts from the cached points)
python 10_manual_check_compile.py   # results, summary, errors for Role B, section in results_Q2_Q3.md
python 13_before_after.py           # old vs new visit table, the 30 reviewed visits, Role B's answers
python 12_make_slides.py             # analysis/slides_role_C.pptx (5 slides with speaker notes)
```

The token is read from the environment only and is never written to a file. All database access is `SELECT` only.
The shared rules (filters, variants, statistics, colours) are in `analysis/common.py`.
### Reliability check of visits

Reliability check: 30 visits sampled from the earlier version of the visit table were reviewed on maps with automatic checks: 12 correct, 11 roughly correct and 7 errors in that version (the sample over-represents rare visit types, so the shares describe these 30 visits only); the check led Role B to count waiting at sea and to remove vessels under 50 m, so all numbers here come from the rebuilt table, in which split calls (flagged, not merged) and the comparability of draft between the years remain open.

Before and after (non-partial visits, share that waited / median wait of those): LA_LB 2021 32% / 69.9 h → 54% / 88.0 h, NYNJ 2021 10% / 14.0 h → 29% / 24.7 h, HOU 67% / 38.5 h → 71% / 38.9 h. Of the 14 problems sent to Role B, 10 are resolved, 1 is partly resolved and 3 are open. Details: `analysis/results_Q2_Q3.md` (section 'Before and after the reliability check'), `analysis/tables/before_after_*.csv`. The file names `08_manual_check_sample.py`, `09_manual_check_review.py`, `10_manual_check_compile.py` and `tables/manual_check_*.csv` keep their original names.

## Use of AI

We used an AI assistant in a consulting role during this project. We used it to discuss design options, to clarify concepts and the behavior of tools such as Spark, Delta tables and Databricks, and to get feedback on our approach, for example how to structure the analysis and how to word the limitations of our results.

## Data sources
 
- NOAA / BOEM MarineCadastre, AIS Vessel Traffic: <https://hub.marinecadastre.gov/pages/vesseltraffic>,
  documentation repo <https://github.com/ocm-marinecadastre/ais-vessel-traffic>
- Daily files (2021 and 2024): `https://noaaocm.blob.core.windows.net/ais/csv2/csv<year>/ais-YYYY-MM-DD.csv.zst`
- Data dictionary: <https://coast.noaa.gov/data/marinecadastre/ais/data-dictionary.pdf>
- Anchorage Areas: <https://marinecadastre.gov/downloads/data/mc/Anchorage.zip>
 
