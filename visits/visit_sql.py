"""SQL templates for the visit pipeline: zoned points, port visits and dim_vessel (SCD Type 2).

Everything is plain Spark SQL (window functions, H3 and ST functions), no Python UDFs.
The notebooks fill the parameters from widgets and run the statements with ``spark.sql``.
All thresholds are parameters; we tuned the defaults on March 2024 data.

Tables written here:
    <catalog>.silver.silver_ais_zoned   silver_ais points of cargo/tanker ships + zone_id, zone_type
    <catalog>.gold.fct_port_visit       one row per reconstructed port visit
    <catalog>.gold.dim_vessel           vessel history, SCD Type 2
"""
from __future__ import annotations

DEFAULTS = {
    "catalog": "ships",
    # silver_ais_zoned
    "h3_res": 9,                  # H3 resolution for the candidate join (cell ~0.1 km2)
    "min_type_code": 70,          # AIS type codes 70-79 cargo, 80-89 tanker
    "max_type_code": 89,
    # fct_port_visit
    "visit_table": "fct_port_visit",  # target table; a different name builds a test copy next to it
    "stop_sog_kn": 1.0,           # at or below this speed the ship is "not moving"
    "merge_gap_minutes": 120,     # two stops of the same kind closer than this are one stop (GPS flicker)
    "min_anchor_minutes": 60,     # shorter waiting stops (anchorage or outside zones) are ignored
    "min_berth_minutes": 120,     # shorter port stops are not a berth call
    "min_length_m": 50,           # shorter "cargo/tanker" ships are harbour craft and bunker barges
    "harbour_buffer_deg": 0.02,   # slow points within ~2 km of the berths' convex hull are not "waiting at sea"
    "split_gap_hours": 6,         # silence longer than this always breaks a stop
    "link_gap_hours": 12,         # stops further apart than this belong to different visits
    "max_gap_minutes": 60,        # a silence longer than this inside a visit sets has_gaps
    "context_days": 30,           # extra days read before/after the range so visits are complete
    # dim_vessel
    "version_bucket_hours": 6,    # attributes are reduced to the most common value per bucket
    "min_version_buckets": 2,     # a new value must hold this many buckets in a row to become a version
}


def params(**overrides) -> dict:
    p = dict(DEFAULTS)
    p.update({k: v for k, v in overrides.items() if v is not None and v != ""})
    return p


# ---------------------------------------------------------------------------
# 1. silver_ais_zoned
# ---------------------------------------------------------------------------

CREATE_ZONED = """
CREATE TABLE IF NOT EXISTS {catalog}.silver.silver_ais_zoned (
  mmsi STRING, event_ts TIMESTAMP, event_date DATE, lat DOUBLE, lon DOUBLE,
  sog DOUBLE, cog DOUBLE, heading INT, vessel_name STRING, imo STRING, call_sign STRING,
  vessel_type_code INT, status_code INT, length DOUBLE, width DOUBLE, draft DOUBLE,
  cargo INT, transceiver STRING, port_area STRING, source_day STRING, dq_flags ARRAY<STRING>,
  zone_id STRING COMMENT 'zone from gold.dim_zone, NULL outside all zones',
  zone_type STRING COMMENT 'anchorage / port / berth, NULL outside all zones'
)
CLUSTER BY (port_area, event_date)
COMMENT 'silver_ais points of cargo and tanker ships with the zone they are in'
"""

