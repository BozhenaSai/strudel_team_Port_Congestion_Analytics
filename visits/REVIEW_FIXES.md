# Fixes after the visit reliability review (10 December)

`ships.gold.fct_port_visit` has been rebuilt with the fixes for the error list in `analysis/tables/errors_for_role_B.csv`. The old version is
kept as `ships.gold.fct_port_visit_before_review` (and `features_visit_before_review`), so the analysis can
compare or roll back.

## What changed

| Issue | What was done |
|---|---|
| `missed_wait_outside_zones` | A stop of 60 min or more at <= 1 kn outside every zone and outside the harbour now counts as waiting. |
| `small_harbour_vessel` | Ships shorter than 50 m are dropped (1 384 visits). |
| `wait_includes_transit` | `wait_hours` keeps its meaning (to the berth). New columns split it: `wait_anchorage_hours`, `wait_outside_hours`; the rest is the trip to the berth. |
| `neighbour_visit_regrouping` | Not merged. New column `hours_since_prev_visit`; a value of a few hours marks a possible split call. |

New columns (at the end of the table): `wait_anchorage_hours`, `wait_outside_hours`,
`n_outside_stops`, `waiting_area` ('none', 'anchorage', 'outside', 'both'), `hours_since_prev_visit`.
Rules and before/after numbers: `visits/ALGORITHM.md` sections 2, 3, 5 and 6.

`role_B_status` is filled in for all 14 visits.

## What the analysis needs to redo

1. **Re-run the analysis scripts** on the new table; every number in `Analysis_report.md`,
   `results_Q1.md` and `results_Q2_Q3.md` moves. Biggest changes (non-partial visits):

   | Port, year | Share that waited | Median wait (of those) | > 24 h |
   |---|---|---|---|
   | LA_LB 2021 | 32 % -> 54 % | 70 h -> 88 h | 24 % -> 43 % |
   | LA_LB 2024 | 23 % -> 28 % | 43 h -> 41 h | 15 % -> 18 % |
   | NYNJ 2021 | 10 % -> 29 % | 14 h -> 25 h | 3 % -> 15 % |
   | NYNJ 2024 | 10 % -> 23 % | 15 h -> 28 h | 3 % -> 13 % |
   | HOU 2021 | 67 % -> 71 % | 39 h -> 39 h | 44 % -> 47 % |
   | HOU 2024 | 64 % -> 70 % | 42 h -> 43 h | 45 % -> 50 % |

2. **"Waited" filters:** if a script uses `anchorage_zone_id IS NOT NULL` to mean "the ship waited",
   switch it to `wait_hours > 0`. `anchorage_zone_id` is now NULL for ships that waited only at sea.
3. **Visit ids changed** for 3 613 visits (arrival now starts at the wait at sea); 1 384 were removed
   as small vessels. `visit_id_changes.csv` maps old ids to new ones, so the manual-check sample
   can be matched.
4. **Draft 2021 vs 2024** (Q2/Q3, `07_draft_berth`): draft is reported much less often in 2021 in the
   raw NOAA data (one value per ship-month in 75 % of cases vs 24 % in 2024), so compare draft
   between the years with care.
