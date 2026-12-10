"""SQL for the feature table of the wait-time model.

The model predicts, at the moment a ship arrives at anchor (``arrival_ts``), how many hours it
will wait (``wait_hours``) and whether it will wait more than 24 hours (``wait_gt_24h``).

Population: visits from ``gold.fct_port_visit`` where the ship waited before berthing
(``wait_hours > 0``: in an official anchorage or stopped at sea); a ship that goes straight to
berth has nothing to wait for. ``waiting_place`` is the anchorage, or 'outside' when it waited
only at sea.
Visits cut by the edge of the data (``is_partial``) are left out.

No leakage: every feature uses only what is known at ``arrival_ts``.
  * ships "waiting now" = other waiting visits that arrived before and had not berthed yet
    (whether a ship is still at anchor is visible at that moment);
  * recent waits = waits of visits that BERTHED in the 7 days before arrival (finished waits only);
  * nothing from this visit after arrival: no berth_ts, departure_ts, berth_hours, draft_after,
    has_gaps, max_gap_hours.
"""
from __future__ import annotations

DEFAULTS = {
    "catalog": "ships",
    "lookback_days": 60,     # other visits that arrived up to this long before are looked at
    "warmup_days": 14,       # the first days of a year have no history: marked, not used to train or test
    "test_from_month": 10,   # months >= this are the test set (Oct-Dec), earlier months are train
}

PORT_TZ = "CASE v.port_area WHEN 'LA_LB' THEN 'America/Los_Angeles' WHEN 'HOU' THEN 'America/Chicago' ELSE 'America/New_York' END"

