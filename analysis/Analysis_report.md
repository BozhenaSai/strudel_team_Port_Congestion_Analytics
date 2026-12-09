---
title: "Where Ships Wait: analysis report (Role C)"
subtitle: "Waiting time of cargo ships and tankers at anchor in Los Angeles / Long Beach, Houston and New York / New Jersey, 2021 and 2024"
---

# 1. Summary

We reconstructed port visits of cargo ships and tankers from AIS points and measured how long ships wait at anchor before berthing (`wait_hours` = berth time minus arrival time). Main findings, all from `analysis/tables/`:

- **Waiting differs strongly by port.** In Los Angeles / Long Beach (LA_LB) 32% (2021) and 23% (2024) of visits waited at anchor, in Houston (HOU) 67% and 64%, in New York / New Jersey (NYNJ) about 10%. Ships that did wait had a median wait of 70 h and 43 h in LA_LB, 39 h and 42 h in HOU, and 14 h and 15 h in NYNJ (2021 and 2024).
- **LA_LB waits were shorter in 2024 than in 2021**, in the same calendar months too (Q3). HOU shows a small increase (+3.5 h, negligible effect size); NYNJ shows no detectable change.
- **Port and ship length are the factors most associated with waiting** (Q2); vessel type, day of week and hour of arrival are hardly associated with it. All associations are marginal and not causal.
- **The numbers are estimates from GPS data with known biases.** A reliability check of 30 sampled visits found that waiting outside the zones is missed and that small harbour craft create fake visits (Section 4).

# 2. Data and methods

**Data.** Public NOAA AIS points for 2021 and 2024, loaded and cleaned by Roles A and B in Databricks (bronze → silver → gold). Role B's `ships.gold.fct_port_visit` has 35,332 visits (one row per visit; ports LA_LB, HOU incl. Texas City, Galveston and Freeport, NYNJ). A visit starts at the first stop (speed ≤ 1 kn) in an anchorage or a berth zone and ends when the last berth stop ends; `wait_hours = berth_ts − arrival_ts`, so 0 means the ship went straight to the berth. Algorithm and thresholds: `visits/ALGORITHM.md`.

**Preparation (`analysis/common.py`).** 529 visits at the edge of the data (`is_partial`) are excluded, leaving 34,803 visits; all are Cargo or Tanker. Year is the UTC arrival year; month, weekday and hour use the port's local time. Berth time is capped at the pooled 99th percentile (257.3 h) in berth analyses only.

**Populations.** We always say which one is used: *all visits* (wait ≥ 0, median usually 0) or *anchored visits* (wait > 0, identical to "has an anchorage zone").

**Gap variants.** (a) all visits is the headline; (c) `max_gap_hours ≤ 6` is the robustness check (34,193 visits); (b) `has_gaps = false` (27,626 visits) is shown only as a lower bound because it removes long visits, which are more likely to contain a gap.

**Statistics.** Percentile bootstrap 95% intervals (2,000 resamples at visit level), Mann–Whitney tests with rank-biserial effect size and Hodges–Lehmann shift for 2021 vs 2024, Kruskal–Wallis with effect size ε² for factor comparisons (below 0.01 negligible, below 0.08 weak, below 0.26 moderate), Holm correction for multiple tests. Months with fewer than 30 anchored visits are flagged and not interpreted. Visits of the same ship and week are correlated, so intervals and p-values are optimistic.

# 3. Results

## Q1. How long do ships wait at anchor, and how does the queue behave?

| Port | Year | Visits | Anchored | % anchored | Median wait, anchored (h) | p90, anchored (h) | % of all visits waiting > 24 h |
|:--|--:|--:|--:|--:|--:|--:|--:|
| LA_LB | 2021 | 3,724 | 1,194 | 32.1 | 69.9 | 246.4 | 24.2 |
| LA_LB | 2024 | 3,477 | 802 | 23.1 | 43.2 | 162.6 | 15.3 |
| HOU | 2021 | 9,033 | 6,019 | 66.6 | 38.5 | 128.6 | 44.4 |
| HOU | 2024 | 11,018 | 7,028 | 63.8 | 42.0 | 133.0 | 44.6 |
| NYNJ | 2021 | 3,835 | 373 | 9.7 | 14.0 | 41.8 | 2.6 |
| NYNJ | 2024 | 3,716 | 353 | 9.5 | 14.8 | 48.0 | 3.1 |

*Variant (a), all visits. Source: `tables/q1_wait_stats.csv`.* The robustness variant (c) gives almost the same medians (LA_LB 68.3 h and 42.6 h). The lower bound (b) is lower for LA_LB (40.3 h and 35.4 h) because it removes long visits; it must not be read as the typical wait.

