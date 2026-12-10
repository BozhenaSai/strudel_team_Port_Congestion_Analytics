# Technical architecture: Where Ships Wait

The sections about `ingestion/` and `visits/` follow the code and `visits/ALGORITHM.md`.

## 1. Purpose

The system rebuilds port visits of cargo ships and tankers from public NOAA AIS positions (Los Angeles / Long Beach,
Houston, New York / New Jersey; 2021 and 2024), measures how long ships wait (at anchor or at sea outside the zones) before berthing, and makes
the result available for analysis, a prediction model and a dashboard. AIS gives one position about every three
minutes per ship; arrival, waiting and berthing are not recorded, they are reconstructed.

## 2. Data flow

```mermaid
flowchart LR
    NOAA["NOAA daily AIS files<br/>csv.zst (2024) / zip (2021)"] -->|"stream, keep 3 port boxes"| VOL["Volume<br/>raw Parquet per day"]
    VOL -->|"Auto Loader<br/>availableNow, checkpoint"| BRZ[("bronze_ais<br/>raw strings")]
    BRZ -->|"types, UTC, quality rules<br/>replaceWhere by date"| SIL[("silver_ais<br/>clean points")]
    BRZ -.-> QUA[("silver_ais_quarantine<br/>silver_dq_report")]
    ZON["zones/ polygons<br/>+ NOAA anchorages"] --> DZ[("gold.dim_zone<br/>91 zones")]
    SIL -->|"cargo and tanker only<br/>H3 join + st_contains"| ZP[("silver_ais_zoned<br/>zone_id per point")]
    DZ --> ZP
    ZP -->|"states, stops, visits<br/>window functions"| FCT[("gold.fct_port_visit<br/>33,962 visits")]
    SIL -->|"SCD Type 2<br/>MERGE per month"| DV[("gold.dim_vessel<br/>42,224 versions")]
    FCT --> AN["analysis/<br/>SQL connector, SELECT only<br/>report, slides"]
    DV --> AN
    FCT --> ML["ml_dashboard/<br/>features, Spark ML, dashboard"]
    DV --> ML
```

| Layer | Table | Grain and key | Written by |
|---|---|---|---|
| bronze | `bronze_ais` | one raw AIS message, all values as strings | `ingestion/01_download_and_bronze` |
| silver | `silver_ais`, `silver_ais_quarantine`, `silver_dq_report` | clean point; rejected rows with reason; counts per rule | `ingestion/02_silver` |
| gold (dimensions) | `dim_zone`, `dim_vessel_type`, `dim_nav_status`, `dim_date` | 62 anchorages + 29 port polygons | `ingestion/03_zones_and_dimensions` |
| silver | `silver_ais_zoned` | point with `zone_id`, `zone_type` (about 99 M rows) | `visits/04_zone_points` |
| gold | `fct_port_visit` | one row per visit, key `visit_id` (33,962 visits; vessels under 50 m excluded); the table before the reliability fixes is kept as `fct_port_visit_before_review` (35,332 visits) | `visits/05_port_visits` |
| gold | `dim_vessel` | one row per version of a ship (9,387 ships) | `visits/06_dim_vessel` |

All tables live in Unity Catalog `ships` (schemas `bronze`, `silver`, `gold`); names are defined in
`ingestion/config.py`.

## 3. How a visit is reconstructed (short)

A point is `anchor` (in an anchorage, speed at most 1 kn), `berth` (in a port polygon, at most 1 kn), `outside` (at most 1 kn, in no zone and away from the harbour: waiting at sea) or `move`.
Consecutive points of the same state form runs; stationary runs closer than 120 minutes are merged; waiting stops (anchor or outside)
shorter than 60 minutes and berth stops shorter than 120 minutes are dropped. Vessels shorter than 50 m are removed. Stops are chained into a visit (a new
visit after a gap of more than 12 hours or when an anchor stop follows a berth stop); a visit needs at least one
berth stop. `wait_hours = berth_ts - arrival_ts` (it runs to the berth, so it includes the trip from the waiting place to the berth). Extra columns split it: `wait_anchorage_hours`, `wait_outside_hours`, `n_outside_stops`, `waiting_area` (`none`/`anchorage`/`outside`/`both`) and `hours_since_prev_visit` (flags possible split calls; neighbouring visits are not merged). Thresholds and the full algorithm are in `visits/ALGORITHM.md`
and `visits/visit_sql.py`. Points are matched to zones with H3 cells (resolution 9) and an exact `st_contains` test
only on candidates, which avoids a cross join of tens of millions of points with the polygons.

## 4. Design decisions