# Candidate pairs come from an equi-join on the H3 cell (zone polygons are
# covered with h3_coverash3, so no point inside a zone is missed); the exact
# point-in-polygon test then runs only on those candidates. Where zones
# overlap (some official anchorages in LA_LB are nested), the lowest priority
# number wins (berth 1, port 2, anchorage 3), then the smallest zone_id.
INSERT_ZONED = """
INSERT INTO {catalog}.silver.silver_ais_zoned
REPLACE WHERE event_date BETWEEN DATE'{start_date}' AND DATE'{end_date}'
SELECT * FROM (
  WITH zones AS (
    SELECT zone_id, zone_type, port_area, priority,
           st_geomfromwkt(geometry_wkt) AS geom,
           explode(h3_coverash3(geometry_wkt, {h3_res})) AS cell
    FROM {catalog}.gold.dim_zone
  ),
  pts AS (
    SELECT *, h3_longlatash3(lon, lat, {h3_res}) AS cell
    FROM {catalog}.silver.silver_ais
    WHERE event_date BETWEEN DATE'{start_date}' AND DATE'{end_date}'
      AND vessel_type_code BETWEEN {min_type_code} AND {max_type_code}
  ),
  hits AS (
    SELECT p.mmsi, p.event_ts,
           min(struct(z.priority, z.zone_id, z.zone_type)) AS best
    FROM pts p
    JOIN zones z ON p.cell = z.cell AND p.port_area = z.port_area
    WHERE st_contains(z.geom, st_point(p.lon, p.lat))
    GROUP BY p.mmsi, p.event_ts
  )
  SELECT p.* EXCEPT (cell), h.best.zone_id AS zone_id, h.best.zone_type AS zone_type
  FROM pts p
  LEFT JOIN hits h ON p.mmsi = h.mmsi AND p.event_ts = h.event_ts
)
"""

# ---------------------------------------------------------------------------
# 2. fct_port_visit
# ---------------------------------------------------------------------------

CREATE_VISITS = """
CREATE TABLE IF NOT EXISTS {catalog}.gold.{visit_table} (
  visit_id STRING COMMENT 'port_area-mmsi-arrival time (yyyyMMddHHmm, UTC)',
  mmsi STRING,
  port_area STRING,
  anchorage_zone_id STRING COMMENT 'official anchorage where the ship waited longest; NULL if it did not wait in one',
  berth_zone_id STRING COMMENT 'port polygon where the ship stayed longest',
  arrival_ts TIMESTAMP COMMENT 'start of the first stop of the visit (waiting stop, or berth if it did not wait), UTC',
  berth_ts TIMESTAMP COMMENT 'start of the first berth stop, UTC',
  departure_ts TIMESTAMP COMMENT 'end of the last berth stop, UTC',
  wait_hours DOUBLE COMMENT 'berth_ts - arrival_ts, includes the trip to the berth; 0 when the ship did not wait',
  berth_hours DOUBLE COMMENT 'total time of the berth stops',
  draft_before DOUBLE COMMENT 'first reported draft from 6 h before arrival to berth_ts',
  draft_after DOUBLE COMMENT 'last reported draft from berth_ts to 6 h after departure',
  vessel_type STRING COMMENT 'vessel_group from dim_vessel_type (Cargo, Tanker)',
  vessel_type_code INT,
  vessel_name STRING,
  imo STRING,
  length DOUBLE,
  width DOUBLE,
  has_gaps BOOLEAN COMMENT 'a silence longer than max_gap_minutes between arrival and departure',
  max_gap_hours DOUBLE COMMENT 'longest silence between arrival and departure',
  n_anchor_stops INT COMMENT 'waiting stops in an official anchorage',
  n_berth_stops INT,
  is_partial BOOLEAN COMMENT 'visit touches the start or the end of the loaded data, so times may be cut',
  arrival_date DATE COMMENT 'date of arrival_ts, used to rewrite a date range',
  wait_anchorage_hours DOUBLE COMMENT 'time stopped in official anchorages before the berth',
  wait_outside_hours DOUBLE COMMENT 'time stopped outside every zone before the berth (waiting at sea)',
  n_outside_stops INT COMMENT 'waiting stops outside every zone',
  waiting_area STRING COMMENT 'none, anchorage, outside or both',
  hours_since_prev_visit DOUBLE COMMENT 'arrival_ts minus the departure of the same ship''s previous visit in this port'
)
CLUSTER BY (port_area, arrival_date)
COMMENT 'one row per reconstructed port visit'
"""