![Wait at anchor, anchored visits only, 2021 vs 2024. Vertical lines are medians.](figures/q1_hist_anchored_a_all.png){ width=74% }

The distribution is wide and skewed: in LA_LB 2021 the 95th percentile of anchored waits is 321.6 h (13 days) against a median of 69.9 h. The share of all LA_LB visits that waited more than 24 h fell from 24.2% to 15.3%.

**Queue.** Counting ships simultaneously at anchor per day, the LA_LB queue averaged 14.4 ships in 2021 and 6.8 in 2024, with a maximum daily mean of 31.4 on 2021-08-13; HOU averaged 41.1 and 49.0, NYNJ 0.8 and 1.0 (`tables/q1_queue_trend.csv`). In LA_LB 2021 the queue was high in spring and from August to November, not a steady increase (the trend over the year is not significant, Spearman ρ = 0.09); in 2024 it declined slightly (ρ = −0.19).

![Daily number of ships waiting at anchor per port and year.](figures/q1_queue_daily.png){ width=74% }

**Answer to Q1.** Most ships in LA_LB and NYNJ go straight to the berth; in HOU about two thirds anchor. Ships that anchor typically wait a day or more (LA_LB, HOU) or about half a day (NYNJ), with a long tail of waits of one to two weeks.

## Q2. What is waiting associated with?

Effect sizes (ε², anchored visits, variant a; variant (c) differs by at most 0.008):

| Factor | All ports | LA_LB | HOU | NYNJ |
|:--|--:|--:|--:|--:|
| Port | 0.046 (weak) | | | |
| Length class | 0.022 (weak) | 0.129 (moderate) | 0.012 (weak) | 0.052 (weak) |
| Vessel type | 0.0006 (negligible) | 0.026 (weak) | 0.002 (negligible) | 0.010 (negligible) |
| Month | 0.005 (negligible) | 0.036 (weak) | 0.007 (negligible) | 0.017 (weak) |
| Day of week | 0.0002 (negligible) | 0.004 (negligible) | 0.0002 (negligible) | 0.009 (negligible) |
| Hour of arrival | 0.005 (negligible) | 0.020 (weak) | 0.005 (negligible) | 0.025 (weak, few visits) |

*Source: `tables/q2_kruskal.csv`.*

![Strength of association with wait at anchor (ε²) by factor and port; hatched bars are variant (c).](figures/q2_effect_sizes.png){ width=58% }

- **Port**: median wait of anchored visits 55 h (LA_LB), 40 h (HOU), 14 h (NYNJ).
- **Ship length** is the strongest ship-level factor, mainly in LA_LB: median 8 h for ships under 150 m and 92 h for ships of 300 m or more (`tables/q2_group_medians.csv`).
- **Vessel type**: in LA_LB cargo ships waited 71 h and tankers 44 h at the median, but cargo ships there are longer (median 230 m against 186 m), so the two factors cannot be separated here.
- **Day of week and hour** show no meaningful association; no pair of weekdays differs after Holm correction.

**Answer to Q2.** Waiting is associated mostly with *where* a ship arrives and, in LA_LB, with *how long* it is. These are marginal associations; we cannot say that length or port *causes* longer waits (berth availability, cargo and terminal schedules are not in the data).

## Q3. Is the same calendar period different in 2021 and 2024?

| Port | Period (anchored visits) | Median 2021 (h) | Median 2024 (h) | Difference (h) and 95% interval | Holm p |
|:--|:--|--:|--:|:--|--:|
| LA_LB | October–December | 50.3 | 25.9 | −24.4 (−41.7 … −13.6) | < 0.001 |
| LA_LB | January (n = 75 / 53) | 88.8 | 35.1 | −53.7 (−76.5 … −11.5) | 0.020 |
| LA_LB | full year | 69.9 | 43.2 | −26.7 (−32.8 … −17.2) | < 0.001 |
| HOU | October–December | 36.7 | 39.4 | +2.8 (−0.2 … 6.3) | 0.074 |
| HOU | full year | 38.5 | 42.0 | +3.5 (1.7 … 5.2), effect size r = 0.04 | < 0.001 |
| NYNJ | full year | 14.0 | 14.8 | +0.8 (−1.5 … 3.9) | 0.071 |

*Variant (a). Source: `tables/q3_tests.csv`. Rank-biserial effect size for LA_LB October–December: r = −0.24.* Variant (c) gives the same picture; only the January difference in LA_LB becomes borderline (Holm p = 0.063).

