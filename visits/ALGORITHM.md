# How port visits are rebuilt from AIS (role B)

AIS gives one GPS position per ship roughly every 3 minutes; there is no record of when a ship
arrived, waited or berthed. We rebuild every port visit from the positions alone, with zones from
`gold.dim_zone` (62 official NOAA anchorages, 29 port polygons derived from AIS by role A).

Code: `visits/visit_sql.py` (all SQL and thresholds), notebooks `04`–`07`. Everything is Spark SQL with
window functions; there is no Python UDF per point.

## 1. Points to zones (`silver.silver_ais_zoned`)

Only cargo (AIS type 70–79) and tanker (80–89) ships are kept; tugs and barges would create
thousands of fake "visits" in Houston. Each point is placed in the zone it lies in:

1. every zone polygon is covered with H3 cells at resolution 9 (`h3_coverash3`, which also takes
   cells that only touch the polygon, so no point is missed);
2. every point gets its H3 cell (`h3_longlatash3`);
3. points and zones are joined on the cell, and the exact `st_contains` test runs only on these
   candidates.

This avoids a cross join of 51 million points with 91 polygons: a quarter of data takes about 25 s.
Some official anchorages in LA_LB are nested; a point in two zones gets the one with the lowest
`priority` (berth 1, port 2, anchorage 3), then the smallest `zone_id`.

## 2. States and stops

```
                 slow in anchorage            slow in port zone
   (outside) ──► [ ANCHOR = waiting ] ──────► [ BERTH ] ──────► departure
        │                                        ▲    (end of last berth stop)
        └────────────────────────────────────────┘
               went straight to berth (wait = 0)
```

Per ship, ordered by time:

| Step | Rule | Parameter (default) |
|---|---|---|
| Point state | `anchor` if in an anchorage and speed ≤ threshold, `berth` if in a port zone and speed ≤ threshold, otherwise `move` | `stop_sog_kn` = 1.0 kn |
| Runs | consecutive points with the same state and zone (`lag` + running `sum`) | a silence > `split_gap_hours` = 6 h always cuts a run |
| Stops | stationary runs of the same kind less than `merge_gap_minutes` apart are merged, so GPS flicker at a zone border or a short speed spike does not split one stop into many | 120 min |
| Filter | anchor stops shorter than `min_anchor_minutes` and berth stops shorter than `min_berth_minutes` are dropped | 60 min, 120 min |

Why 1 kn: in March 2024, 90–96 % of the points inside anchorages and port zones have a speed
under 0.5 kn; a ship swinging on its anchor can show up to about 1 kn.

## 3. Visits (`gold.fct_port_visit`)

Stops are chained into visits. A new visit starts

* when the gap to the previous stop is longer than `link_gap_hours` = 12 h (long enough for the
  Houston Ship Channel transit from the Galveston anchorages), or
* when an anchor stop follows a berth stop (the ship is waiting again, for a new call).

A visit must contain at least one berth stop: ships that pass by, or anchor and leave without
berthing, are not visits.

| Column | Definition |
|---|---|
| `arrival_ts` | start of the first stop of the visit (anchor, or berth if the ship did not anchor) |
| `berth_ts` | start of the first berth stop |
| `departure_ts` | end of the last berth stop |
| `wait_hours` | `berth_ts − arrival_ts`; 0 when the ship went straight to berth |
| `berth_hours` | total time of the berth stops (shifting between berths is not counted) |
| `anchorage_zone_id`, `berth_zone_id` | zone where the ship stayed longest |
| `draft_before` / `draft_after` | first draft reported from 6 h before arrival to berthing / last draft from berthing to 6 h after departure |
| `has_gaps` | a silence longer than `max_gap_minutes` = 60 min between arrival and departure |
| `is_partial` | the visit touches the start or end of the loaded data (e.g. late December 2021, because January 2022 is not loaded) |

Visits belong to a date range by `arrival_date`; 30 extra days are read on both sides so a visit
that crosses the border of the range is complete. A rerun rewrites the range (`REPLACE WHERE`).

## 4. Vessel history (`gold.dim_vessel`, SCD Type 2)

Every change of name, type, length, width or draft opens a new row (`valid_from`, `valid_to`,
`is_current`), written with one Delta `MERGE` per month in time order. AIS static data is noisy:
missing values are filled with the last known value, and some ships flip between two drafts every
few minutes (two transponders: one tanker had 2 448 "changes" in March 2024). So the values are
reduced to the most common one per 6-hour bucket, and a new value counts only if it holds for two
buckets in a row. Result: 1–3 versions per ship per month, which matches one load or unload per
call.

## 5. Checks

The notebooks fail if a visit has times out of order, a negative wait or a duplicate `visit_id`, or if
a ship has two current rows in `dim_vessel`.

Full run (2021 and 2024, 8 December 2026): the three notebooks took about 10 minutes on serverless.
98.9 M cargo and tanker points were zoned (2021: 47.9 M, 2024: 51.0 M), giving **35 332 visits**. No
visit breaks the checks (0 duplicate ids, 0 times out of order, 0 negative waits). `dim_vessel` has
42 224 versions of 9 387 ships, exactly one current row per ship. 94 % of visits have both drafts.

| Year | Port | Visits | Anchored first | Median wait, all | Median wait, anchored | > 24 h | `has_gaps` |
|---|---|---|---|---|---|---|---|
| 2021 | HOU | 9 189 | 66 % | 18.5 h | 38.5 h | 44 % | 24 % |
| 2021 | LA_LB | 3 800 | 32 % | 0 h | 70.8 h | 24 % | 33 % |
| 2021 | NYNJ | 3 857 | 10 % | 0 h | 13.8 h | 3 % | 19 % |
| 2024 | HOU | 11 212 | 64 % | 18.0 h | 42.1 h | 44 % | 17 % |
| 2024 | LA_LB | 3 531 | 23 % | 0 h | 43.7 h | 15 % | 20 % |
| 2024 | NYNJ | 3 743 | 10 % | 0 h | 14.8 h | 3 % | 12 % |

**About `has_gaps` (20.5 % of all visits).** Most of these are outages of the NOAA data itself, not
ships switching off: on 24 April 2024, for example, 123 ships in Houston fell silent in the same hour
for about 3 hours, and ships in LA_LB and NYNJ at the same time. The share therefore jumps by month
(3 % in December 2024, 35 % in April 2024). Long visits are more likely to contain such an outage.
Only 615 visits (1.7 %) have a silence longer than 6 hours; `max_gap_hours` lets the analysis use a
stricter cut.

## 6. Limitations

* Times are estimates from GPS and speed; there are no official arrival or berth times to compare.
  The manual check of a sample of visits (role C, notebook `07_visit_map`) is the only validation.
* Port polygons are derived from where ships were moored in 2021 and 2024, so a berth used only
  rarely may be missing. In Houston, Texas City, Galveston and Freeport count as `HOU`.
* In late 2021 Los Angeles moved the queue far offshore (ships waited outside the anchorages, out
  of the port area). Those waits are not visible, so 2021 waits in LA_LB are underestimated.
* Container ships and bulk carriers share AIS codes 70–79; only Cargo vs Tanker can be separated.
* Ships that stay at a berth for weeks (lay-up, repair) are kept; filter by `berth_hours` if needed.