# Steps (all per ship, ordered by time):
#   1. point state when slow: anchor (in an anchorage), berth (in a port zone) or outside
#      (in no zone and away from the harbour: ships also wait at sea, especially LA/LB in 2021).
#      Inside the harbour (convex hull of the port polygons + harbour_buffer_deg) a slow ship
#      outside every zone is more likely at a berth we didn't draw, so it counts as move.
#   2. runs: consecutive points with the same state and zone (a long silence also cuts a run)
#   3. stops: stationary runs; same-kind runs closer than merge_gap are merged
#      (handles GPS flicker across zone borders and short speed spikes)
#   4. short stops are dropped (min_anchor_minutes for waiting stops, min_berth_minutes)
#   5. visits: a new visit starts after a gap > link_gap or when a waiting stop follows a
#      berth stop; a visit must have at least one berth stop (ships passing by are not visits)
#   6. measures: times, waits (split into anchorage / outside), drafts, gaps
#   7. ships shorter than min_length_m are dropped (unknown length is kept)
INSERT_VISITS = """
INSERT INTO {catalog}.gold.{visit_table}
REPLACE WHERE arrival_date BETWEEN DATE'{start_date}' AND DATE'{end_date}'
SELECT * FROM (
  WITH harbour AS (
    SELECT port_area,
           st_buffer(st_convexhull(st_union_agg(st_geomfromwkt(geometry_wkt))), {harbour_buffer_deg}) AS geom
    FROM {catalog}.gold.dim_zone
    WHERE zone_type IN ('port', 'berth')
    GROUP BY port_area
  ),
  pts AS (
    SELECT p.mmsi, p.port_area, p.event_ts, p.sog, p.draft, p.zone_id,
           CASE WHEN p.zone_type = 'anchorage' AND p.sog <= {stop_sog_kn} THEN 'anchor'
                WHEN p.zone_type IN ('port', 'berth') AND p.sog <= {stop_sog_kn} THEN 'berth'
                WHEN p.zone_id IS NULL AND p.sog <= {stop_sog_kn}
                     AND NOT coalesce(st_contains(h.geom, st_point(p.lon, p.lat)), false) THEN 'outside'
                ELSE 'move' END AS state,
           (unix_timestamp(p.event_ts)
             - unix_timestamp(lag(p.event_ts) OVER (PARTITION BY p.mmsi, p.port_area ORDER BY p.event_ts))) / 60.0 AS gap_min
    FROM {catalog}.silver.silver_ais_zoned p
    LEFT JOIN harbour h ON h.port_area = p.port_area
    WHERE p.event_date BETWEEN date_sub(DATE'{start_date}', {context_days}) AND date_add(DATE'{end_date}', {context_days})
  ),
  bounds AS (
    SELECT port_area, min(event_ts) AS data_start, max(event_ts) AS data_end FROM pts GROUP BY port_area
  ),
  flagged AS (
    SELECT *,
           CASE WHEN gap_min IS NULL OR gap_min > {split_gap_hours} * 60
                  OR state <> lag(state) OVER w
                  OR coalesce(zone_id, '') <> coalesce(lag(zone_id) OVER w, '') THEN 1 ELSE 0 END AS new_run
    FROM pts
    WINDOW w AS (PARTITION BY mmsi, port_area ORDER BY event_ts)
  ),
  runs AS (
    SELECT mmsi, port_area, state, zone_id, run_id,
           min(event_ts) AS start_ts, max(event_ts) AS end_ts
    FROM (SELECT *, sum(new_run) OVER (PARTITION BY mmsi, port_area ORDER BY event_ts) AS run_id FROM flagged)
    WHERE state <> 'move'
    GROUP BY mmsi, port_area, state, zone_id, run_id
  ),
  runs_marked AS (
    SELECT *,
           CASE WHEN state <> lag(state) OVER w
                  OR unix_timestamp(start_ts) - unix_timestamp(lag(end_ts) OVER w) > {merge_gap_minutes} * 60
                  OR lag(state) OVER w IS NULL THEN 1 ELSE 0 END AS new_stop
    FROM runs
    WINDOW w AS (PARTITION BY mmsi, port_area ORDER BY start_ts)
  ),
  stops AS (
    SELECT mmsi, port_area, state,
           min(start_ts) AS start_ts, max(end_ts) AS end_ts,
           max_by(zone_id, unix_timestamp(end_ts) - unix_timestamp(start_ts)) AS zone_id
    FROM (SELECT *, sum(new_stop) OVER (PARTITION BY mmsi, port_area ORDER BY start_ts) AS stop_id FROM runs_marked)
    GROUP BY mmsi, port_area, state, stop_id
  ),
  stops_kept AS (
    SELECT *, (unix_timestamp(end_ts) - unix_timestamp(start_ts)) / 3600.0 AS hours
    FROM stops
    WHERE (state IN ('anchor', 'outside') AND unix_timestamp(end_ts) - unix_timestamp(start_ts) >= {min_anchor_minutes} * 60)
       OR (state = 'berth'  AND unix_timestamp(end_ts) - unix_timestamp(start_ts) >= {min_berth_minutes} * 60)
  ),
  chained AS (
    SELECT *,
           CASE WHEN lag(state) OVER w IS NULL
                  OR (lag(state) OVER w = 'berth' AND state IN ('anchor', 'outside'))
                  OR unix_timestamp(start_ts) - unix_timestamp(lag(end_ts) OVER w) > {link_gap_hours} * 3600
                THEN 1 ELSE 0 END AS new_visit
    FROM stops_kept
    WINDOW w AS (PARTITION BY mmsi, port_area ORDER BY start_ts)
  ),
  visits AS (
    SELECT mmsi, port_area,
           min(start_ts) AS arrival_ts,
           min(CASE WHEN state = 'berth' THEN start_ts END) AS berth_ts,
           max(CASE WHEN state = 'berth' THEN end_ts END) AS departure_ts,
           sum(CASE WHEN state = 'berth' THEN hours END) AS berth_hours,
           max_by(CASE WHEN state = 'anchor' THEN zone_id END, CASE WHEN state = 'anchor' THEN hours END) AS anchorage_zone_id,
           max_by(CASE WHEN state = 'berth' THEN zone_id END, CASE WHEN state = 'berth' THEN hours END) AS berth_zone_id,
           CAST(count_if(state = 'anchor') AS INT) AS n_anchor_stops,
           CAST(count_if(state = 'berth') AS INT) AS n_berth_stops,
           CAST(count_if(state = 'outside') AS INT) AS n_outside_stops,
           coalesce(sum(CASE WHEN state = 'anchor' THEN hours END), 0) AS wait_anchorage_hours,
           coalesce(sum(CASE WHEN state = 'outside' THEN hours END), 0) AS wait_outside_hours
    FROM (SELECT *, sum(new_visit) OVER (PARTITION BY mmsi, port_area ORDER BY start_ts) AS visit_seq FROM chained)
    GROUP BY mmsi, port_area, visit_seq
    HAVING count_if(state = 'berth') > 0
  ),
  -- the previous visit of the same ship helps to spot one call split in two (berth shift via an anchorage)
  visits_prev AS (
    SELECT *, (unix_timestamp(arrival_ts)
                - unix_timestamp(lag(departure_ts) OVER (PARTITION BY mmsi, port_area ORDER BY arrival_ts))) / 3600.0
              AS hours_since_prev_visit
    FROM visits
  ),
  -- waiting stops after the last berth stop of a visit start a new chain without a berth and are dropped
  visit_pts AS (
    SELECT v.mmsi, v.port_area, v.arrival_ts,
           max(CASE WHEN z.event_ts > v.arrival_ts AND z.event_ts <= v.departure_ts THEN z.gap_min END) AS max_gap_min,
           min_by(CASE WHEN z.event_ts <= v.berth_ts THEN z.draft END,
                  CASE WHEN z.event_ts <= v.berth_ts AND z.draft IS NOT NULL THEN z.event_ts END) AS draft_before,
           max_by(CASE WHEN z.event_ts >= v.berth_ts THEN z.draft END,
                  CASE WHEN z.event_ts >= v.berth_ts AND z.draft IS NOT NULL THEN z.event_ts END) AS draft_after
    FROM visits v
    JOIN pts z
      ON z.mmsi = v.mmsi AND z.port_area = v.port_area
     AND z.event_ts BETWEEN v.arrival_ts - INTERVAL 6 HOURS AND v.departure_ts + INTERVAL 6 HOURS
    GROUP BY v.mmsi, v.port_area, v.arrival_ts
  ),
  vessel AS (
    SELECT s.mmsi,
           max_by(s.vessel_name, s.event_ts) AS vessel_name,
           max_by(s.imo, s.event_ts) AS imo,
           max(s.vessel_type_code) AS vessel_type_code,
           max(s.length) AS length,
           max(s.width) AS width
    FROM {catalog}.silver.silver_ais_zoned s
    WHERE s.event_date BETWEEN date_sub(DATE'{start_date}', {context_days}) AND date_add(DATE'{end_date}', {context_days})
    GROUP BY s.mmsi
  )
  SELECT concat_ws('-', v.port_area, v.mmsi, date_format(v.arrival_ts, 'yyyyMMddHHmm')) AS visit_id,
         v.mmsi, v.port_area, v.anchorage_zone_id, v.berth_zone_id,
         v.arrival_ts, v.berth_ts, v.departure_ts,
         round((unix_timestamp(v.berth_ts) - unix_timestamp(v.arrival_ts)) / 3600.0, 3) AS wait_hours,
         round(v.berth_hours, 3) AS berth_hours,
         vp.draft_before, vp.draft_after,
         t.vessel_group AS vessel_type, ve.vessel_type_code, ve.vessel_name, ve.imo, ve.length, ve.width,
         coalesce(vp.max_gap_min > {max_gap_minutes}, false) AS has_gaps,
         round(vp.max_gap_min / 60.0, 3) AS max_gap_hours,
         v.n_anchor_stops, v.n_berth_stops,
         (unix_timestamp(v.arrival_ts) - unix_timestamp(b.data_start) < {split_gap_hours} * 3600
           OR unix_timestamp(b.data_end) - unix_timestamp(v.departure_ts) < {split_gap_hours} * 3600) AS is_partial,
         to_date(v.arrival_ts) AS arrival_date,
         round(v.wait_anchorage_hours, 3) AS wait_anchorage_hours,
         round(v.wait_outside_hours, 3) AS wait_outside_hours,
         v.n_outside_stops,
         CASE WHEN v.n_anchor_stops > 0 AND v.n_outside_stops > 0 THEN 'both'
              WHEN v.n_anchor_stops > 0 THEN 'anchorage'
              WHEN v.n_outside_stops > 0 THEN 'outside'
              ELSE 'none' END AS waiting_area,
         round(v.hours_since_prev_visit, 3) AS hours_since_prev_visit
  FROM visits_prev v
  JOIN bounds b ON b.port_area = v.port_area
  LEFT JOIN visit_pts vp ON vp.mmsi = v.mmsi AND vp.port_area = v.port_area AND vp.arrival_ts = v.arrival_ts
  LEFT JOIN vessel ve ON ve.mmsi = v.mmsi
  LEFT JOIN {catalog}.gold.dim_vessel_type t ON t.vessel_type_code = ve.vessel_type_code
  WHERE to_date(v.arrival_ts) BETWEEN DATE'{start_date}' AND DATE'{end_date}'
    AND coalesce(ve.length, {min_length_m}) >= {min_length_m}
)
"""