![Monthly median wait (top) and share of visits waiting more than 24 h (bottom), 2021 dashed and 2024 solid, with bootstrap intervals; crosses mark months with fewer than 30 anchored visits.](figures/q3_monthly_median_a_all.png){ width=74% }

**Answer to Q3.** For LA_LB the waits in January and October–December were clearly shorter in 2024 than in 2021, and the 2021 peak was in August (monthly median about 134 h). HOU waits were slightly longer in 2024 (a few hours; the effect size is negligible). For NYNJ no difference is detectable, and 12 of its months have too few anchored visits to interpret.

## Draft and berth time (supplementary)

Draft before arrival is known for 89.4% (2021) and 98.6% (2024) of visits, but the share of visits whose draft is unchanged between arrival and departure drops from 78% to 31%, so draft change is **not comparable between years**. Berth time is positively associated with ship length (Spearman ρ = 0.24 overall, 0.54 in LA_LB); in LA_LB ships of 300 m or more have a median of 110 h at berth. See `results_Q2_Q3.md`.

# 4. Reliability of the visits

**Reliability check:** 30 sampled visits (10 per port) were reviewed on maps with automatic checks; 12 correct, 11 roughly correct, 7 errors; the sample over-represents rare visit types, so the shares describe these 30 visits only. The check found that ships sometimes stop at sea outside every zone before berthing, so their wait is counted as 0, that vessels under 50 m create fake visits (mostly in NYNJ), that `wait_hours` includes the transit from the anchorage to the berth, and that some visits may be split calls. Details are in `results_Q2_Q3.md`; the list for Role B is `tables/errors_for_role_B.csv`.

| Verdict | Visits | Correct | Roughly correct | Error |
|:--|--:|--:|--:|--:|
| Initial | 30 | 13 | 11 | 6 |
| Second look at the 10 most doubtful visits | 10 | 0 | 3 | 7 |
| Final (second look where available) | 30 | 12 | 11 | 7 |

# 5. Limitations

- **Waiting time is estimated from GPS** (first stop at an anchorage to first stop at a berth), without official timestamps to validate against. Waits outside the anchorage zones are not counted, so waits are probably under-estimated where ships wait outside the zones. In late 2021 the LA queue moved far offshore (Role B), so 2021 waits in LA_LB are probably under-estimated and the 2021–2024 difference in LA_LB may be larger than shown.
- **Associations are not causes.** Port, length and month are associated with waiting; cargo, terminal schedules, weather and berth availability are not in the data. Container ships and bulk carriers cannot be separated; HOU combines Texas City, Galveston and Freeport.
- **Correlated observations.** The same ship and week appear repeatedly, so bootstrap intervals and p-values are optimistic; read effect sizes first.
- **Data gaps.** 20.5% of visits have a silent period of more than 1 hour, mostly data outages of the source; variants (b) and (c) test this. Two suspicious periods are unexplained: HOU 2024-07-06 to 09 (queue falls to 0.3, then 93 anchored arrivals on 9 July) and several LA_LB 2021 days with zero queue; Silver point counts per day are needed to decide between outage and real closure.
- **Small samples.** NYNJ has about 350 anchored visits per year; 12 NYNJ months have fewer than 30 anchored visits and are not interpreted.
- **Draft** is forward-filled in `dim_vessel` (`visits/ALGORITHM.md`) and is not comparable between 2021 and 2024.
- **Two years only** (2021 and 2024); 2021 is an unusual year for LA_LB, so 2021 vs 2024 is not a trend.

# 6. Conclusions

1. Waiting at anchor is mostly a Houston and Los Angeles phenomenon: about two thirds (HOU) and one quarter to one third (LA_LB) of visits anchored, but only about 10% in NYNJ.
2. Waits in LA_LB were considerably shorter in 2024 than in 2021 (median 43 h against 70 h for anchored visits; share of all visits waiting more than 24 h 15.3% against 24.2%), also in the same calendar months; HOU and NYNJ barely changed.
3. Port and ship length are the factors most associated with waiting; vessel type and time of arrival are not.
4. The estimates depend on the visit reconstruction. The reliability check suggests that waits outside the zones and small harbour craft bias the figures, mainly in NYNJ; Role B should decide on the fixes in `tables/errors_for_role_B.csv` before final figures are quoted.

# Appendix: files

Code `analysis/01–11_*.py` (run in order from `analysis/`, see README); tables `analysis/tables/`; figures `analysis/figures/`; detailed results `results_Q1.md`, `results_Q2_Q3.md`.
