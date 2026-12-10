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
       v.waiting_place
FROM base v
LEFT JOIN hist h ON h.visit_id = v.visit_id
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