# ---------------------------------------------------------------------------
# 3. dim_vessel (SCD Type 2)
# ---------------------------------------------------------------------------

CREATE_DIM_VESSEL = """
CREATE TABLE IF NOT EXISTS {catalog}.gold.dim_vessel (
  vessel_key BIGINT COMMENT 'xxhash64(mmsi, valid_from)',
  mmsi STRING,
  vessel_name STRING,
  vessel_type STRING COMMENT 'vessel_group from dim_vessel_type',
  vessel_type_code INT,
  length DOUBLE,
  width DOUBLE,
  draft DOUBLE COMMENT 'a change of draft means the ship was loaded or unloaded',
  valid_from TIMESTAMP,
  valid_to TIMESTAMP COMMENT 'NULL for the current row',
  is_current BOOLEAN
)
CLUSTER BY (mmsi)
COMMENT 'vessel attributes over time, SCD Type 2'
"""

# One MERGE per date range. Ranges must be loaded in time order (2021 before
# 2024); a range that was already loaded is skipped because only versions
# newer than the current row are taken.
# AIS static data is noisy: missing values are filled with the last known
# value, and some ships flip between two drafts every few minutes (two
# transponders). So the attributes are first reduced to the most common value
# per time bucket (version_bucket_hours), and a new value becomes a version
# only if it holds for at least min_version_buckets buckets in a row.
# The MERGE source holds two kinds of rows: "close" rows (merge_key = mmsi)
# end the current version, "insert" rows (merge_key = NULL) never match and
# add the new versions.
MERGE_DIM_VESSEL = """
MERGE INTO {catalog}.gold.dim_vessel t
USING (
  WITH pts AS (
    SELECT mmsi,
           timestamp_seconds(floor(unix_timestamp(event_ts) / ({version_bucket_hours} * 3600))
                             * {version_bucket_hours} * 3600) AS bucket,
           struct(last(vessel_name, true)      OVER w AS vessel_name,
                  last(vessel_type_code, true) OVER w AS vessel_type_code,
                  last(length, true)           OVER w AS length,
                  last(width, true)            OVER w AS width,
                  last(round(draft, 1), true)  OVER w AS draft) AS attrs
    FROM {catalog}.silver.silver_ais_zoned
    WHERE event_date BETWEEN DATE'{start_date}' AND DATE'{end_date}'
    WINDOW w AS (PARTITION BY mmsi ORDER BY event_ts ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
  ),
  bucket_mode AS (
    SELECT mmsi, bucket, max_by(attrs, struct(n, attrs)) AS attrs
    FROM (SELECT mmsi, bucket, attrs, count(*) AS n FROM pts GROUP BY mmsi, bucket, attrs)
    GROUP BY mmsi, bucket
  ),
  bucket_runs AS (
    SELECT mmsi, attrs, min(bucket) AS start_ts, count(*) AS n_buckets
    FROM (SELECT *, sum(chg) OVER (PARTITION BY mmsi ORDER BY bucket) AS run_id
          FROM (SELECT *, CASE WHEN lag(attrs) OVER (PARTITION BY mmsi ORDER BY bucket) <=> attrs
                               THEN 0 ELSE 1 END AS chg
                FROM bucket_mode))
    GROUP BY mmsi, attrs, run_id
  ),
  kept AS (
    SELECT *, lag(attrs) OVER (PARTITION BY mmsi ORDER BY start_ts) AS prev
    FROM (SELECT *, row_number() OVER (PARTITION BY mmsi ORDER BY n_buckets DESC, start_ts) AS rn
          FROM bucket_runs)
    WHERE n_buckets >= {min_version_buckets} OR rn = 1
  ),
  cur AS (SELECT * FROM {catalog}.gold.dim_vessel WHERE is_current),
  versions AS (
    SELECT k.mmsi, k.attrs.vessel_name, k.attrs.vessel_type_code, k.attrs.length, k.attrs.width,
           k.attrs.draft, k.start_ts AS valid_from
    FROM kept k
    LEFT JOIN cur ON cur.mmsi = k.mmsi
    WHERE NOT (k.prev <=> k.attrs)
      AND (cur.mmsi IS NULL OR k.start_ts > cur.valid_from)
      -- the first version of the range is not new if it equals the current row
      AND NOT (k.prev IS NULL AND cur.mmsi IS NOT NULL
               AND k.attrs <=> struct(cur.vessel_name, cur.vessel_type_code, cur.length, cur.width, cur.draft))
  ),
  new_rows AS (
    SELECT v.*, lead(v.valid_from) OVER (PARTITION BY v.mmsi ORDER BY v.valid_from) AS valid_to
    FROM versions v
  )
  SELECT n.mmsi AS merge_key, n.mmsi, NULL AS vessel_name, NULL AS vessel_type, NULL AS vessel_type_code,
         NULL AS length, NULL AS width, NULL AS draft, min(n.valid_from) AS valid_from, NULL AS valid_to
  FROM new_rows n JOIN cur ON cur.mmsi = n.mmsi
  GROUP BY n.mmsi
  UNION ALL
  SELECT NULL AS merge_key, n.mmsi, n.vessel_name, d.vessel_group AS vessel_type, n.vessel_type_code,
         n.length, n.width, n.draft, n.valid_from, n.valid_to
  FROM new_rows n
  LEFT JOIN {catalog}.gold.dim_vessel_type d ON d.vessel_type_code = n.vessel_type_code
) s
ON t.mmsi = s.merge_key AND t.is_current
WHEN MATCHED THEN UPDATE SET t.valid_to = s.valid_from, t.is_current = false
WHEN NOT MATCHED THEN INSERT (vessel_key, mmsi, vessel_name, vessel_type, vessel_type_code, length, width,
                              draft, valid_from, valid_to, is_current)
  VALUES (xxhash64(s.mmsi, s.valid_from), s.mmsi, s.vessel_name, s.vessel_type, s.vessel_type_code, s.length, s.width, s.draft, s.valid_from, s.valid_to, s.valid_to IS NULL)
"""