# The Job runs as its owner, who can write to this table but doesn't own it. CREATE OR REPLACE
# needs ownership, so we create the table once and then just INSERT OVERWRITE it.
FEATURES_QUERY = """
WITH waited AS (
  SELECT visit_id, port_area, vessel_type, coalesce(anchorage_zone_id, 'outside') AS waiting_place,
         arrival_ts, berth_ts, wait_hours, is_partial
  FROM {catalog}.gold.fct_port_visit
  WHERE wait_hours > 0
),
v AS (
  SELECT f.*, coalesce(f.anchorage_zone_id, 'outside') AS waiting_place
  FROM {catalog}.gold.fct_port_visit f
  WHERE f.wait_hours > 0 AND NOT f.is_partial
),
hist AS (
  SELECT v.visit_id,
         count_if(o.berth_ts > v.arrival_ts) AS ships_waiting_port,
         count_if(o.berth_ts > v.arrival_ts AND o.vessel_type = v.vessel_type) AS ships_waiting_same_type,
         count_if(o.berth_ts > v.arrival_ts AND o.waiting_place = v.waiting_place) AS ships_waiting_same_anchorage,
         count_if(o.arrival_ts >= v.arrival_ts - INTERVAL 7 DAYS) AS arrivals_7d,
         count_if(o.berth_ts < v.arrival_ts AND o.berth_ts >= v.arrival_ts - INTERVAL 7 DAYS) AS berthed_7d,
         avg(CASE WHEN o.berth_ts < v.arrival_ts AND o.berth_ts >= v.arrival_ts - INTERVAL 7 DAYS
                  THEN o.wait_hours END) AS avg_wait_7d,
         percentile_approx(CASE WHEN o.berth_ts < v.arrival_ts AND o.berth_ts >= v.arrival_ts - INTERVAL 7 DAYS
                  THEN o.wait_hours END, 0.5) AS median_wait_7d,
         avg(CASE WHEN o.berth_ts < v.arrival_ts AND o.berth_ts >= v.arrival_ts - INTERVAL 7 DAYS
                   AND o.vessel_type = v.vessel_type THEN o.wait_hours END) AS avg_wait_7d_same_type
  FROM v
  JOIN waited o
    ON o.port_area = v.port_area
   AND o.arrival_ts < v.arrival_ts
   AND o.arrival_ts >= v.arrival_ts - INTERVAL {lookback_days} DAYS
  GROUP BY v.visit_id
),
-- the ship's own history at this port (all earlier visits, also those without a wait)
allv AS (
  SELECT visit_id, mmsi, port_area, arrival_ts, berth_ts, departure_ts, berth_zone_id, wait_hours
  FROM {catalog}.gold.fct_port_visit
),
prev AS (
  SELECT visit_id, port_area, berth_ts, berth_zone_id, wait_hours, arrival_ts,
         lag(berth_zone_id) OVER w AS prev_berth,
         lag(wait_hours) OVER w AS prev_wait,
         (unix_timestamp(arrival_ts) - unix_timestamp(lag(departure_ts) OVER w)) / 86400 AS days_since_prev,
         row_number() OVER w - 1 AS n_prev_visits
  FROM allv WINDOW w AS (PARTITION BY mmsi, port_area ORDER BY arrival_ts)
),
cur AS (
  SELECT v.visit_id, v.port_area, v.arrival_ts, p.prev_berth, p.prev_wait, p.days_since_prev, p.n_prev_visits
  FROM v JOIN prev p USING (visit_id)
),
-- recent waits at the berth the ship used last time (only visits already berthed before this arrival)
berth_hist AS (
  SELECT c.visit_id,
         count_if(o.berth_ts >= c.arrival_ts - INTERVAL 14 DAYS) AS berth_calls_14d,
         percentile_approx(CASE WHEN o.berth_ts >= c.arrival_ts - INTERVAL 14 DAYS THEN o.wait_hours END, 0.5)
           AS berth_median_wait_14d,
         avg(CASE WHEN o.berth_ts >= c.arrival_ts - INTERVAL 14 DAYS THEN CAST(o.wait_hours > 0 AS DOUBLE) END)
           AS berth_share_waited_14d,
         percentile_approx(o.wait_hours, 0.5) AS berth_median_wait_90d
  FROM cur c JOIN prev o
    ON o.port_area = c.port_area AND o.berth_zone_id = c.prev_berth
   AND o.berth_ts < c.arrival_ts AND o.berth_ts >= c.arrival_ts - INTERVAL 90 DAYS
  GROUP BY c.visit_id
),
-- ships waiting now whose own previous berth is the same (where they will berth is not known yet)
berth_queue AS (
  SELECT c.visit_id, count(*) AS queue_same_berth
  FROM cur c JOIN prev o
    ON o.port_area = c.port_area AND o.prev_berth = c.prev_berth AND o.wait_hours > 0
   AND o.arrival_ts < c.arrival_ts AND o.berth_ts > c.arrival_ts
   AND o.arrival_ts >= c.arrival_ts - INTERVAL 60 DAYS
  GROUP BY c.visit_id
),
-- how the ship behaved: GPS points from 24 h before the stop to 1 h after it (a stop is known after 1 h)
port_ref AS (
  SELECT b.port_area, avg(z.centroid_lat) AS rlat, avg(z.centroid_lon) AS rlon
  FROM {catalog}.gold.dim_zone z
  JOIN (SELECT DISTINCT berth_zone_id, port_area FROM {catalog}.gold.fct_port_visit) b ON z.zone_id = b.berth_zone_id
  GROUP BY b.port_area
),
pts AS (
  SELECT v.visit_id, v.port_area, p.lat, p.lon, p.sog, p.status_code,
         (unix_timestamp(p.event_ts) - unix_timestamp(v.arrival_ts)) / 3600 AS h
  FROM v JOIN {catalog}.silver.silver_ais_zoned p
    ON p.mmsi = v.mmsi AND p.port_area = v.port_area
   AND p.event_date BETWEEN date_sub(to_date(v.arrival_ts), 1) AND to_date(v.arrival_ts)
   AND p.event_ts BETWEEN v.arrival_ts - INTERVAL 24 HOURS AND v.arrival_ts + INTERVAL 1 HOUR
),
behaviour AS (
  SELECT p.visit_id,
         avg(CASE WHEN h < 0 AND sog > 1 THEN sog END) AS approach_sog_24h,
         avg(CASE WHEN h BETWEEN -3 AND 0 AND sog > 1 THEN sog END) AS approach_sog_3h,
         max(CASE WHEN h < 0 THEN sog END) AS approach_max_sog,
         min_by(lat, abs(h)) AS stop_lat, min_by(lon, abs(h)) AS stop_lon,
         2 * 6371 * asin(sqrt(pow(sin(radians(min_by(lat, abs(h)) - max(r.rlat)) / 2), 2)
           + cos(radians(max(r.rlat))) * cos(radians(min_by(lat, abs(h))))
           * pow(sin(radians(min_by(lon, abs(h)) - max(r.rlon)) / 2), 2))) AS stop_dist_km,
         min_by(status_code, abs(h)) AS stop_status,
         avg(CASE WHEN h >= 0 THEN sog END) AS first_hour_sog,
         max(CASE WHEN h >= 0 THEN lat END) - min(CASE WHEN h >= 0 THEN lat END)
           + max(CASE WHEN h >= 0 THEN lon END) - min(CASE WHEN h >= 0 THEN lon END) AS first_hour_drift_deg
  FROM pts p JOIN port_ref r USING (port_area)
  GROUP BY p.visit_id
),
base AS (
  SELECT v.*, from_utc_timestamp(v.arrival_ts, {port_tz}) AS arrival_local
  FROM v
)
SELECT v.visit_id, v.mmsi, v.port_area, v.anchorage_zone_id, v.arrival_ts, v.arrival_date,
       year(v.arrival_date) AS year,
       v.vessel_type, v.vessel_type_code, v.length, v.width, v.draft_before,
       hour(v.arrival_local) AS arrival_hour_local,
       dayofweek(v.arrival_local) AS arrival_dow_local,
       month(v.arrival_local) AS arrival_month,
       dayofweek(v.arrival_local) IN (1, 7) AS is_weekend,
       coalesce(h.ships_waiting_port, 0) AS ships_waiting_port,
       coalesce(h.ships_waiting_same_type, 0) AS ships_waiting_same_type,
       coalesce(h.ships_waiting_same_anchorage, 0) AS ships_waiting_same_anchorage,
       coalesce(h.arrivals_7d, 0) AS arrivals_7d,
       coalesce(h.berthed_7d, 0) AS berthed_7d,
       h.avg_wait_7d, h.median_wait_7d, h.avg_wait_7d_same_type,
       dayofyear(v.arrival_date) <= {warmup_days} AS is_warmup,
       CASE WHEN dayofyear(v.arrival_date) <= {warmup_days} THEN 'warmup'
            WHEN month(v.arrival_date) >= {test_from_month} THEN 'test'
            ELSE 'train' END AS split,
       v.wait_hours,
       CAST(v.wait_hours > 24 AS INT) AS wait_gt_24h,
       v.waiting_place,
       CAST(c.prev_wait AS DOUBLE) AS prev_wait, CAST(c.days_since_prev AS DOUBLE) AS days_since_prev,
       CAST(c.n_prev_visits AS INT) AS n_prev_visits,
       CAST(coalesce(bh.berth_calls_14d, 0) AS BIGINT) AS berth_calls_14d,
       CAST(bh.berth_median_wait_14d AS DOUBLE) AS berth_median_wait_14d,
       CAST(bh.berth_share_waited_14d AS DOUBLE) AS berth_share_waited_14d,
       CAST(bh.berth_median_wait_90d AS DOUBLE) AS berth_median_wait_90d,
       CAST(coalesce(q.queue_same_berth, 0) AS BIGINT) AS queue_same_berth,
       CAST(b.approach_sog_24h AS DOUBLE) AS approach_sog_24h, CAST(b.approach_sog_3h AS DOUBLE) AS approach_sog_3h,
       CAST(b.approach_max_sog AS DOUBLE) AS approach_max_sog,
       CAST(b.stop_lat AS DOUBLE) AS stop_lat, CAST(b.stop_lon AS DOUBLE) AS stop_lon,
       CAST(b.stop_dist_km AS DOUBLE) AS stop_dist_km, CAST(b.stop_status AS INT) AS stop_status,
       CAST(b.first_hour_sog AS DOUBLE) AS first_hour_sog, CAST(b.first_hour_drift_deg AS DOUBLE) AS first_hour_drift_deg
FROM base v
LEFT JOIN hist h ON h.visit_id = v.visit_id
LEFT JOIN cur c ON c.visit_id = v.visit_id
LEFT JOIN berth_hist bh ON bh.visit_id = v.visit_id
LEFT JOIN berth_queue q ON q.visit_id = v.visit_id
LEFT JOIN behaviour b ON b.visit_id = v.visit_id
"""

CREATE_FEATURES = ("CREATE TABLE IF NOT EXISTS {catalog}.gold.features_visit CLUSTER BY (port_area, arrival_date) "
                   "COMMENT 'features of visits that waited, known at arrival + labels wait_hours, wait_gt_24h' "
                   "AS SELECT * FROM (" + FEATURES_QUERY + ") LIMIT 0")
INSERT_FEATURES = "INSERT OVERWRITE {catalog}.gold.features_visit " + FEATURES_QUERY


def params(**overrides) -> dict:
    p = dict(DEFAULTS)
    p.update({k: v for k, v in overrides.items() if v is not None and v != ""})
    p["port_tz"] = PORT_TZ
    return p


def render(template: str, **overrides) -> str:
    return template.format(**params(**overrides))