**Why Delta tables.** All layers are Delta tables in Unity Catalog. The code uses three Delta features:
(1) `replaceWhere` / `REPLACE WHERE` on a date range, so re-running a month rewrites it instead of duplicating rows
(silver, zoned points, visits); (2) `MERGE` for the SCD Type 2 dimension; (3) liquid clustering (`CLUSTER BY`)
on the columns used for filtering (`port_area` with `event_date` or `arrival_date`, `mmsi`) instead of partitioning,
because the tables are not large enough for partitions to pay off. Delta also gives ACID writes, so a failed run does
not leave half-written tables.

**Why Auto Loader for bronze.** Daily files arrive over a long period and must each be loaded exactly once.
Auto Loader keeps a checkpoint of the files already processed (`cloudFiles`, `checkpointLocation`) and runs as a
batch with `availableNow`, so the same notebook is used for one month and for the whole period, and a re-run skips
finished days. `cloudFiles.schemaEvolutionMode = addNewColumns` accepts new columns; this matters because NOAA
changed its file format in 2025 (README, design decisions).

**Why a medallion layout.** Bronze keeps raw values so that nothing is lost; silver applies typing and data-quality
rules (hard rules quarantine a row, soft rules null a value); gold holds what analysis and models need (visits,
dimensions). Each layer can be rebuilt from the previous one.

**Why SCD Type 2 for `dim_vessel`.** A ship's attributes change over time, and the one that matters most is
**draft**: a change of draft between arrival and departure means the ship was loaded or unloaded. A table that only
keeps the latest value would give every visit the same draft. SCD Type 2 keeps one row per version (`valid_from`,
`valid_to`, `is_current`), so a visit can be joined to the version valid at its time. AIS static data is noisy
(missing values, ships alternating between two drafts), so values are reduced to the most common one per 6-hour
bucket and a new value counts only after two buckets in a row. Months are merged in time order with one `MERGE` each.

**Why SQL for the visit logic.** Window functions (`lag`, running `sum`) over ships ordered by time express states,
runs and stops without a per-point Python function, so the work stays inside Spark.

## 5. How to run

1. Add the repository as a Git folder (Repos) in the Databricks workspace; use a serverless or a small cluster.
2. **Ingestion and visits notebooks** (parameters are widgets; defaults in the notebooks): `01_download_and_bronze`
   (`catalog`, `start_date`, `end_date`, `workers`), `02_silver` (same dates), `03_zones_and_dimensions`
   (`repo_root`, dates, `require_ports`), then `visits/04_zone_points`, `visits/05_port_visits`,
   `visits/06_dim_vessel` (`full_refresh = yes` for the first load, so 2021 is loaded before 2024).
   Start with one month; re-running is safe. Role B reports that the full run of the three visit notebooks for 2021
   and 2024 took about 10 minutes on serverless.
3. **Job.** `jobs/ingestion_job.json` is a template of the job `where-ships-wait-ingestion` with the tasks
   `download_and_bronze` -> `silver` -> `zones_and_dimensions`. Replace `<you>`, `spark_version` and `node_type_id`,
   and create it in the Jobs UI. Role B's notes place the visit notebooks `visits/04`–`06` after `zones_and_dimensions` in the workspace job.
4. **Analysis (read only).** From `analysis/`: set `DATABRICKS_HOST`, `DATABRICKS_HTTP_PATH`, `DATABRICKS_TOKEN` in the
   environment, run `01_export_data.py` once (SELECT only), then the other scripts as listed in the README.
   Credentials are never written to files.

## 6. Notes for the model and the dashboard

The prediction moment is `arrival_ts`. Columns that are only known later must not be features: `berth_ts`,
`departure_ts`, `berth_hours`, `draft_after`, `n_berth_stops`, `berth_zone_id`, `has_gaps`, `max_gap_hours`
(Role B's notes). Queue features must use only visits with an earlier `arrival_ts`. The reliability check of the visits (`analysis/results_Q2_Q3.md`) led to counting waits at sea and removing vessels under 50 m; the model and the dashboard must use the rebuilt table. A wait is `wait_hours > 0`, not "has an anchorage zone" (`anchorage_zone_id` is empty for waits at sea only).

## 7. Known limitations

- Times are GPS estimates; there are no official timestamps to validate against.
- In late 2021 the Los Angeles queue moved far offshore, so 2021 waits in LA_LB are underestimated (Role B).
- Waiting at sea is counted only within about 30 nm of each port, and waiting inside the harbour but outside an official
  anchorage is not counted (`visits/ALGORITHM.md`).
- Possible split calls (a ship leaves a berth and waits again a few hours later) are flagged by `hours_since_prev_visit`, not merged.
- Draft is not comparable between 2021 and 2024: in the raw NOAA data a ship reports one draft per month in 75% of cases in 2021 and 24% in 2024 (Role B).
- Cargo and tanker only; container ships and bulk carriers cannot be separated.
