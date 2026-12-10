# Q2 and Q3 - what waiting time is associated with, and 2021 vs 2024 (same months)

All numbers in this file use the **rebuilt** visit table (`ships.gold.fct_port_visit`, 33,962 visits; Role B's fixes after the reliability check). "Waited" means `wait_hours > 0`: a stop of at least 1 h at an anchorage, at sea outside every zone, or both, before berthing. The old table (`fct_port_visit_before_review`) appears only in the sections 'Task 8' and 'Reliability check of visits' (the review was made on it) and in 'Before and after the reliability check', which compares the two tables.

<!-- BEGIN task5_q3 -->
## Task 5 - Q3: 2021 vs 2024 for the same calendar months

**Set-up.** Visits are filtered as in Q1 (`is_partial` excluded, Cargo/Tanker). A visit belongs to the calendar month of its arrival in port-local time. Differences are always **2024 minus 2021**.
January means **Jan 2021 vs Jan 2024** (Jan 2022 is not loaded). Headline = variant (a) all visits; (c) `max_gap_hours <= 6` is the robustness check; (b) `has_gaps = false` is a lower bound only (it removes long visits, see Q1).
Every table names its population: **ALL** = all visits (`wait_hours >= 0`; 0 = the ship went straight to the berth), **WAITED** = only visits with `wait_hours > 0` (a stop of at least 1 h at an anchorage, at sea outside the zones, or both, before berthing).
Tests: two-sided Mann-Whitney U (2024 vs 2021) per port, Holm-adjusted across the three ports within each period and population; effect size = rank-biserial r (positive = 2024 waits longer; |r| < 0.1 negligible, 0.1-0.3 small, 0.3-0.5 medium) and the Hodges-Lehmann shift (median of pairwise differences, approximated with 1,000,000 random pairs, fixed seed);
95% CI of the difference of medians (and of the share above 24 h, in percentage points) by percentile bootstrap, 2000 resamples per group, fixed seed. Groups with fewer than 30 waited visits are marked LOW N and not interpreted.

### Jan, Oct-Dec and full year per port - variant (a) [HEADLINE]

| port   | period    |   year |   visits |   waited |   % waited |   ALL: median h |   ALL: p90 h |   ALL: % >24 h |   WAITED: median h |   WAITED: p90 h |   WAITED: % >24 h | n waited < 30   |
|:-------|:----------|-------:|---------:|---------:|-----------:|----------------:|-------------:|---------------:|-------------------:|----------------:|------------------:|:----------------|
| LA_LB  | Jan       |   2021 |      202 |      112 |       55.4 |            14.1 |        197.6 |           46   |              101.4 |           225.5 |              83   |                 |
| LA_LB  | Jan       |   2024 |      274 |       60 |       21.9 |             0   |         35   |           12   |               34   |           122.8 |              55   |                 |
| LA_LB  | Oct-Dec   |   2021 |      847 |      360 |       42.5 |             0   |        199.5 |           32.5 |               66.5 |           360.7 |              76.4 |                 |
| LA_LB  | Oct-Dec   |   2024 |      832 |      213 |       25.6 |             0   |         40.3 |           13.1 |               25.4 |           136.3 |              51.2 |                 |
| LA_LB  | Full year |   2021 |     3444 |     1852 |       53.8 |             9.7 |        212.5 |           43.3 |               88   |           276.3 |              80.5 |                 |
| LA_LB  | Full year |   2024 |     3395 |      949 |       28   |             0   |         65.5 |           17.8 |               41   |           167.8 |              63.6 |                 |
| HOU    | Jan       |   2021 |      614 |      448 |       73   |            24.2 |        107.4 |           50.2 |               44.4 |           121.1 |              68.8 |                 |
| HOU    | Jan       |   2024 |      827 |      587 |       71   |            21.9 |        101.9 |           47.9 |               37   |           116   |              67.5 |                 |
| HOU    | Oct-Dec   |   2021 |     2402 |     1697 |       70.6 |            20.2 |         98.8 |           46.3 |               37   |           116.5 |              65.5 |                 |
| HOU    | Oct-Dec   |   2024 |     2612 |     1775 |       68   |            20.9 |        105.9 |           47.1 |               41   |           126.8 |              69.3 |                 |
| HOU    | Full year |   2021 |     8955 |     6319 |       70.6 |            21.4 |        110.6 |           47.2 |               38.9 |           132   |              66.9 |                 |
| HOU    | Full year |   2024 |    10477 |     7349 |       70.1 |            23.4 |        116.4 |           49.5 |               43.1 |           137   |              70.5 |                 |
| NYNJ   | Jan       |   2021 |      242 |       67 |       27.7 |             0   |         43.1 |           14.9 |               25.9 |           107.1 |              53.7 |                 |
| NYNJ   | Jan       |   2024 |      265 |       45 |       17   |             0   |         16.3 |            7.2 |               19.4 |            64.8 |              42.2 |                 |
| NYNJ   | Oct-Dec   |   2021 |      938 |      233 |       24.8 |             0   |         32.9 |           12.9 |               25.7 |            92.2 |              51.9 |                 |
| NYNJ   | Oct-Dec   |   2024 |      797 |      167 |       21   |             0   |         27.1 |           10.9 |               25.6 |            73.8 |              52.1 |                 |
| NYNJ   | Full year |   2021 |     3641 |     1057 |       29   |             0   |         39.8 |           14.7 |               24.7 |            88.9 |              50.6 |                 |
| NYNJ   | Full year |   2024 |     3499 |      803 |       22.9 |             0   |         31.6 |           13.1 |               27.7 |            87   |              57.3 |                 |

### Tests 2024 vs 2021 - variant (a) [HEADLINE]

| period    | population   | port   |   median 2021 |   median 2024 | diff of medians (95% CI)   |   HL shift h |   rank-biserial r | MWU p   | Holm p   | diff % >24 h, pp (95% CI)   | diff % waited, pp (95% CI)   | LOW N   |
|:----------|:-------------|:-------|--------------:|--------------:|:---------------------------|-------------:|------------------:|:--------|:---------|:----------------------------|:-----------------------------|:--------|
| Jan       | all          | LA_LB  |          14.1 |           0   | -14.1 (-39.0; 0.0)         |         -5.9 |             -0.39 | <0.001  | <0.001   | -34.0 (-42.0; -26.0)        | -33.5 (-41.8; -24.8)         |         |
| Jan       | all          | HOU    |          24.2 |          21.9 | -2.3 (-8.0; 2.5)           |          0   |             -0.05 | 0.100   | 0.100    | -2.3 (-7.6; 2.7)            | -2.0 (-6.8; 2.6)             |         |
| Jan       | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.12 | 0.002   | 0.004    | -7.7 (-13.3; -2.4)          | -10.7 (-18.0; -3.8)          |         |
| Jan       | waited       | LA_LB  |         101.4 |          34   | -67.4 (-98.3; -42.8)       |        -54.4 |             -0.44 | <0.001  | <0.001   | -28.0 (-42.3; -12.9)        |                              |         |
| Jan       | waited       | HOU    |          44.4 |          37   | -7.4 (-13.8; -0.0)         |         -3.1 |             -0.06 | 0.108   | 0.198    | -1.3 (-6.9; 4.3)            |                              |         |
| Jan       | waited       | NYNJ   |          25.9 |          19.4 | -6.5 (-22.3; 3.6)          |         -6.2 |             -0.18 | 0.099   | 0.198    | -11.5 (-30.1; 7.8)          |                              |         |
| Oct-Dec   | all          | LA_LB  |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.21 | <0.001  | <0.001   | -19.4 (-23.2; -15.6)        | -16.9 (-21.2; -12.6)         |         |
| Oct-Dec   | all          | HOU    |          20.2 |          20.9 | 0.7 (-2.2; 3.0)            |          0   |             -0    | 0.764   | 0.764    | 0.8 (-1.9; 3.6)             | -2.7 (-5.3; -0.1)            |         |
| Oct-Dec   | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.04 | 0.040   | 0.080    | -2.0 (-5.0; 0.8)            | -3.9 (-7.7; 0.0)             |         |
| Oct-Dec   | waited       | LA_LB  |          66.5 |          25.4 | -41.1 (-56.5; -25.4)       |        -29.4 |             -0.35 | <0.001  | <0.001   | -25.2 (-33.2; -17.5)        |                              |         |
| Oct-Dec   | waited       | HOU    |          37   |          41   | 4.0 (0.6; 7.2)             |          2.4 |              0.05 | 0.019   | 0.038    | 3.8 (0.8; 6.9)              |                              |         |
| Oct-Dec   | waited       | NYNJ   |          25.7 |          25.6 | -0.1 (-7.5; 7.2)           |         -2.1 |             -0.06 | 0.278   | 0.278    | 0.2 (-9.9; 10.2)            |                              |         |
| Full year | all          | LA_LB  |           9.7 |           0   | -9.7 (-12.9; -6.8)         |          0   |             -0.3  | <0.001  | <0.001   | -25.5 (-27.6; -23.5)        | -25.8 (-28.0; -23.6)         |         |
| Full year | all          | HOU    |          21.4 |          23.4 | 1.9 (0.6; 3.4)             |          0   |              0.02 | 0.029   | 0.029    | 2.3 (0.9; 3.7)              | -0.4 (-1.7; 0.9)             |         |
| Full year | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.06 | <0.001  | <0.001   | -1.5 (-3.2; -0.0)           | -6.1 (-8.1; -4.0)            |         |
| Full year | waited       | LA_LB  |          88   |          41   | -47.0 (-55.1; -39.4)       |        -32.4 |             -0.3  | <0.001  | <0.001   | -16.9 (-20.5; -13.4)        |                              |         |
| Full year | waited       | HOU    |          38.9 |          43.1 | 4.1 (2.6; 6.1)             |          2.4 |              0.04 | <0.001  | <0.001   | 3.6 (2.1; 5.1)              |                              |         |
| Full year | waited       | NYNJ   |          24.7 |          27.7 | 3.0 (0.2; 5.8)             |          1   |              0.03 | 0.305   | 0.305    | 6.7 (1.9; 11.3)             |                              |         |

### Same tests - variant (c) [robustness check]

| period    | population   | port   |   median 2021 |   median 2024 | diff of medians (95% CI)   |   HL shift h |   rank-biserial r | MWU p   | Holm p   | diff % >24 h, pp (95% CI)   | diff % waited, pp (95% CI)   | LOW N   |
|:----------|:-------------|:-------|--------------:|--------------:|:---------------------------|-------------:|------------------:|:--------|:---------|:----------------------------|:-----------------------------|:--------|
| Jan       | all          | LA_LB  |           4.1 |           0   | -4.1 (-17.6; 0.0)          |          0   |             -0.34 | <0.001  | <0.001   | -28.4 (-36.6; -20.3)        | -29.2 (-38.2; -20.4)         |         |
| Jan       | all          | HOU    |          24.2 |          20.1 | -4.1 (-9.6; 1.8)           |          0   |             -0.07 | 0.025   | 0.025    | -3.4 (-8.7; 2.0)            | -3.0 (-7.7; 1.9)             |         |
| Jan       | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.12 | 0.001   | 0.002    | -8.0 (-13.6; -2.7)          | -11.2 (-18.5; -4.3)          |         |
| Jan       | waited       | LA_LB  |          89.3 |          33.2 | -56.1 (-90.5; -31.3)       |        -44.7 |             -0.4  | <0.001  | <0.001   | -24.7 (-40.4; -10.1)        |                              |         |
| Jan       | waited       | HOU    |          44.4 |          35.4 | -9.0 (-14.7; -2.2)         |         -4.2 |             -0.08 | 0.034   | 0.069    | -2.0 (-7.7; 3.5)            |                              |         |
| Jan       | waited       | NYNJ   |          25.9 |          19.4 | -6.5 (-20.7; 3.6)          |         -6.7 |             -0.2  | 0.076   | 0.076    | -11.9 (-30.8; 7.2)          |                              |         |
| Oct-Dec   | all          | LA_LB  |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.21 | <0.001  | <0.001   | -19.4 (-23.3; -15.6)        | -16.7 (-21.2; -12.1)         |         |
| Oct-Dec   | all          | HOU    |          20.2 |          20   | -0.1 (-2.9; 2.1)           |          0   |             -0.02 | 0.313   | 0.313    | 0.1 (-2.5; 2.9)             | -3.0 (-5.6; -0.4)            |         |
| Oct-Dec   | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.03 | 0.103   | 0.206    | -1.2 (-4.1; 1.9)            | -3.2 (-7.1; 0.6)             |         |
| Oct-Dec   | waited       | LA_LB  |          64.6 |          22.4 | -42.2 (-57.8; -27.5)       |        -31.2 |             -0.38 | <0.001  | <0.001   | -27.3 (-35.9; -19.2)        |                              |         |
| Oct-Dec   | waited       | HOU    |          37   |          39.5 | 2.5 (-0.7; 5.8)            |          1.5 |              0.03 | 0.141   | 0.282    | 3.0 (0.0; 6.0)              |                              |         |
| Oct-Dec   | waited       | NYNJ   |          24.5 |          25.7 | 1.2 (-5.9; 8.0)            |         -1.1 |             -0.04 | 0.558   | 0.558    | 2.0 (-7.7; 12.3)            |                              |         |
| Full year | all          | LA_LB  |           7.7 |           0   | -7.7 (-10.4; -5.0)         |          0   |             -0.29 | <0.001  | <0.001   | -24.4 (-26.5; -22.3)        | -24.9 (-27.2; -22.8)         |         |
| Full year | all          | HOU    |          21.4 |          23   | 1.7 (0.2; 3.2)             |          0   |              0.01 | 0.093   | 0.093    | 2.0 (0.6; 3.5)              | -0.6 (-1.8; 0.7)             |         |
| Full year | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.06 | <0.001  | <0.001   | -1.3 (-2.9; 0.3)            | -5.9 (-8.0; -3.9)            |         |
| Full year | waited       | LA_LB  |          84.7 |          40.5 | -44.2 (-52.2; -35.5)       |        -30.4 |             -0.29 | <0.001  | <0.001   | -16.4 (-20.2; -13.0)        |                              |         |
| Full year | waited       | HOU    |          38.8 |          42.7 | 3.9 (2.1; 5.6)             |          2.1 |              0.04 | <0.001  | <0.001   | 3.4 (1.8; 5.0)              |                              |         |
| Full year | waited       | NYNJ   |          24   |          27.2 | 3.3 (0.6; 5.7)             |          1.1 |              0.03 | 0.241   | 0.241    | 7.1 (2.5; 11.9)             |                              |         |

Variant (b) (lower bound only) is in `tables/q3_tests.csv` and `tables/q3_periods.csv`; it is drawn as the triangles in `figures/q3_period_summary.png`.

### Months with too few waited visits (< 30) in variant (a)

No port-month has fewer than 30 visits that waited (the smallest is NYNJ Jan 2024 with n = 45), so no month is left out. NYNJ has the smallest samples (Oct-Dec: 233 and 167 visits that waited in 2021 and 2024), so its monthly intervals are wide.

### Visits removed by the `is_partial` rule (affects January and December of both years)

| port_area   |   year |   partial_visits |   of_which_waited |   in_Jan_or_Dec_arrival |
|:------------|-------:|-----------------:|------------------:|------------------------:|
| HOU         |   2021 |              156 |                84 |                     154 |
| HOU         |   2024 |              192 |               104 |                     190 |
| LA_LB       |   2021 |               87 |                37 |                      86 |
| LA_LB       |   2024 |               56 |                17 |                      55 |
| NYNJ        |   2021 |               27 |                12 |                      27 |
| NYNJ        |   2024 |               33 |                 8 |                      31 |

### Figures

- `figures/q3_monthly_median_a_all.png` (and `_c_gap_le6.png`): per port, monthly median wait of WAITED visits (top) and monthly share of ALL visits waiting more than 24 h (bottom), 2021 dashed vs 2024 solid, bootstrap 95% CI bands.
- `figures/q3_difference_a_all.png` (and `_c_gap_le6.png`): per port and month, difference 2024 - 2021 with bootstrap 95% CI (median wait of waited visits; share of all visits above 24 h).
- `figures/q3_period_summary.png`: difference of medians for Jan, Oct-Dec and full year, variants a / c / b.

### Answer to Q3 (plain language; associations, not causes)

1. **LA_LB: shorter waits in the same months of 2024.** Among visits that waited the median wait was 101 h in Jan 2021 and 34 h in Jan 2024 (difference -67 h, 95% CI -98.3 to -42.8; Holm p <0.001, r = -0.44, n = 112 / 60),
   and 66 h vs 25 h in Oct-Dec (-41 h, CI -56.5 to -25.4; Holm p <0.001, r = -0.35). Over the full year it is 88 h vs 41 h (-47 h, CI -55.1 to -39.4).
   The share of ALL visits waiting more than 24 h fell by 19.4 pp in Oct-Dec (CI -23.2 to -15.6) and by 34.0 pp in January (CI -42.0 to -26.0).
   The share of all visits that waited also fell: -33.5 pp in January (CI -41.8 to -24.8) and -16.9 pp in Oct-Dec (CI -21.2 to -12.6), so the 2024 difference is both fewer ships waiting and shorter waits among those that waited.
   The monthly picture (figure) shows the largest gaps in Aug and Sep, when the 2021 queue peaked. Months where the interval of the monthly difference is below 0: Jan, Feb, Mar, Apr, Jul, Aug, Sep, Oct, Dec; months where it includes 0: May, Jun, Nov.
2. **HOU: small differences, mixed in sign.** In Oct-Dec the median of visits that waited is 37.0 h (2021) vs 41.0 h (2024), difference +4.0 h (CI 0.6 to 7.2; Holm p = 0.038); in January 44.4 vs 37.0 h (-7.4 h, CI -13.8 to -0.0; Holm p = 0.198).
   Over the full year the waits of visits that waited are +4.1 h longer in 2024 (CI 2.6 to 6.1; Holm p <0.001) but the effect size is negligible (r = 0.04, HL shift +2.4 h), and the pattern is mixed across months (months where the interval of the monthly difference is below 0: Jan, Feb; above 0: Apr, May, Jul, Aug, Sep; includes 0: Mar, Jun, Oct, Nov, Dec).
   The share of all visits that waited changed by -2.7 pp in Oct-Dec 2024 (CI -5.3 to -0.1) and by -0.4 pp over the year (CI -1.7 to 0.9; the interval includes 0).
3. **NYNJ: a small, uncertain increase of the wait over the full year, none in Oct-Dec, and fewer ships waiting; little data.** Full-year median of visits that waited 24.7 vs 27.7 h (diff +3.0 h, CI 0.2 to 5.8, but the Mann-Whitney test is not significant, Holm p 0.305, r = 0.03); Oct-Dec 25.7 vs 25.6 h (diff -0.1 h, CI -7.5 to 7.2, n = 233 / 167).
   January has 67 / 45 visits that waited (25.9 vs 19.4 h, diff -6.5 h, CI -22.3 to 3.6), a small sample. The share of all visits that waited was lower in 2024 over the full year (-6.1 pp, CI -8.1 to -4.0). Months where the interval of the monthly difference is below 0: Dec; above 0: Jul. "No detectable difference" is not "no difference": the intervals are wide.
4. **Robustness to gap handling.** Variant (c) gives the same picture (LA_LB Oct-Dec 65 -> 22 h; full year 85 -> 40 h). Conclusions (significant after Holm at 5%) that differ between (a) and (c): HOU Jan all-visits (Holm p: a = 0.100, c = 0.025); HOU Oct-Dec waited-visits (Holm p: a = 0.038, c = 0.282); HOU Full year all-visits (Holm p: a = 0.029, c = 0.093).
   The lower bound (b) shrinks the LA_LB difference to -17 h in Oct-Dec (CI -27.3 to -6.8) and -12 h over the full year (CI -16.9 to -4.7; the interval excludes 0), because it removes long visits, which are commoner among the 2021 visits. So LA_LB being shorter in 2024 holds in direction in every variant, but the size is uncertain.

### Limitations (Q3)

- Visits that are close in time are correlated (same weather, same congestion episode, same vessel returning), so the p-values and bootstrap intervals, which treat visits as independent, are **optimistic** (too narrow). The monthly intervals are not adjusted for the 36 comparisons per figure: a few intervals excluding 0 are expected by chance.
- Waiting time is estimated from GPS: `wait_hours` runs from the first stop of the visit (at an anchorage or at sea outside every zone, at <= 1 kn for at least 1 h) to the first stop at the berth, so it includes the trip from the waiting place to the berth (median 1-5 h); there are no official timestamps to validate it. HOU includes Texas City, Galveston and Freeport; container ships and bulk carriers cannot be separated.
- January and December values are affected by the `is_partial` exclusion (see the table above): visits already waiting on 1 Jan, or not finished on 31 Dec, are dropped in both years, which biases January waits downward more in a year with a large queue (LA_LB 2021). The January LA_LB difference is therefore probably understated, not overstated, but this was not quantified.
- Waiting at sea is counted only inside the area of the data (about 30 nm around each port). From mid-November 2021 Los Angeles held ships much further offshore (Role B, `visits/ALGORITHM.md`); those waits are not visible, so late-2021 waits in LA_LB are still under-estimated and the LA_LB 2021-2024 difference is probably understated, which is the same direction as the `is_partial` effect. Not quantified.
- Possible split calls are not merged (`hours_since_prev_visit` flags them), so a wait that follows a berth shift is counted as a wait of its own visit.
- `draft_before` and `draft_after` are not comparable between 2021 and 2024 (see Task 7), so no result here uses draft.
- Jan 2021 vs Jan 2024 and Oct-Dec compare two single years; a difference between two years is associated with many things (cargo mix, vessel schedules, weather, AIS coverage, the quality of the visit reconstruction) that are not separated here.
- Waited-only statistics condition on having waited, and the share that waited differs between years (LA_LB January, HOU), so the waited populations of 2021 and 2024 are not exactly comparable; the ALL-visits statistics are shown next to them for that reason.
- NYNJ has the smallest samples (45-117 visits that waited per month); its monthly intervals are wide and single months should not be interpreted.
<!-- END task5_q3 -->

<!-- BEGIN task6_q2 -->
## Task 6 - Q2: what is waiting time associated with?

**Population: visits that waited only** (`wait_hours > 0`; 18,329 visits in variant a, 17,870 in variant c), is_partial excluded, Cargo/Tanker, 2021 and 2024 pooled. Month, day of week and hour are those of `arrival_ts` in the **port's local time** (for a visit that waited, the start of waiting: at an anchorage or at sea).
Scopes: all ports pooled, and each port alone (port is confounded with vessel type and length: the share of Cargo among waited visits is 63% in LA_LB, 19% in HOU and 38% in NYNJ).
**Length classes** (AIS `length`, missing for 332 waited visits, which are dropped for that factor only): <150, 150-199, 200-249, 250-299, >=300 m. Chosen from the data: the length distribution of waited visits (median 183 m, quartiles 174 / 230 m) is bimodal with a sharp peak at about 175-190 m and a second mode at about 225-240 m (12.5 m histogram bins), a trough between them and a thin tail above 300 m (1306 visits);
round 50 m edges keep the 175-200 m peak in one class, keep every class above 500 visits in the pooled data, and approximate common ship-size classes (not an exact mapping: AIS length is only a proxy for ship class).
**Tests.** Kruskal-Wallis per factor and scope; effect size epsilon squared = H (n + 1) / (n^2 - 1) (rules of thumb: < 0.01 negligible, < 0.08 weak, < 0.26 moderate, above relatively strong); the Holm p-value in the table is Holm-adjusted across all 25 Kruskal-Wallis tests of the variant; post-hoc = pairwise Mann-Whitney U with Holm correction within each factor and scope (rank-biserial r reported); group medians have 95% percentile-bootstrap CIs (2000 resamples, fixed seed).
Groups with fewer than 30 visits are left out of that factor and scope.
**All p-values and CIs treat visits as independent. Visits that are close in time are correlated (the same weather, queue or vessel), so they are too small / too narrow ("optimistic"). With 18,329 visits almost any difference is "significant", so the effect sizes matter more than the p-values.**

### Kruskal-Wallis and effect sizes - WAITED visits, variant (a) headline and (c) robustness

| factor       | scope   |   groups tested |   n visits (a) |   H (a) | Holm p (a)   |   epsilon^2 (a) | effect (a)   | Holm p (c)   |   epsilon^2 (c) | effect (c)   |
|:-------------|:--------|----------------:|---------------:|--------:|:-------------|----------------:|:-------------|:-------------|----------------:|:-------------|
| port         | ALL     |               3 |          18329 |   672.8 | <0.001       |          0.0367 | weak         | <0.001       |          0.0345 | weak         |
| vessel_type  | ALL     |               2 |          18329 |     1   | 1.000        |          0.0001 | negligible   | 1.000        |          0      | negligible   |
| vessel_type  | LA_LB   |               2 |           2801 |    73.8 | <0.001       |          0.0263 | weak         | <0.001       |          0.0236 | weak         |
| vessel_type  | HOU     |               2 |          13668 |    76.7 | <0.001       |          0.0056 | negligible   | <0.001       |          0.0056 | negligible   |
| vessel_type  | NYNJ    |               2 |           1860 |     9.2 | 0.024        |          0.0049 | negligible   | 0.032        |          0.005  | negligible   |
| length_class | ALL     |               5 |          17997 |   265.8 | <0.001       |          0.0148 | weak         | <0.001       |          0.0139 | weak         |
| length_class | LA_LB   |               5 |           2756 |   189.1 | <0.001       |          0.0686 | weak         | <0.001       |          0.0668 | weak         |
| length_class | HOU     |               5 |          13407 |   102.8 | <0.001       |          0.0077 | negligible   | <0.001       |          0.0081 | negligible   |
| length_class | NYNJ    |               5 |           1834 |     7.7 | 0.715        |          0.0042 | negligible   | 1.000        |          0.004  | negligible   |
| month        | ALL     |              12 |          18329 |   114.4 | <0.001       |          0.0062 | negligible   | <0.001       |          0.0066 | negligible   |
| month        | LA_LB   |              12 |           2801 |   119.9 | <0.001       |          0.0428 | weak         | <0.001       |          0.0423 | weak         |
| month        | HOU     |              12 |          13668 |   109.5 | <0.001       |          0.008  | negligible   | <0.001       |          0.0085 | negligible   |
| month        | NYNJ    |              12 |           1860 |    18.2 | 0.617        |          0.0098 | negligible   | 1.000        |          0.0075 | negligible   |
| day_of_week  | ALL     |               7 |          18329 |     7.9 | 1.000        |          0.0004 | negligible   | 1.000        |          0.0004 | negligible   |
| day_of_week  | LA_LB   |               7 |           2801 |     7   | 1.000        |          0.0025 | negligible   | 1.000        |          0.0027 | negligible   |
| day_of_week  | HOU     |               7 |          13668 |     2.6 | 1.000        |          0.0002 | negligible   | 1.000        |          0.0002 | negligible   |
| day_of_week  | NYNJ    |               7 |           1860 |     6.5 | 1.000        |          0.0035 | negligible   | 1.000        |          0.0028 | negligible   |
| hour         | ALL     |              24 |          18329 |    85.5 | <0.001       |          0.0047 | negligible   | <0.001       |          0.0049 | negligible   |
| hour         | LA_LB   |              24 |           2801 |    33.8 | 0.616        |          0.0121 | weak         | 0.258        |          0.014  | weak         |
| hour         | HOU     |              24 |          13668 |    74.9 | <0.001       |          0.0055 | negligible   | <0.001       |          0.0059 | negligible   |
| hour         | NYNJ    |              24 |           1860 |    59.7 | <0.001       |          0.0321 | weak         | 0.002        |          0.0315 | weak         |
| hour_block   | ALL     |               6 |          18329 |    41.9 | <0.001       |          0.0023 | negligible   | <0.001       |          0.0024 | negligible   |
| hour_block   | LA_LB   |               6 |           2801 |     5.8 | 1.000        |          0.0021 | negligible   | 1.000        |          0.0027 | negligible   |
| hour_block   | HOU     |               6 |          13668 |    53.1 | <0.001       |          0.0039 | negligible   | <0.001       |          0.0042 | negligible   |
| hour_block   | NYNJ    |               6 |           1860 |    41.6 | <0.001       |          0.0224 | weak         | <0.001       |          0.0214 | weak         |

### Group medians (hours, 95% bootstrap CI) - WAITED visits, variant (a)

**Port** (all ports pooled)

| port   | All ports                 | LA_LB    | HOU      | NYNJ     |
|:--------|:--------------------------|:---------|:---------|:---------|
| LA_LB   | 68.3 (63.6-72.2), n=2801  | (n < 30) | (n < 30) | (n < 30) |
| HOU     | 41.1 (40.3-42.0), n=13668 | (n < 30) | (n < 30) | (n < 30) |
| NYNJ    | 26.3 (24.9-27.6), n=1860  | (n < 30) | (n < 30) | (n < 30) |

**Vessel type**

| group   | All ports                 | LA_LB                    | HOU                       | NYNJ                     |
|:--------|:--------------------------|:-------------------------|:--------------------------|:-------------------------|
| Cargo   | 41.8 (40.1-43.9), n=5050  | 85.1 (77.2-90.7), n=1760 | 35.3 (33.3-37.1), n=2587  | 23.4 (21.3-25.7), n=703  |
| Tanker  | 41.3 (40.4-42.2), n=13279 | 50.0 (45.9-53.7), n=1041 | 42.5 (41.5-43.6), n=11081 | 27.8 (26.2-29.9), n=1157 |

**Length class**

| group     | All ports                | LA_LB                     | HOU                      | NYNJ                    |
|:----------|:-------------------------|:--------------------------|:-------------------------|:------------------------|
| <150 m    | 34.7 (33.1-36.2), n=2975 | 32.2 (21.1-50.7), n=59    | 35.2 (33.4-36.7), n=2787 | 24.1 (18.6-33.1), n=129 |
| 150-199 m | 39.6 (38.6-40.7), n=8238 | 37.7 (33.9-41.5), n=826   | 42.3 (40.9-43.6), n=6474 | 26.8 (25.3-28.6), n=938 |
| 200-249 m | 45.1 (43.1-47.0), n=3200 | 67.5 (57.1-79.7), n=462   | 45.3 (43.1-47.7), n=2389 | 27.8 (23.7-31.4), n=349 |
| 250-299 m | 45.7 (43.3-48.0), n=2278 | 83.5 (72.2-90.0), n=665   | 39.9 (37.6-42.9), n=1436 | 28.2 (23.6-33.2), n=177 |
| >=300 m   | 61.4 (56.2-68.0), n=1306 | 102.7 (94.4-114.3), n=744 | 45.7 (40.7-49.3), n=321  | 22.5 (19.3-28.6), n=241 |

**Hour of arrival, 4-hour blocks (port local time)**

| group   | All ports                | LA_LB                   | HOU                      | NYNJ                    |
|:--------|:-------------------------|:------------------------|:-------------------------|:------------------------|
| 00-03   | 40.9 (39.0-42.8), n=2247 | 70.8 (52.6-96.1), n=280 | 42.4 (40.3-44.3), n=1712 | 20.4 (15.8-25.3), n=255 |
| 04-07   | 39.5 (38.1-41.9), n=3201 | 72.1 (63.7-80.2), n=789 | 37.0 (35.5-38.7), n=2109 | 21.5 (16.6-24.4), n=303 |
| 08-11   | 38.4 (36.2-40.6), n=3520 | 65.8 (53.6-73.7), n=491 | 37.8 (35.5-40.3), n=2622 | 25.8 (22.6-29.0), n=407 |
| 12-15   | 42.8 (40.5-44.9), n=3263 | 61.2 (50.9-70.6), n=476 | 43.5 (40.7-45.4), n=2425 | 27.7 (24.7-30.6), n=362 |
| 16-19   | 44.9 (43.0-46.4), n=3231 | 76.0 (64.1-85.8), n=414 | 44.7 (42.7-46.2), n=2530 | 31.7 (27.1-37.0), n=287 |
| 20-23   | 40.9 (39.4-43.0), n=2867 | 63.7 (55.5-78.6), n=351 | 41.2 (39.2-43.4), n=2270 | 31.2 (26.8-33.7), n=246 |

**Day of week of arrival (port local time)**

| group   | All ports                | LA_LB                   | HOU                      | NYNJ                    |
|:--------|:-------------------------|:------------------------|:-------------------------|:------------------------|
| Mon     | 40.8 (38.8-42.9), n=2781 | 64.6 (50.7-73.6), n=513 | 40.3 (38.3-42.4), n=1985 | 25.8 (21.4-27.7), n=283 |
| Tue     | 40.8 (39.1-42.8), n=2575 | 71.9 (60.9-76.7), n=371 | 40.1 (38.4-41.8), n=1928 | 27.9 (24.0-32.3), n=276 |
| Wed     | 40.1 (38.2-42.6), n=2600 | 57.2 (48.0-69.2), n=364 | 40.1 (37.7-43.1), n=1992 | 27.8 (24.2-31.7), n=244 |
| Thu     | 41.9 (40.0-44.1), n=2704 | 77.5 (64.3-86.7), n=468 | 41.8 (39.6-44.0), n=1975 | 24.0 (21.3-28.2), n=261 |
| Fri     | 40.3 (38.5-42.7), n=2621 | 61.7 (51.7-77.1), n=365 | 40.8 (39.1-43.2), n=1991 | 23.6 (19.7-27.9), n=265 |
| Sat     | 44.3 (41.5-46.2), n=2529 | 76.8 (65.1-88.5), n=359 | 42.4 (39.9-45.2), n=1906 | 31.0 (27.9-35.4), n=264 |
| Sun     | 42.4 (40.3-45.1), n=2519 | 65.9 (57.6-79.0), n=361 | 42.4 (40.3-45.5), n=1891 | 24.1 (21.4-28.4), n=267 |

**Month of arrival (port local time; 2021 and 2024 pooled)**

| group   | All ports                | LA_LB                     | HOU                      | NYNJ                    |
|:--------|:-------------------------|:--------------------------|:-------------------------|:------------------------|
| Jan     | 40.2 (37.0-44.3), n=1319 | 69.3 (54.2-89.1), n=172   | 39.6 (36.8-44.3), n=1035 | 23.6 (17.7-29.5), n=112 |
| Feb     | 44.5 (41.3-48.5), n=1315 | 95.1 (57.2-125.2), n=194  | 46.0 (42.3-50.7), n=993  | 22.3 (18.4-27.4), n=128 |
| Mar     | 46.0 (42.4-48.8), n=1509 | 64.2 (50.7-83.0), n=224   | 45.5 (42.1-49.7), n=1119 | 24.0 (19.9-30.6), n=166 |
| Apr     | 38.8 (35.9-41.5), n=1475 | 79.4 (65.0-89.2), n=247   | 36.0 (32.9-38.7), n=1061 | 29.4 (25.2-32.6), n=167 |
| May     | 44.2 (41.6-46.4), n=1707 | 53.9 (41.6-66.5), n=272   | 45.5 (42.3-48.7), n=1224 | 27.1 (22.6-33.9), n=211 |
| Jun     | 40.4 (38.5-43.3), n=1531 | 62.1 (51.3-76.9), n=242   | 40.5 (38.4-43.5), n=1145 | 28.2 (22.0-31.0), n=144 |
| Jul     | 47.3 (44.2-50.6), n=1607 | 63.3 (55.1-73.0), n=249   | 47.3 (44.1-51.3), n=1209 | 27.8 (22.3-31.6), n=149 |
| Aug     | 41.2 (38.7-45.0), n=1767 | 120.9 (95.8-139.9), n=338 | 38.8 (35.9-41.8), n=1228 | 24.5 (20.4-28.6), n=201 |
| Sep     | 41.0 (38.2-44.4), n=1654 | 87.4 (67.2-101.9), n=290  | 38.3 (36.0-41.3), n=1182 | 32.2 (25.9-35.6), n=182 |
| Oct     | 41.5 (39.6-44.5), n=1641 | 60.9 (48.5-80.2), n=261   | 40.5 (38.0-42.8), n=1252 | 32.0 (25.0-43.3), n=128 |
| Nov     | 38.4 (35.5-41.3), n=1498 | 48.6 (36.6-67.2), n=181   | 39.6 (36.8-43.8), n=1176 | 21.6 (18.7-25.8), n=141 |
| Dec     | 34.3 (32.1-36.9), n=1306 | 25.6 (20.8-35.2), n=131   | 36.8 (33.8-39.1), n=1044 | 25.9 (19.7-31.8), n=131 |

(The hourly table, 24 groups, is in `tables/q2_group_medians.csv`.)

### Post-hoc pairwise comparisons - variant (a)

| scope   | factor       |   pairs |   significant (Holm < 0.05) | largest significant contrast                       |
|:--------|:-------------|--------:|----------------------------:|:---------------------------------------------------|
| ALL     | port         |       3 |                           3 | LA_LB (68.3 h) vs NYNJ (26.3 h), r = 0.40          |
| ALL     | vessel_type  |       1 |                           0 | -                                                  |
| ALL     | length_class |      10 |                           9 | <150 m (34.7 h) vs >=300 m (61.4 h), r = -0.26     |
| ALL     | month        |      66 |                          20 | 7 (47.3 h) vs 12 (34.3 h), r = 0.19                |
| ALL     | day_of_week  |      21 |                           0 | -                                                  |
| ALL     | hour         |     276 |                          13 | 2 (38.2 h) vs 19 (46.3 h), r = -0.14               |
| ALL     | hour_block   |      15 |                           6 | 08-11 (38.4 h) vs 16-19 (44.9 h), r = -0.08        |
| LA_LB   | vessel_type  |       1 |                           1 | Cargo (85.1 h) vs Tanker (50.0 h), r = 0.19        |
| LA_LB   | length_class |      10 |                           7 | 150-199 m (37.7 h) vs >=300 m (102.7 h), r = -0.38 |
| LA_LB   | month        |      66 |                          21 | 8 (120.9 h) vs 12 (25.6 h), r = 0.52               |
| LA_LB   | day_of_week  |      21 |                           0 | -                                                  |
| LA_LB   | hour         |     276 |                           0 | -                                                  |
| LA_LB   | hour_block   |      15 |                           0 | -                                                  |
| HOU     | vessel_type  |       1 |                           1 | Cargo (35.3 h) vs Tanker (42.5 h), r = -0.11       |
| HOU     | length_class |      10 |                           6 | <150 m (35.2 h) vs 200-249 m (45.3 h), r = -0.16   |
| HOU     | month        |      66 |                          20 | 7 (47.3 h) vs 12 (36.8 h), r = 0.18                |
| HOU     | day_of_week  |      21 |                           0 | -                                                  |
| HOU     | hour         |     276 |                           7 | 5 (36.7 h) vs 18 (46.0 h), r = -0.15               |
| HOU     | hour_block   |      15 |                           8 | 04-07 (37.0 h) vs 16-19 (44.7 h), r = -0.11        |
| NYNJ    | vessel_type  |       1 |                           1 | Cargo (23.4 h) vs Tanker (27.8 h), r = -0.08       |
| NYNJ    | length_class |      10 |                           0 | -                                                  |
| NYNJ    | month        |      66 |                           0 | -                                                  |
| NYNJ    | day_of_week  |      21 |                           0 | -                                                  |
| NYNJ    | hour         |     276 |                           0 | -                                                  |
| NYNJ    | hour_block   |      15 |                           8 | 00-03 (20.4 h) vs 20-23 (31.2 h), r = -0.23        |

(All pairs are in `tables/q2_posthoc.csv`.)

### Do the conclusions change in variant (c)?

Rows where the significance (Holm p < 0.05) or the effect-size class differs between (a) and (c): none. In every other row both variants agree; see the table for the numbers.

### Figures

`figures/q2_port.png`, `q2_vessel_type.png`, `q2_length_class.png`, `q2_month.png`, `q2_day_of_week.png`, `q2_hour.png` (median with bootstrap 95% CI per group; panels = all ports and each port; the title of each panel shows the Kruskal-Wallis effect size), and `q2_effect_sizes.png` (epsilon squared of every factor and scope, variants a and c).

### Answer to Q2 (plain language; associations, not causes)

1. **Port is the factor most strongly associated with how long the ships that waited wait**: median 68 h in LA_LB, 41 h in HOU and 26 h in NYNJ (epsilon squared 0.037, weak; LA_LB vs NYNJ r = 0.40).
2. **Bigger ships wait longer, most clearly in LA_LB.** In LA_LB the median rises from 32 h for ships under 150 m to 103 h for ships of 300 m or more (epsilon squared 0.07, weak; largest contrast r = 0.38).
   In HOU the same direction is negligible (35 -> 46 h, epsilon squared 0.008); in NYNJ the length classes do not differ (24 h under 150 m vs 22 h at 300 m or more, epsilon squared 0.004; no pair significant after Holm). The visit table cannot say why (for example berth or channel restrictions for large ships, or ship type).
3. **Cargo vs Tanker is not associated with the wait when all ports are pooled** (medians 41.8 vs 41.3 h, epsilon squared 0.0001, negligible). In LA_LB cargo ships wait longer (85 vs 50 h, epsilon squared 0.026, weak), but LA_LB cargo ships are also larger (median length 268 m vs 228 m for tankers), so type and size are mixed up and were not separated here.
4. **Month: a weak association, mostly in LA_LB** (epsilon squared 0.043; median 121 h for August vs 26 h for December), which is consistent with the August 2021 queue peak seen in Q1 (years are pooled here, so month and year are mixed; see Q3 for same-month comparisons). In HOU and when all ports are pooled the month effect is negligible (0.008 and 0.006).
5. **Day of week is not associated with the wait** (epsilon squared <= 0.004 in every scope; no pair significant after Holm).
6. **Hour of arrival: negligible to weak.** Pooled epsilon squared is 0.005 (24 groups) / 0.002 (4-hour blocks). Ships arriving at 16-19 h local time waited a little longer than those arriving at 08-11 h (44.9 vs 38.4 h; r = 0.08), a small difference. LA_LB and NYNJ hourly estimates are very noisy.
7. **Robustness:** the epsilon-squared values of variants (a) and (c) differ by at most 0.003 in any of the 25 factor/scope rows, and the rows whose significance or effect class changes are: none.

### Limitations (Q2)

- Associations only: factors are analysed one at a time (marginally), not jointly; port, vessel type, length and year are related to each other. Only the within-port scopes partly separate them. No adjustment, no causal claims.
- The p-values and bootstrap intervals are optimistic because the visits are autocorrelated (see above); "significant" mostly means "n is large". Judge by effect size and by the group medians.
- Waiting time is estimated from GPS; there are no official timestamps. Container ships and bulk carriers cannot be separated; length is only a proxy for ship class; HOU includes Texas City, Galveston and Freeport.
- Only visits that waited are analysed: the share of ships that waited at all (the other half of "does a ship wait") is not modelled here. `wait_hours` includes the trip from the waiting place to the berth (median 1-5 h).
- Hour and weekday are of the *start of the wait* (arrival_ts) in local time, not of the berthing; daylight-saving shifts are handled by the time-zone conversion.
- NYNJ has the fewest visits that waited (1,860); its hourly and length estimates are noisy.
<!-- END task6_q2 -->

<!-- BEGIN task7_draft_berth -->
## Task 7 - Draft and berth (short version)

**Population: ALL visits (waited or not)** that have the stated fields; is_partial excluded, Cargo/Tanker. Berth time = `berth_hours_w` (winsorized at the 99th percentile, 258 h); medians and Spearman correlations do not depend on the cap.

### Draft before vs after: how many visits have both?

Visits with both `draft_before` and `draft_after`: **14,762 of 16,040 in 2021 (92.0%) and 17,317 of 17,371 in 2024 (99.7%)**
(32,079 in total). By port and year:

| port   |   year |   visits |   visits with both drafts |   share of visits (%) |
|:-------|-------:|---------:|--------------------------:|----------------------:|
| HOU    |   2021 |     8955 |                      8116 |                  90.6 |
| HOU    |   2024 |    10477 |                     10453 |                  99.8 |
| LA_LB  |   2021 |     3444 |                      3251 |                  94.4 |
| LA_LB  |   2024 |     3395 |                      3395 |                 100   |
| NYNJ   |   2021 |     3641 |                      3395 |                  93.2 |
| NYNJ   |   2024 |     3499 |                      3469 |                  99.1 |

Coverage is lowest for HOU 2021 (90.6%) and highest for LA_LB 2024 (100.0%). The draft is a field entered by the crew in the AIS message, not measured, and is often not updated; the Role A notes say it is filled in only for part of the raw positions.
Visits without both drafts may differ systematically from those with both, so the results below describe the visits with both drafts, not all visits.

### Did the draft change during the visit?

Status uses my threshold of 0.5 m (sensitivity: the 1 m version is in `tables/q7_draft_by_port_type.csv`): draft decreased = ship probably unloaded, increased = ship probably loaded. Shown per year (the two years behave very differently, see below); pooled rows and Wilcoxon signed-rank p-values are in the CSV.

| port   | vessel type   |   year |   visits with both drafts |   median draft before (m) |   median draft after (m) |   median change (m) |   % decreased (> 0.5 m) |   % increased (> 0.5 m) |   % no clear change |
|:-------|:--------------|-------:|--------------------------:|--------------------------:|-------------------------:|--------------------:|------------------------:|------------------------:|--------------------:|
| HOU    | Cargo         |   2021 |                      2846 |                      10.2 |                     10.2 |                 0   |                     6.6 |                     5.9 |                87.4 |
| HOU    | Cargo         |   2024 |                      3046 |                       8.7 |                      8.7 |                 0   |                    20.4 |                    20.9 |                58.6 |
| HOU    | Tanker        |   2021 |                      5270 |                      10   |                     10.7 |                 0   |                     4.1 |                    15.9 |                80   |
| HOU    | Tanker        |   2024 |                      7407 |                       8   |                      9.2 |                 0.7 |                    11.4 |                    51.2 |                37.4 |
| LA_LB  | Cargo         |   2021 |                      2629 |                      12.6 |                     12.4 |                 0   |                    11.8 |                     3.2 |                85   |
| LA_LB  | Cargo         |   2024 |                      2586 |                      11.1 |                     10.5 |                -0.1 |                    39.4 |                     7.8 |                52.9 |
| LA_LB  | Tanker        |   2021 |                       622 |                      13.3 |                     13   |                 0   |                    11.4 |                     0.6 |                87.9 |
| LA_LB  | Tanker        |   2024 |                       809 |                      11.5 |                     10.3 |                -0.4 |                    49.1 |                     6.2 |                44.7 |
| NYNJ   | Cargo         |   2021 |                      2530 |                      12.6 |                     12.4 |                 0   |                    11.8 |                     3.3 |                84.9 |
| NYNJ   | Cargo         |   2024 |                      2669 |                      11.3 |                     11   |                -0.1 |                    35.3 |                     8.1 |                56.6 |
| NYNJ   | Tanker        |   2021 |                       865 |                      11.9 |                     11.6 |                 0   |                    15.7 |                     1.5 |                82.8 |
| NYNJ   | Tanker        |   2024 |                       800 |                      10.6 |                      9.1 |                -0.1 |                    42.6 |                     5.1 |                52.2 |

**Warning - the two years are not comparable for draft.** In 2021 77% of the visits have exactly the same draft before and after, in 2024 only 28%, and the median `draft_before` is 11.3 m in 2021 vs 9.0 m in 2024. The share of visits with a clear draft change is several times higher in 2024 in every port and type.
Role B traced this to the raw NOAA data (`visits/ALGORITHM.md`, section 6, and `visits/REVIEW_FIXES.md`): in 2021 a ship reports one draft for a whole month in 75% of cases, in 2024 in only 24% of cases (median draft 11.8 m against 9.1 m), already in `bronze_ais`. Draft changes in 2021 are therefore under-reported, and **draft and draft change are not comparable between the two years**. This is a property of the source data, not a real difference in cargo operations, and it is not corrected here; the numbers for each year are descriptive only. These figures of Role B were not recomputed in this analysis.

Overall, 16.8% of the 32,079 visits show a draft decrease, 19.1% an increase and 64.1% no clear change; 50.8% have exactly the same draft before and after.

### Berth time vs vessel length (all visits with a known length, variant a)

Spearman correlation between length and winsorized berth time (variant a headline, c robustness):

| scope      |   rho (a) |   rho (c) |   n (a) |
|:-----------|----------:|----------:|--------:|
| ALL        |      0.17 |      0.17 |   32892 |
| ALL Cargo  |      0.19 |      0.19 |   16596 |
| ALL Tanker |      0.22 |      0.22 |   16296 |
| HOU        |      0.14 |      0.14 |   19065 |
| LA_LB      |      0.49 |      0.49 |    6755 |
| NYNJ       |      0.22 |      0.23 |    7072 |

Median berth time (hours, bootstrap 95% CI) by length class (same classes as Q2):

| length_class   | ALL              | LA_LB               | HOU              | NYNJ             |
|:---------------|:-----------------|:--------------------|:-----------------|:-----------------|
| <150 m         | 32.4 (31.6-33.2) | 38.6 (35.5-42.6)    | 33.6 (32.7-34.7) | 24.9 (23.8-27.0) |
| 150-199 m      | 41.2 (40.5-41.8) | 35.1 (33.4-36.4)    | 44.9 (44.2-45.8) | 32.4 (31.0-33.5) |
| 200-249 m      | 43.6 (42.9-44.4) | 38.0 (37.1-40.5)    | 48.2 (47.5-49.0) | 25.1 (24.1-26.3) |
| 250-299 m      | 38.1 (37.5-38.9) | 45.5 (43.7-46.7)    | 42.5 (41.9-43.0) | 25.3 (24.5-26.0) |
| >=300 m        | 60.4 (58.3-61.9) | 109.7 (108.8-111.0) | 50.4 (49.1-51.7) | 42.8 (42.0-43.6) |

Median berth time by draft status (visits with both drafts, winsorized):

| port   | status          |   visits |   median berth h (winsorized) |
|:-------|:----------------|---------:|------------------------------:|
| HOU    | decreased       |     1869 |                          49.8 |
| HOU    | increased       |     5437 |                          47.8 |
| HOU    | no clear change |    11263 |                          40.1 |
| LA_LB  | decreased       |     1797 |                          63.4 |
| LA_LB  | increased       |      339 |                          56.1 |
| LA_LB  | no clear change |     4510 |                          47.5 |
| NYNJ   | decreased       |     1717 |                          38.9 |
| NYNJ   | increased       |      355 |                          35.4 |
| NYNJ   | no clear change |     4792 |                          29.7 |

Figures: `figures/q7_draft_change.png` (histogram of the draft change by port, vessel type and year), `figures/q7_berth_vs_length.png` (density of berth time vs length per port; median by length class and vessel type).

### Answer (plain language; associations only)

1. **Draft is available for about 96% of the visits** (92.0% in 2021, 99.7% in 2024), so any loaded/unloaded analysis covers only that part and the 2021 sample is somewhat smaller.
2. **The draft change is not usable across years** (see the warning: 77% unchanged in 2021 vs 28% in 2024). Within 2024 the pattern is consistent with ships unloading in LA_LB (cargo: 39% decreased vs 8% increased) and loading in HOU (tankers: 51% increased vs 11% decreased); this is an interpretation, not a verified cargo status. In 2021 most visits show no change at all.
3. **Longer ships spend longer at berth**: Spearman rho 0.17 for all ports, 0.49 in LA_LB, 0.14 in HOU, 0.22 in NYNJ (variant c: 0.17 overall). The association is weak and port-dependent (see the medians by length class); it does not tell which of size, ship type or cargo operation is behind it. **Surprising value to check:** in LA_LB ships of 300 m or more (n = 2,155; 93% cargo) have a median berth time of 110 h (4.6 days) and 96% of them have a single berth stop, so it is not caused by several stops; it was not examined in the reliability check of 30 visits (is the berth zone catching ships that are still working elsewhere, or really long stays?).

### Limitations (Task 7)

- Draft is not comparable between 2021 and 2024 (source data, see the warning above); any difference between the years in draft or draft change is not evidence about cargo operations.
- Draft is crew-entered, often not updated and missing for part of the visits; "loaded / unloaded" is inferred from a change of at least 0.5 m and is not a verified cargo status. Which direction counts as loading depends on whether the port is an import or export port for that cargo.
- `berth_hours` is the total time of the berth stops (visits/ALGORITHM.md; shifting between berths is not counted), so lay-ups and repairs are included; winsorizing at the 99th percentile limits but does not remove their influence on means.
- Container ships and bulk carriers cannot be separated; HOU includes Texas City, Galveston and Freeport; length is AIS-reported (missing for 1.6% of visits).
- Correlations and group medians are marginal associations; visits are not independent (same vessel returns, same weeks), so intervals are optimistic.
<!-- END task7_draft_berth -->

<!-- BEGIN task8_review_sample -->
## Task 8 - Sample of visits for the reliability check (drawn from the table before the fixes)

**What.** `tables/manual_check_sample.csv`: 45 visits, 15 per port (LA_LB, HOU, NYNJ), drawn at random without replacement with fixed seed 20241210 from the table as it was before the reliability fixes (34,803 visits, `fct_port_visit_before_review`: is_partial excluded, Cargo/Tanker, 2021 and 2024 pooled).
Columns: visit_id, port_area, arrival_ts, berth_ts, departure_ts (UTC), wait_hours, berth_hours, has_gaps, anchorage_zone_id. The visits are examined in section 'Reliability check of visits' below.

**Stratification.** Inside each port the 15 visits are spread over anchored / not anchored x has_gaps / no gaps roughly in proportion to their share in that port (largest-remainder rounding), with at least one visit in every non-empty cell so that every type is covered.
Because NYNJ visits rarely anchor, the proportional allocation gives that port few anchored visits; they are over-represented relative to the pure proportional number only by the "at least one per cell" rule.

| port   | stratum                 |   visits_in_stratum |   share_of_port_pct |   sampled |
|:-------|:------------------------|--------------------:|--------------------:|----------:|
| LA_LB  | not anchored / no gaps  |                4119 |                57.2 |         9 |
| LA_LB  | not anchored / has_gaps |                1086 |                15.1 |         2 |
| LA_LB  | anchored / no gaps      |                1168 |                16.2 |         2 |
| LA_LB  | anchored / has_gaps     |                 828 |                11.5 |         2 |
| HOU    | not anchored / no gaps  |                6033 |                30.1 |         5 |
| HOU    | not anchored / has_gaps |                 971 |                 4.8 |         1 |
| HOU    | anchored / no gaps      |                9913 |                49.4 |         7 |
| HOU    | anchored / has_gaps     |                3134 |                15.6 |         2 |
| NYNJ   | not anchored / no gaps  |                5860 |                77.6 |        11 |
| NYNJ   | not anchored / has_gaps |                 965 |                12.8 |         2 |
| NYNJ   | anchored / no gaps      |                 533 |                 7.1 |         1 |
| NYNJ   | anchored / has_gaps     |                 193 |                 2.6 |         1 |

**Limitations.** 45 visits only (15 per port): the resulting error rate will have a wide confidence interval, and the estimate per stratum is not meaningful (1-7 visits per cell).
The check can only judge the track against the zones as drawn (zones were derived from the data); it cannot validate waiting time against official records.
The random sample may not contain the cases flagged in this analysis as suspicious. If time allows, a small extra targeted sample would be useful: HOU anchored visits arriving on 2024-07-09, LA_LB anchored visits on the burst days listed in `tables/q1_queue_anomalies.csv`, and LA_LB ships of 300 m or more with berth times above 100 h (see Task 7).
<!-- END task8_review_sample -->

<!-- BEGIN visit_review -->
## Reliability check of visits

Reliability check: 30 visits sampled from the earlier version of the visit table were reviewed on maps with automatic checks: 12 correct, 11 roughly correct and 7 errors in that version (the sample over-represents rare visit types, so the shares describe these 30 visits only); the check led Role B to count waiting at sea and to remove vessels under 50 m, so all numbers here come from the rebuilt table, in which split calls (flagged, not merged) and the comparability of draft between the years remain open.

The review was made on the table as it was before the fixes (`fct_port_visit_before_review`); what happened to these visits in the rebuilt table is in the section 'Before and after the reliability check' below.

**Method.** For each visit the ship's points (`silver_ais_zoned`) and the zones (`dim_zone`) were read with SELECT statements, and a map plus a speed/zone timeline was drawn (`figures/manual_check/<visit_id>.png`). Automatic checks (code in `analysis/09_manual_check_review.py`): share of the waiting interval slow (<= 1 kn) in an anchorage zone and of the berth interval slow in a port zone; hours slow outside all zones in the 12 h before arrival; largest silence inside the visit; distance in time to the previous and next visit of the same vessel (< 6 h = major, < 24 h = minor); nearest point to arrival_ts.
**Verdicts.** `error` = reconstruction clearly wrong or not a real call (e.g. a ship stationary outside the zones for hours while wait_hours = 0; a harbour craft); `roughly_correct` = times consistent with the track but with a limitation (silence, transit counted as waiting, ambiguous neighbouring visit); `correct` = times consistent with the track, no issue.
The 10 most doubtful visits (all initial errors and the least certain others) were checked a second time with the facts recomputed from the points (`analysis/11_second_review_facts.py`) and explicit thresholds: `error` = length < 50 m, or less than 60% of `wait_hours` slow in an anchor zone, or >= 6 h stationary outside every zone in the 12 h before arrival; `roughly_correct` = 60-90% of the wait slow in an anchor zone, 2-6 h stationary outside the zones, a neighbouring visit < 6 h away, or length missing. The final verdict uses the second look where it exists.

**Sample.** 30 visits from `tables/manual_check_sample.csv` (stratified random sample of 45, 15 per port, fixed seed; is_partial excluded). Because the first 30 rows of that file contain only HOU and LA_LB, 10 per port were taken from the 45 by cycling over the strata (anchored / not x has_gaps / no gaps) and then by earliest arrival, so rare strata are over-represented (12 of 30 visits anchored).
**This is not a random sample of all visits: percentages describe these 30 visits only and are not an error rate of the table.**

### Result

| basis                                       |   n |   correct |   roughly_correct |   error |   pct_correct |   pct_error |
|:--------------------------------------------|----:|----------:|------------------:|--------:|--------------:|------------:|
| initial verdict (all visits)                |  30 |        13 |                11 |       6 |          43.3 |        20   |
| initial verdict (visits with a second look) |  10 |         1 |                 3 |       6 |          10   |        60   |
| second look (stricter rule)                 |  10 |         0 |                 3 |       7 |           0   |        70   |
| final verdict (second look where available) |  30 |        12 |                11 |       7 |          40   |        23.3 |

Final verdict by port (30 visits):

| scope   |   n |   correct |   roughly_correct |   error |   pct_correct |   pct_error |
|:--------|----:|----------:|------------------:|--------:|--------------:|------------:|
| ALL     |  30 |        12 |                11 |       7 |            40 |        23.3 |
| LA_LB   |  10 |         6 |                 4 |       0 |            60 |         0   |
| HOU     |  10 |         3 |                 6 |       1 |            30 |        10   |
| NYNJ    |  10 |         3 |                 1 |       6 |            30 |        60   |

Files: `tables/manual_check_results.csv` (one row per visit), `tables/manual_check_summary.csv`, `tables/errors_for_role_B.csv` (list for Role B).

### Main problems found (visits per type, final verdict)

| issue type                                    |   error |   roughly_correct |
|:----------------------------------------------|--------:|------------------:|
| data_gap_inside_visit                         |       0 |                 2 |
| long_stay_layup                               |       0 |                 1 |
| missed_wait_outside_zones                     |       2 |                 2 |
| neighbour_visit_regrouping                    |       0 |                 3 |
| small_harbour_vessel                          |       3 |                 0 |
| sparse_points_before_arrival                  |       0 |                 1 |
| wait_includes_non_waiting_time_and_split_call |       1 |                 0 |
| wait_includes_transit                         |       1 |                 2 |

Findings on the table version that was reviewed; Role B's fixes for them are in the section 'Before and after the reliability check'.

1. **Waiting outside the zones was not counted (NYNJ, also HOU).** In 4 sampled visits (NYNJ 3, HOU 1) the ship was stationary at sea, outside every zone, for about 3-8 h before berthing, while `wait_hours` was 0. The two largest cases are NYNJ visits with 7.6 and 7.8 h, 27-33 km from the nearest anchorage zone. This fitted the low share of NYNJ visits that waited at an anchorage in that version (9.7% / 9.5% in 2021 / 2024). The reason the ships stopped (waiting for a berth, a pilot or weather) is not visible in the data.
2. **Small harbour craft produced fake visits.** Three NYNJ visits are by 25-29 m vessels typed Tanker. In that version 1,377 non-partial visits (4.9% in LA_LB, 3.1% in HOU, 5.4% in NYNJ) were by vessels shorter than 50 m; excluding them changed the NYNJ median wait of the visits that waited from 14.0 to 15.0 h (2021) and from 14.8 to 17.0 h (2024) (`tables/q1_small_vessel_sensitivity.csv`, old table, superseded: these vessels are no longer in the data).
3. **`wait_hours` includes the transit from the waiting place to the berth.** In the 12 sampled visits that waited at an anchorage, the time slow in the anchorage was on average 94% of `wait_hours`; in the sampled HOU visits the difference is 1.8-6.5 h per visit. Negligible for waits of days, but large for short waits (e.g. 8.3 h reported vs 4.0 h slow at anchor).
4. **Berth, anchor, berth sequences (possible split calls).** Several visits start with an anchor stop less than 6 h after a berth stop of the same ship (rule: anchor after berth = new visit), and one visit is followed by an anchor stop 5.8 h after leaving its berth. Whether these are one call or two is not decidable from the points.
5. **Other:** silences inside long waits (has_gaps) did not change the times in the sampled visits; one visit is a 24-day stay at a berth (lay-up/repair type, outlier for berth_hours).

### Limitations of the check

- 30 visits, not a random sample of the table (rare strata over-represented), so no error rate for the table can be derived; per-port groups have only 10 visits and the second look covers 10.
- The verdict thresholds (60%, 90%, 2 h, 6 h, 50 m, 6 h neighbour gap) are conservative choices and were not validated.
- The check uses the same zones and speed threshold as the visit algorithm, so it can show inconsistencies and missed waits but cannot validate waiting time against official records (there are none).
- Only the track inside the visit window plus 12 h before and after was examined.
<!-- END visit_review -->

<!-- BEGIN before_after -->
## Before and after the reliability check

The reliability check of 30 visits (section 'Reliability check of visits') led Role B to fix how waiting is counted and to remove vessels under 50 m, and to rebuild `fct_port_visit`. Everything in this analysis (Q1-Q3, the figures, the slides) uses the **rebuilt** table (33,962 visits). The table before the fixes is `fct_port_visit_before_review` (35,332 visits); it is used here only for the comparison and to reproduce the review sample.

**What changed in the table.** (1) Waiting at sea outside every zone now counts as a wait (a stop of at least 1 h at <= 1 kn outside all zones and away from the harbour); `arrival_ts` then starts at that wait, so 3,613 visit_ids changed. (2) Vessels shorter than 50 m were removed (1,384 visits, 1,377 of them non-partial). (3) 45 old and 59 new visits have no match by berth time (regrouped by the new rules; net +14). (4) New columns: `wait_anchorage_hours`, `wait_outside_hours`, `n_outside_stops`, `waiting_area` (none / anchorage / outside / both) and `hours_since_prev_visit`. `wait_hours` keeps its meaning (to the berth), so it still includes the trip from the waiting place to the berth.

**Old vs new table, non-partial visits (population: all visits per port and year; "waited" = `wait_hours > 0`).** Source: `tables/before_after_comparison.csv`.

| port   |   year | visits old / new   |   removed (under 50 m) | share that waited, old -> new   | median wait of those, old -> new (h)   | % of all visits > 24 h, old -> new   |
|:-------|-------:|:-------------------|-----------------------:|:--------------------------------|:---------------------------------------|:-------------------------------------|
| LA_LB  |   2021 | 3,724 / 3,444      |                    271 | 32% -> 54%                      | 69.9 -> 88.0                           | 24.2 -> 43.3                         |
| LA_LB  |   2024 | 3,477 / 3,395      |                     82 | 23% -> 28%                      | 43.2 -> 41.0                           | 15.3 -> 17.8                         |
| HOU    |   2021 | 9,033 / 8,955      |                     80 | 67% -> 71%                      | 38.5 -> 38.9                           | 44.4 -> 47.2                         |
| HOU    |   2024 | 11,018 / 10,477    |                    539 | 64% -> 70%                      | 42.0 -> 43.1                           | 44.6 -> 49.5                         |
| NYNJ   |   2021 | 3,835 / 3,641      |                    191 | 10% -> 29%                      | 14.0 -> 24.7                           | 2.6 -> 14.7                          |
| NYNJ   |   2024 | 3,716 / 3,499      |                    214 | 9% -> 23%                       | 14.8 -> 27.7                           | 3.1 -> 13.1                          |
| ALL    |   2021 | 16,592 / 16,040    |                    542 | 46% -> 58%                      | 39.1 -> 41.5                           | 30.2 -> 39.0                         |
| ALL    |   2024 | 18,211 / 17,371    |                    835 | 45% -> 52%                      | 40.3 -> 41.2                           | 30.5 -> 36.0                         |

Largest changes: share that waited LA_LB 2021 32% -> 54% and NYNJ 2021 10% -> 29%; median wait of those that waited LA_LB 2021 69.9 -> 88.0 h and NYNJ 2021 14.0 -> 24.7 h. HOU barely changes (share that waited 67% -> 71% in 2021). Removing vessels under 50 m alone moves the share that waited in NYNJ 2021 from 10% to 9% (`tables/before_after_steps.csv`); the rest of the change comes from counting waits at sea. The LA_LB difference between the years is therefore larger than first measured: median wait 69.9 -> 43.2 h in the old table, 88.0 -> 41.0 h in the new one. The previous small-vessel sensitivity (`q1_small_vessel_sensitivity.csv`, old table) is superseded: those vessels are no longer in the data.

**The 30 reviewed visits in the rebuilt table.** Their visit_ids were mapped through `visit_id_changes.csv` (`tables/before_after_reviewed_visits.csv`): 23 have the same id, 4 got a new id (all four had a wait at sea that was counted as 0 and are now waits of 16.9, 5.8, 77.8, 62.8 h) and 3 were removed (vessels of 25-29 m). Of the 23 visits with an unchanged id, none has a different `wait_hours`.

| old_visit_id                | review_verdict   | review_issue              | status                                             | new_visit_id                |   old_wait_h |   new_wait_h | waiting_area   |
|:----------------------------|:-----------------|:--------------------------|:---------------------------------------------------|:----------------------------|-------------:|-------------:|:---------------|
| HOU-259645000-202403052302  | roughly_correct  | missed_wait_outside_zones | id changed (arrival now starts at the wait at sea) | HOU-259645000-202403050610  |          0   |         16.9 | outside        |
| NYNJ-368013820-202105212206 | error            | small_harbour_vessel      | removed (vessel under 50 m)                        |                             |          3.1 |              |                |
| NYNJ-367065790-202107031417 | error            | small_harbour_vessel      | removed (vessel under 50 m)                        |                             |          0   |              |                |
| NYNJ-538006893-202108011353 | roughly_correct  | missed_wait_outside_zones | id changed (arrival now starts at the wait at sea) | NYNJ-538006893-202108010803 |          0   |          5.8 | outside        |
| NYNJ-477213800-202110062210 | error            | missed_wait_outside_zones | id changed (arrival now starts at the wait at sea) | NYNJ-477213800-202110031621 |          0   |         77.8 | outside        |
| NYNJ-367393330-202111071315 | error            | small_harbour_vessel      | removed (vessel under 50 m)                        |                             |          0   |              |                |
| NYNJ-219490000-202403171200 | error            | missed_wait_outside_zones | id changed (arrival now starts at the wait at sea) | NYNJ-219490000-202403142112 |          0   |         62.8 | outside        |

**The 14 problems sent to Role B** (`tables/errors_for_role_B.csv`, answers in `role_B_status`; each answer was compared with the rebuilt table, `tables/before_after_role_B_status.csv`): **10 resolved, 1 partly resolved, 3 left open.**

| issue_type                                    | outcome                                                                     |   problems |
|:----------------------------------------------|:----------------------------------------------------------------------------|-----------:|
| missed_wait_outside_zones                     | resolved                                                                    |          4 |
| neighbour_visit_regrouping                    | open (flagged, not merged)                                                  |          3 |
| small_harbour_vessel                          | resolved                                                                    |          3 |
| wait_includes_non_waiting_time_and_split_call | partly resolved (wait split into columns; possible split call only flagged) |          1 |
| wait_includes_transit                         | resolved by new columns (definition kept)                                   |          3 |

- Resolved: all 4 waits at sea outside the zones are now counted, the 3 harbour craft are no longer visits, and for the 3 visits whose `wait_hours` included the trip to the berth Role B kept the definition (`wait_hours` runs to the berth) and added `wait_anchorage_hours` and `wait_outside_hours`, so the time actually stopped can be separated from the trip.
- Partly resolved: the visit that mixed an anchor stop, a stop at sea and a berth shift (NYNJ-249329000-202101130501) is now split into its parts, but the possible split call is only flagged (`hours_since_prev_visit` = 1.8 h).
- Open: the 3 visits with a neighbouring visit of the same ship a few hours away are kept as separate visits and only flagged (`hours_since_prev_visit` of 1.9 h, 4.2 h and 5.8 h). Whether such pairs are one call or two cannot be decided from the points, so **split calls are not merged** and a wait that follows a berth shift is still counted as a wait of its own visit.
- Not part of the 14 and unchanged: draft. In the raw NOAA data a ship reports one draft per month in 75% of cases in 2021 against 24% in 2024 (Role B), so draft and draft change are **not comparable between the years**; this cannot be fixed in the visit table. The other review findings (silences inside visits, a lay-up stay, sparse points before arrival) were limitations of the data, not errors to fix.
<!-- END before_after -->
