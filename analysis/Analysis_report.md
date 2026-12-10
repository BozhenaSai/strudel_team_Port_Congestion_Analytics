---
title: "Where Ships Wait: analysis report (Role C)"
subtitle: "Waiting time of cargo ships and tankers before berthing in Los Angeles / Long Beach, Houston and New York / New Jersey, 2021 and 2024"
---

# 1. Summary

We reconstructed port visits of cargo ships and tankers from AIS points and measured how long ships wait before berthing (`wait_hours` = berth time minus arrival time). A ship *waited* if it stopped (speed at most 1 kn for at least 1 hour) at an anchorage, at sea outside every zone, or both, before berthing. All numbers come from the rebuilt visit table (33,962 visits, Role B's fixes after the reliability check) and from `analysis/tables/`.

- **Waiting differs strongly by port.** In Los Angeles / Long Beach (LA_LB) 54% (2021) and 28% (2024) of visits waited, in Houston (HOU) 71% and 70%, in New York / New Jersey (NYNJ) 29% and 23%. The visits that waited had a median wait of 88 h and 41 h in LA_LB, 39 h and 43 h in HOU, and 25 h and 28 h in NYNJ (2021 and 2024). In NYNJ most of the visits that waited spent time at sea outside the anchorages (79% in 2021, 73% in 2024).
- **LA_LB waits were shorter in 2024 than in 2021**, also in the same calendar months (Q3): October–December 66 h against 25 h, January 101 h against 34 h. HOU shows a small increase (+4.1 h over the year, negligible effect size); NYNJ shows +3.0 h over the year with an interval close to zero and no significant test.
- **The queue** (ships waiting at the same time) averaged 26.2 in LA_LB in 2021 and 8.1 in 2024, 44.0 and 52.9 in HOU, and 5.0 and 3.7 in NYNJ.
- **Port and ship length are the factors most associated with waiting** (Q2); vessel type, day of week and hour of arrival are hardly associated with it. All associations are marginal and not causal.
- **The numbers are estimates from GPS data.** The reliability check led Role B to count waiting at sea and to remove vessels under 50 m; this changed the numbers a lot (Section 4), so figures from the earlier version of the table must not be quoted.

# 2. Data and methods

**Data.** Public NOAA AIS points for 2021 and 2024, loaded and cleaned by Roles A and B in Databricks (bronze → silver → gold). Role B's `ships.gold.fct_port_visit` has 33,962 visits (one row per visit; ports LA_LB, HOU incl. Texas City, Galveston and Freeport, NYNJ). A visit starts at the first stop (speed ≤ 1 kn for at least 1 h) at an anchorage, at sea outside every zone, or at a berth, and ends when the last berth stop ends; `wait_hours = berth_ts − arrival_ts`, so 0 means the ship went straight to the berth, and a wait also contains the trip from the waiting place to the berth (median 1–5 h). Ships shorter than 50 m are not in the table. New columns tell where a ship waited (`waiting_area`: anchorage, outside, both) and how much time it was actually stopped (`wait_anchorage_hours`, `wait_outside_hours`). Algorithm and thresholds: `visits/ALGORITHM.md`.

**Preparation (`analysis/common.py`).** 551 visits at the edge of the data (`is_partial`) are excluded, leaving 33,411 visits; all are Cargo or Tanker. Year is the UTC arrival year; month, weekday and hour use the port's local time. Berth time is capped at the pooled 99th percentile (257.6 h) in berth analyses only.

**Populations.** We always say which one is used: *all visits* (wait ≥ 0) or *visits that waited* (wait > 0). "Waited" is `wait_hours > 0`, not "has an anchorage zone": `anchorage_zone_id` is empty for ships that waited only at sea.

**Gap variants.** (a) all visits is the headline; (c) `max_gap_hours ≤ 6` is the robustness check (32,745 visits); (b) `has_gaps = false` (25,876 visits) is shown only as a lower bound because it removes long visits, which are more likely to contain a gap.

**Statistics.** Percentile bootstrap 95% intervals (2,000 resamples at visit level), Mann–Whitney tests with rank-biserial effect size and Hodges–Lehmann shift for 2021 vs 2024, Kruskal–Wallis with effect size ε² for factor comparisons (below 0.01 negligible, below 0.08 weak, below 0.26 moderate), Holm correction for multiple tests. Months with fewer than 30 visits that waited are flagged and not interpreted (none occurs in the new table). Visits of the same ship and week are correlated, so intervals and p-values are optimistic.

# 3. Results

## Q1. How long do ships wait before berthing, and how does the queue behave?

| Port | Year | Visits | Waited | % waited | Median wait, waited (h) | p90, waited (h) | % of all visits waiting > 24 h |
|:--|--:|--:|--:|--:|--:|--:|--:|
| LA_LB | 2021 | 3,444 | 1,852 | 53.8 | 88.0 | 276.3 | 43.3 |
| LA_LB | 2024 | 3,395 | 949 | 28.0 | 41.0 | 167.8 | 17.8 |
| HOU | 2021 | 8,955 | 6,319 | 70.6 | 38.9 | 132.0 | 47.2 |
| HOU | 2024 | 10,477 | 7,349 | 70.1 | 43.1 | 137.0 | 49.5 |
| NYNJ | 2021 | 3,641 | 1,057 | 29.0 | 24.7 | 88.9 | 14.7 |
| NYNJ | 2024 | 3,499 | 803 | 23.0 | 27.7 | 87.0 | 13.1 |

*Variant (a), all visits. Source: `tables/q1_wait_stats.csv`.* The robustness variant (c) gives almost the same medians (LA_LB 84.7 h and 40.5 h). The lower bound (b) is lower for LA_LB (45.9 h and 33.6 h) because it removes long visits; it must not be read as the typical wait.

![Wait before berthing, visits that waited only, 2021 vs 2024. Vertical lines are medians.](figures/q1_hist_waited_a_all.png){ width=74% }

The distribution is wide and skewed: in LA_LB 2021 the 95th percentile of the waits is 354 h (15 days) against a median of 88 h.

**Where visits waited.** Share of the visits that waited, by `waiting_area` (`tables/q1_waiting_area.csv`):

| Port | Year | Anchorage only | At sea only | Both | Median wait, both (h) |
|:--|--:|--:|--:|--:|--:|
| LA_LB | 2021 | 52.4% | 38.1% | 9.4% | 199 |
| LA_LB | 2024 | 79.6% | 15.9% | 4.5% | 97 |
| HOU | 2021 | 91.7% | 4.5% | 3.9% | 77 |
| HOU | 2024 | 89.9% | 4.7% | 5.4% | 82 |
| NYNJ | 2021 | 21.4% | 58.6% | 20.1% | 56 |
| NYNJ | 2024 | 26.9% | 50.3% | 22.8% | 53 |

![Share of all visits by where they waited.](figures/q1_waiting_area.png){ width=60% }

Houston waits at the anchorages; in LA_LB in 2021 more than a third of the visits that waited did so only at sea, and in NYNJ at sea is the largest group. Waiting at sea is seen only within about 30 nm of the port, so the "at sea" shares are lower bounds.

**Queue.** Counting ships waiting at the same time per day (at an anchorage or at sea, including the short trip to the berth), the LA_LB queue averaged 26.2 ships in 2021 and 8.1 in 2024, with a maximum daily mean of 62.8 on 2021-09-16; HOU averaged 44.0 and 52.9, NYNJ 5.0 and 3.7 (`tables/q1_queue_trend.csv`). In LA_LB 2021 the queue peaked in August–September (monthly means 45.8 and 50.5) and fell back to 9.8 in December, so it was not a steady increase; in 2024 it declined slightly (Spearman ρ = −0.15).

![Daily number of ships waiting per port and year.](figures/q1_queue_daily.png){ width=74% }

**Answer to Q1.** Waiting is common in Houston (about 70% of visits), frequent in LA_LB in 2021 (54%) and less so in 2024 (28%), and affects about a quarter of the visits in NYNJ, mostly at sea. Ships that wait typically wait a day or more (25–43 h in NYNJ and HOU, 41–88 h in LA_LB), with a long tail of waits of one to two weeks.

## Q2. What is waiting associated with?

Effect sizes (ε², visits that waited, variant a; variant (c) differs by at most 0.003):

| Factor | All ports | LA_LB | HOU | NYNJ |
|:--|--:|--:|--:|--:|
| Port | 0.037 (weak) | | | |
| Length class | 0.015 (weak) | 0.069 (weak) | 0.008 (negligible) | 0.004 (negligible) |
| Vessel type | 0.0001 (negligible) | 0.026 (weak) | 0.006 (negligible) | 0.005 (negligible) |
| Month | 0.006 (negligible) | 0.043 (weak) | 0.008 (negligible) | 0.010 (negligible) |
| Day of week | 0.0004 (negligible) | 0.003 (negligible) | 0.0002 (negligible) | 0.004 (negligible) |
| Hour of arrival | 0.005 (negligible) | 0.012 (weak) | 0.006 (negligible) | 0.032 (weak) |

*Source: `tables/q2_kruskal.csv`.*

![Strength of association with the wait (ε²) by factor and port; hatched bars are variant (c).](figures/q2_effect_sizes.png){ width=58% }

- **Port**: median wait of the visits that waited 68 h (LA_LB), 41 h (HOU), 26 h (NYNJ).
- **Ship length** is the strongest ship-level factor, mainly in LA_LB: median 32 h for ships under 150 m (59 visits) and 103 h for ships of 300 m or more (`tables/q2_group_medians.csv`); in HOU and NYNJ the association is negligible.
- **Vessel type**: in LA_LB cargo ships waited 85 h and tankers 50 h at the median, but cargo ships there are longer (median 268 m against 228 m), so the two factors cannot be separated here.
- **Day of week and hour** show no meaningful association; no pair of weekdays differs after Holm correction.

**Answer to Q2.** Waiting is associated mostly with *where* a ship arrives and, in LA_LB, with *how long* it is. These are marginal associations; we cannot say that length or port *causes* longer waits (berth availability, cargo and terminal schedules are not in the data).

## Q3. Is the same calendar period different in 2021 and 2024?

| Port | Period (visits that waited) | Median 2021 (h) | Median 2024 (h) | Difference (h) and 95% interval | Holm p |
|:--|:--|--:|--:|:--|--:|
| LA_LB | October–December (n = 360 / 213) | 66.5 | 25.4 | −41.1 (−56.5 … −25.4) | < 0.001 |
| LA_LB | January (n = 112 / 60) | 101.4 | 34.0 | −67.4 (−98.3 … −42.8) | < 0.001 |
| LA_LB | full year | 88.0 | 41.0 | −47.0 (−55.1 … −39.4) | < 0.001 |
| HOU | October–December | 37.0 | 41.0 | +4.0 (0.6 … 7.2) | 0.038 |
| HOU | January | 44.4 | 37.0 | −7.4 (−13.8 … 0.0) | 0.198 |
| HOU | full year | 38.9 | 43.1 | +4.1 (2.6 … 6.1), effect size r = 0.05 | < 0.001 |
| NYNJ | October–December (n = 233 / 167) | 25.7 | 25.6 | −0.1 (−7.5 … 7.2) | 0.278 |
| NYNJ | January (n = 67 / 45) | 25.9 | 19.4 | −6.5 (−22.3 … 3.6) | 0.198 |
| NYNJ | full year | 24.7 | 27.7 | +3.0 (0.2 … 5.8) | 0.305 |

*Variant (a). Source: `tables/q3_tests.csv`. Rank-biserial effect size for LA_LB October–December: r = −0.35.* Variant (c) gives the same picture for LA_LB (October–December 65 h → 22 h); for HOU the October–December difference is not significant in (c) (Holm p = 0.282).

![Monthly median wait (top) and share of visits waiting more than 24 h (bottom), 2021 dashed and 2024 solid, with bootstrap intervals.](figures/q3_monthly_median_a_all.png){ width=74% }

**Answer to Q3.** For LA_LB the waits in January and October–December were clearly shorter in 2024 than in 2021, and so was the share of all visits that waited more than 24 h (January −34.0 pp, 95% interval −42.0 … −26.0); the largest monthly gaps are in August and September (median −106 h and −103 h), when the 2021 queue peaked. HOU waits were a few hours longer in 2024 over the year (negligible effect size), shorter in January–February and longer in April–September. NYNJ shows no difference in October–December and a small, uncertain increase over the full year, while the share of visits that waited was lower in 2024 (−6.1 pp).

## Draft and berth time (supplementary)

Draft before and after is known for 92.0% (2021) and 99.7% (2024) of visits, but the share of visits whose draft is unchanged between arrival and departure is 77% in 2021 and 28% in 2024, so draft change is **not comparable between years**. Role B traced this to the raw NOAA data: in 2021 a ship reports one draft for a whole month in 75% of cases, in 2024 in 24% (not recomputed here). Berth time is positively associated with ship length (Spearman ρ = 0.17 overall, 0.49 in LA_LB); in LA_LB ships of 300 m or more have a median of 110 h at berth. See `results_Q2_Q3.md`.

# 4. Reliability of the visits

Reliability check: 30 visits sampled from the earlier version of the visit table were reviewed on maps with automatic checks (AI-assisted review, not confirmed by a human): 12 correct, 11 roughly correct and 7 errors in that version (the sample over-represents rare visit types, so the shares describe these 30 visits only); the check led Role B to count waiting at sea and to remove vessels under 50 m, so all numbers here come from the rebuilt table, in which split calls (flagged, not merged) and the comparability of draft between the years remain open.

**Before and after the reliability check.** The check found waits at sea outside every zone that were counted as 0, vessels under 50 m that created fake visits (mostly in NYNJ), a `wait_hours` that includes the trip to the berth, and possible split calls. Role B rebuilt the table: waiting at sea now counts, vessels under 50 m are removed (1,384 visits, 1,377 of them non-partial), 3,613 visit_ids changed, and new columns split the wait. Non-partial visits, old → new table:

| Port | Year | Visits (old / new) | Share that waited | Median wait of those (h) |
|:--|--:|:--|:--|:--|
| LA_LB | 2021 | 3,724 / 3,444 | 32% → 54% | 69.9 → 88.0 |
| LA_LB | 2024 | 3,477 / 3,395 | 23% → 28% | 43.2 → 41.0 |
| HOU | 2021 | 9,033 / 8,955 | 67% → 71% | 38.5 → 38.9 |
| HOU | 2024 | 11,018 / 10,477 | 64% → 70% | 42.0 → 43.1 |
| NYNJ | 2021 | 3,835 / 3,641 | 10% → 29% | 14.0 → 24.7 |
| NYNJ | 2024 | 3,716 / 3,499 | 9% → 23% | 14.8 → 27.7 |

*Source: `tables/before_after_comparison.csv`.* The 30 reviewed visit_ids were mapped through `visit_id_changes.csv`: 23 have the same id, 4 got a new id (their waits at sea of 6–78 h are now counted), 3 harbour craft were removed. Of the 14 problems sent to Role B, **10 are resolved** (4 waits at sea, 3 harbour craft, 3 waits that included the trip to the berth, for which the definition was kept and new columns give the time actually stopped), **1 is partly resolved** (a wait mixing an anchor stop, a stop at sea and a berth shift is split into its parts, but the possible split call is only flagged) and **3 are open** (neighbouring visits of the same ship a few hours apart are kept separate and flagged with `hours_since_prev_visit`). Draft is not part of the 14 and stays not comparable between the years. Each answer of Role B was compared with the rebuilt table (`tables/before_after_role_B_status.csv`); details are in `results_Q2_Q3.md`.

# 5. Limitations

- **Waiting time is estimated from GPS** (first stop of the visit to first stop at the berth) without official timestamps to validate against, and it includes the trip from the waiting place to the berth. Waiting at sea is counted only inside the area of the data (about 30 nm around each port): from mid-November 2021 Los Angeles held ships much further offshore, so late-2021 waits in LA_LB are still under-estimated and the 2021–2024 difference in LA_LB may be larger than shown. Waiting inside the harbour but outside an official anchorage is not counted.
- **Split calls are not merged.** A ship that leaves a berth and waits again a few hours later is two visits; `hours_since_prev_visit` flags such pairs, but their effect on the medians was not quantified.
- **Draft is not comparable between 2021 and 2024**: in the raw NOAA data a ship reports one draft per month in 75% of cases in 2021 and 24% in 2024 (Role B), so draft and draft change are not used for any comparison between the years.
- **Data outages.** 22.4% of the visits (7,611 of 33,962) have a silent period of more than 1 hour, probably mostly outages of the source (not verified); variants (b) and (c) test this. Two suspicious periods are unexplained: HOU 2024-07-06 to 09 (queue falls to 4.1, then 102 arrivals that waited on 9 July) and several LA_LB 2021 days with a queue near 0; daily point counts in Silver are needed to decide between outage and real closure.
- **Small samples in NYNJ.** NYNJ has 803–1,057 visits that waited per year and 45–117 per month, so its monthly comparisons have wide intervals.
- **Associations are not causes.** Port, length and month are associated with waiting; cargo, terminal schedules, weather and berth availability are not in the data. Container ships and bulk carriers cannot be separated; HOU combines Texas City, Galveston and Freeport.
- **Correlated observations.** The same ship and week appear repeatedly, so bootstrap intervals and p-values are optimistic; read effect sizes first.
- **Two years only** (2021 and 2024); 2021 is an unusual year for LA_LB, so 2021 vs 2024 is not a trend.

# 6. Conclusions

1. Waiting before berthing is mostly a Houston phenomenon (about 70% of visits) and, in 2021, a Los Angeles one (54% of visits, median 88 h); in NYNJ about a quarter of the visits wait, mostly at sea.
2. Waits in LA_LB were considerably shorter in 2024 than in 2021 (median 41 h against 88 h; share of all visits waiting more than 24 h 17.8% against 43.3%), also in the same calendar months; HOU and NYNJ changed little.
3. Port and ship length are the factors most associated with waiting; vessel type and time of arrival are not.
4. The estimates depend on the visit reconstruction: after the reliability check waiting at sea is counted and small vessels are removed, which raised the share of visits that waited in LA_LB 2021 from 32% to 54% and in NYNJ from about 10% to 23–29%. Possible split calls and the comparability of draft between the years remain open.

# Appendix: files

Code `analysis/01–13_*.py` (run in order from `analysis/`, see README); tables `analysis/tables/`; figures `analysis/figures/`; detailed results `results_Q1.md`, `results_Q2_Q3.md`.