DIM_VESSEL_CHECKS = """
SELECT count(*) AS rows, count(DISTINCT mmsi) AS vessels,
       count_if(is_current) AS current_rows,
       (SELECT count(*) FROM (SELECT mmsi FROM {catalog}.gold.dim_vessel WHERE is_current
                              GROUP BY mmsi HAVING count(*) > 1)) AS vessels_with_two_current,
       count_if(valid_to IS NOT NULL AND valid_to <= valid_from) AS bad_intervals
FROM {catalog}.gold.dim_vessel
"""


VISIT_CHECKS = """
SELECT port_area,
       count(*) AS visits,
       count(*) - count(DISTINCT visit_id) AS duplicate_ids,
       count_if(NOT (arrival_ts <= berth_ts AND berth_ts < departure_ts)) AS bad_order,
       count_if(wait_hours < 0) AS negative_wait,
       round(100 * avg(CAST(has_gaps AS INT)), 1) AS pct_has_gaps,
       round(100 * avg(CAST(is_partial AS INT)), 1) AS pct_partial,
       round(percentile_approx(wait_hours, 0.5), 1) AS median_wait_h,
       round(100 * avg(CAST(wait_hours > 24 AS INT)), 1) AS pct_wait_gt_24h,
       round(100 * avg(CAST(waiting_area IN ('outside', 'both') AS INT)), 1) AS pct_waited_outside,
       count_if(abs(wait_anchorage_hours + wait_outside_hours - wait_hours) > 0.001
                AND wait_anchorage_hours + wait_outside_hours > wait_hours) AS stops_longer_than_wait
FROM {catalog}.gold.{visit_table}
WHERE arrival_date BETWEEN DATE'{start_date}' AND DATE'{end_date}'
GROUP BY port_area
ORDER BY port_area
"""


def render(template: str, **overrides) -> str:
    return template.format(**params(**overrides))


def month_chunks(start_date: str, end_date: str, months: int):
    """Split [start_date, end_date] into consecutive ranges of at most `months` calendar months."""
    import datetime as dt
    start = dt.date.fromisoformat(start_date)
    end = dt.date.fromisoformat(end_date)
    while start <= end:
        m = start.month - 1 + months
        nxt = dt.date(start.year + m // 12, m % 12 + 1, 1)
        stop = min(end, nxt - dt.timedelta(days=1))
        yield start.isoformat(), stop.isoformat()
        start = nxt
