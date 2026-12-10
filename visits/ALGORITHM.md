# How port visits are rebuilt from AIS

AIS gives one GPS position per ship roughly every 3 minutes; there is no record of when a ship
arrived, waited or berthed. We rebuild every port visit from the positions alone, with zones from
`gold.dim_zone` (62 official NOAA anchorages, 29 port polygons derived from where ships moor).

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
             slow in an anchorage, or
             slow at sea outside every zone        slow in port zone
   (moving) ──► [ WAITING: anchor / outside ] ──────► [ BERTH ] ──────► departure
        │                                               ▲    (end of last berth stop)
        └───────────────────────────────────────────────┘
               went straight to berth (wait = 0)
```

Per ship, ordered by time:

| Step | Rule | Parameter (default) |
|---|---|---|
| Point state | at speed ≤ threshold: `anchor` in an anchorage, `berth` in a port zone, `outside` in no zone and away from the harbour (waiting at sea); otherwise `move` | `stop_sog_kn` = 1.0 kn, `harbour_buffer_deg` = 0.02 |
| Runs | consecutive points with the same state and zone (`lag` + running `sum`) | a silence > `split_gap_hours` = 6 h always cuts a run |
| Stops | stationary runs of the same kind less than `merge_gap_minutes` apart are merged, so GPS flicker at a zone border or a short speed spike does not split one stop into many | 120 min |
| Filter | waiting stops (anchor or outside) shorter than `min_anchor_minutes` and berth stops shorter than `min_berth_minutes` are dropped | 60 min, 120 min |

Why 1 kn: in March 2024, 90–96 % of the points inside anchorages and port zones have a speed
under 0.5 kn; a ship swinging on its anchor can show up to about 1 kn.

Why `outside`: the reliability check of the visits found ships that stop at sea outside every
official anchorage before berthing, and their wait was counted as 0. This happens most in LA/LB in
2021 (San Pedro Bay outside the breakwater, offshore Huntington Beach) and in New York (offshore
south of Long Island). A slow ship outside every zone but **inside the harbour** is treated as
moving: the harbour is the convex hull of the port's berth polygons plus about 2 km, and slow ships
there were mostly at berths that are not drawn (Baytown and Channelview on the Houston Ship Channel,
Bayonne in New York), not waiting.

## 3. Visits (`gold.fct_port_visit`)

Stops are chained into visits. A new visit starts

* when the gap to the previous stop is longer than `link_gap_hours` = 12 h (long enough for the
  Houston Ship Channel transit from the Galveston anchorages), or
* when a waiting stop follows a berth stop (the ship is waiting again, for a new call).

A visit must contain at least one berth stop: ships that pass by, or wait and leave without
berthing, are not visits. Ships shorter than `min_length_m` = 50 m are dropped: they carry a cargo or
tanker type code but are harbour craft and bunker barges. Ships of unknown length are kept.

| Column | Definition |
|---|---|
| `arrival_ts` | start of the first stop of the visit (waiting stop, or berth if the ship did not wait) |
| `berth_ts` | start of the first berth stop |
| `departure_ts` | end of the last berth stop |
| `wait_hours` | `berth_ts − arrival_ts`; 0 when the ship went straight to berth. It includes the trip from the waiting place to the berth |
| `wait_anchorage_hours`, `wait_outside_hours` | time actually stopped in official anchorages / at sea outside every zone; `wait_hours` minus both is the trip to the berth (median 1–5 h) |
| `waiting_area` | `none`, `anchorage`, `outside` or `both` |
| `hours_since_prev_visit` | time since the same ship left its previous visit in this port. A value of a few hours often means one call split in two (the ship shifted berth via an anchorage); the visits are kept apart, so the analysis can decide |
| `berth_hours` | total time of the berth stops (shifting between berths is not counted) |
| `anchorage_zone_id`, `berth_zone_id` | official anchorage / port zone where the ship stayed longest (`anchorage_zone_id` is NULL when it waited only at sea) |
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

The notebooks fail if a visit has times out of order, a negative wait, a duplicate `visit_id` or
waiting stops longer than its wait, or if a ship has two current rows in `dim_vessel`.

Full run (2021 and 2024, 8 December 2026): the three notebooks took about 10 minutes on serverless.
98.9 M cargo and tanker points were zoned (2021: 47.9 M, 2024: 51.0 M), giving **35 332 visits**. No
visit breaks the checks (0 duplicate ids, 0 times out of order, 0 negative waits). `dim_vessel` has
42 224 versions of 9 387 ships, exactly one current row per ship. 94 % of visits have both drafts.

First version (before the review fixes, 8 December):

| Year | Port | Visits | Anchored first | Median wait, all | Median wait, anchored | > 24 h | `has_gaps` |
|---|---|---|---|---|---|---|---|
| 2021 | HOU | 9 189 | 66 % | 18.5 h | 38.5 h | 44 % | 24 % |
| 2021 | LA_LB | 3 800 | 32 % | 0 h | 70.8 h | 24 % | 33 % |
| 2021 | NYNJ | 3 857 | 10 % | 0 h | 13.8 h | 3 % | 19 % |
| 2024 | HOU | 11 212 | 64 % | 18.0 h | 42.1 h | 44 % | 17 % |
| 2024 | LA_LB | 3 531 | 23 % | 0 h | 43.7 h | 15 % | 20 % |
| 2024 | NYNJ | 3 743 | 10 % | 0 h | 14.8 h | 3 % | 12 % |

After the review fixes (10 December: waiting at sea counted, ships under 50 m dropped): **33 962
visits**, all checks pass.

| Year | Port | Visits | Waited | of them at sea | Median wait, waited | p90 wait, waited | Median trip to berth |
|---|---|---|---|---|---|---|---|
| 2021 | HOU | 9 111 | 70 % | 6 % | 38.9 h | 132 h | 4.8 h |
| 2021 | LA_LB | 3 531 | 53 % | 25 % | 87.9 h | 274 h | 1.6 h |
| 2021 | NYNJ | 3 668 | 29 % | 23 % | 24.8 h | 89 h | 4.2 h |
| 2024 | HOU | 10 669 | 70 % | 7 % | 43.2 h | 138 h | 5.0 h |
| 2024 | LA_LB | 3 451 | 28 % | 6 % | 41.5 h | 172 h | 1.3 h |
| 2024 | NYNJ | 3 532 | 23 % | 17 % | 27.8 h | 87 h | 4.2 h |

("of them at sea" = share of all visits that waited at least partly outside the anchorages.)
The fix changes the story mainly where the anchorages were not enough: in LA/LB in 2021 the share
of ships that waited rises from 32 % to 53 % and the median wait from 70 h to 88 h, so the
difference to 2024 is larger than first measured. New York waits more than it seemed (about a
quarter of ships, mostly at sea south of Long Island), Houston barely changes.

**About `has_gaps` (20.5 % of all visits).** Most of these are outages of the NOAA data itself, not
ships switching off: on 24 April 2024, for example, 123 ships in Houston fell silent in the same hour
for about 3 hours, and ships in LA_LB and NYNJ at the same time. The share therefore jumps by month
(3 % in December 2024, 35 % in April 2024). Long visits are more likely to contain such an outage.
Only 615 visits (1.7 %) have a silence longer than 6 hours; `max_gap_hours` lets the analysis use a
stricter cut.

## 6. Limitations

* Times are estimates from GPS and speed; there are no official arrival or berth times to compare.
  The manual check of a sample of visits on the map (notebook `07_visit_map`) is the only validation.
* Port polygons are derived from where ships were moored in 2021 and 2024, so a berth used only
  rarely may be missing. In Houston, Texas City, Galveston and Freeport count as `HOU`.
* Waiting at sea is counted only inside the area of the data (about 30 nm around each port). From
  mid-November 2021 Los Angeles held ships much further offshore; those waits are still not visible,
  so late-2021 waits in LA_LB remain underestimated.
* Waiting inside the harbour but outside an official anchorage is not counted (it can't be told apart
  from an undrawn berth).
* Draft is not comparable between the years: in the raw NOAA data a ship keeps one draft for a whole
  month in 75 % of cases in 2021 but only 24 % in 2024 (median 11.8 m against 9.1 m), already in
  `bronze_ais`. Draft changes in 2021 are therefore under-reported.
* Container ships and bulk carriers share AIS codes 70–79; only Cargo vs Tanker can be separated.
* Ships that stay at a berth for weeks (lay-up, repair) are kept; filter by `berth_hours` if needed.
