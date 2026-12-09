# Q2 and Q3 - what waiting time is associated with, and 2021 vs 2024 (same months)

<!-- BEGIN task5_q3 -->
## Task 5 - Q3: 2021 vs 2024 for the same calendar months

**Set-up.** Visits are filtered as in Q1 (`is_partial` excluded, Cargo/Tanker). A visit belongs to the calendar month of its arrival in port-local time. Differences are always **2024 minus 2021**.
January means **Jan 2021 vs Jan 2024** (Jan 2022 is not loaded). Headline = variant (a) all visits; (c) `max_gap_hours <= 6` is the robustness check; (b) `has_gaps = false` is a lower bound only (it removes long visits, see Q1).
Every table names its population: **ALL** = all visits (`wait_hours >= 0`, most are 0 in LA_LB and NYNJ), **ANCHORED** = only visits with `wait_hours > 0`.
Tests: two-sided Mann-Whitney U (2024 vs 2021) per port, Holm-adjusted across the three ports within each period and population; effect size = rank-biserial r (positive = 2024 waits longer; |r| < 0.1 negligible, 0.1-0.3 small, 0.3-0.5 medium) and the Hodges-Lehmann shift (median of pairwise differences, approximated with 1,000,000 random pairs, fixed seed);
95% CI of the difference of medians (and of the share above 24 h, in percentage points) by percentile bootstrap, 2000 resamples per group, fixed seed. Groups with fewer than 30 anchored visits are marked LOW N and not interpreted.

### Jan, Oct-Dec and full year per port - variant (a) [HEADLINE]

| port   | period    |   year |   visits |   anchored |   % anchored |   ALL: median h |   ALL: p90 h |   ALL: % >24 h |   ANCHORED: median h |   ANCHORED: p90 h |   ANCHORED: % >24 h | n anch. < 30   |
|:-------|:----------|-------:|---------:|-----------:|-------------:|----------------:|-------------:|---------------:|---------------------:|------------------:|--------------------:|:---------------|
| LA_LB  | Jan       |   2021 |      223 |         75 |         33.6 |             0   |        132.7 |           26.5 |                 88.8 |             197   |                78.7 |                |
| LA_LB  | Jan       |   2024 |      297 |         53 |         17.8 |             0   |         33   |           11.1 |                 35.1 |             139.1 |                62.3 |                |
| LA_LB  | Oct-Dec   |   2021 |      929 |        196 |         21.1 |             0   |         52.5 |           15   |                 50.3 |             324.4 |                70.9 |                |
| LA_LB  | Oct-Dec   |   2024 |      845 |        183 |         21.7 |             0   |         29.1 |           11.4 |                 25.9 |             134.6 |                52.5 |                |
| LA_LB  | Full year |   2021 |     3724 |       1194 |         32.1 |             0   |        121.4 |           24.2 |                 69.9 |             246.4 |                75.5 |                |
| LA_LB  | Full year |   2024 |     3477 |        802 |         23.1 |             0   |         52.6 |           15.3 |                 43.2 |             162.6 |                66.5 |                |
| HOU    | Jan       |   2021 |      623 |        421 |         67.6 |            20.1 |        105.6 |           46.4 |                 44.3 |             122.1 |                68.6 |                |
| HOU    | Jan       |   2024 |      864 |        550 |         63.7 |            15.9 |         92   |           42.8 |                 35.9 |             115.8 |                67.3 |                |
| HOU    | Oct-Dec   |   2021 |     2413 |       1622 |         67.2 |            18.3 |         96.4 |           43.8 |                 36.7 |             113.7 |                65.1 |                |
| HOU    | Oct-Dec   |   2024 |     2783 |       1704 |         61.2 |            15.1 |         97   |           41.9 |                 39.4 |             120.4 |                68.4 |                |
| HOU    | Full year |   2021 |     9033 |       6019 |         66.6 |            18.7 |        105.3 |           44.4 |                 38.5 |             128.6 |                66.7 |                |
| HOU    | Full year |   2024 |    11018 |       7028 |         63.8 |            18.2 |        107.3 |           44.6 |                 42   |             133   |                69.9 |                |
| NYNJ   | Jan       |   2021 |      256 |         28 |         10.9 |             0   |          3.5 |            3.1 |                 10.8 |              35.6 |                28.6 | LOW N          |
| NYNJ   | Jan       |   2024 |      295 |         23 |          7.8 |             0   |          0   |            2   |                 12.5 |              31.8 |                26.1 | LOW N          |
| NYNJ   | Oct-Dec   |   2021 |     1003 |         64 |          6.4 |             0   |          0   |            1.9 |                 16.5 |              42.5 |                29.7 |                |
| NYNJ   | Oct-Dec   |   2024 |      846 |         71 |          8.4 |             0   |          0   |            2.2 |                 13.9 |              45.7 |                26.8 |                |
| NYNJ   | Full year |   2021 |     3835 |        373 |          9.7 |             0   |          0   |            2.6 |                 14   |              41.8 |                26.5 |                |
| NYNJ   | Full year |   2024 |     3716 |        353 |          9.5 |             0   |          0   |            3.1 |                 14.8 |              48   |                32.9 |                |

### Tests 2024 vs 2021 - variant (a) [HEADLINE]

| period    | population   | port   |   median 2021 |   median 2024 | diff of medians (95% CI)   |   HL shift h |   rank-biserial r | MWU p   | Holm p   | diff % >24 h, pp (95% CI)   | diff % anchored, pp (95% CI)   | LOW N   |
|:----------|:-------------|:-------|--------------:|--------------:|:---------------------------|-------------:|------------------:|:--------|:---------|:----------------------------|:-------------------------------|:--------|
| Jan       | all          | LA_LB  |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.17 | <0.001  | <0.001   | -15.3 (-22.4; -8.5)         | -15.8 (-23.2; -8.0)            |         |
| Jan       | all          | HOU    |          20.1 |          15.9 | -4.2 (-9.6; 0.5)           |          0   |             -0.07 | 0.020   | 0.040    | -3.6 (-8.9; 1.8)            | -3.9 (-8.8; 0.9)               |         |
| Jan       | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.03 | 0.206   | 0.206    | -1.1 (-3.9; 1.5)            | -3.1 (-8.0; 2.0)               | LOW N   |
| Jan       | anchored     | LA_LB  |          88.8 |          35.1 | -53.7 (-76.5; -11.5)       |        -28.9 |             -0.28 | 0.007   | 0.020    | -16.4 (-32.3; 0.3)          |                                |         |
| Jan       | anchored     | HOU    |          44.3 |          35.9 | -8.4 (-14.6; -0.3)         |         -3.7 |             -0.07 | 0.064   | 0.127    | -1.4 (-7.2; 4.6)            |                                |         |
| Jan       | anchored     | NYNJ   |          10.8 |          12.5 | 1.7 (-7.8; 10.2)           |         -0   |              0    | 1.000   | 1.000    | -2.5 (-27.5; 22.0)          |                                | LOW N   |
| Oct-Dec   | all          | LA_LB  |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.01 | 0.785   | 0.785    | -3.6 (-6.7; -0.5)           | 0.6 (-3.2; 4.3)                |         |
| Oct-Dec   | all          | HOU    |          18.3 |          15.1 | -3.3 (-5.6; -0.8)          |          0   |             -0.04 | 0.006   | 0.019    | -1.9 (-4.5; 0.7)            | -6.0 (-8.5; -3.4)              |         |
| Oct-Dec   | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |              0.02 | 0.101   | 0.202    | 0.4 (-1.0; 1.7)             | 2.0 (-0.4; 4.4)                |         |
| Oct-Dec   | anchored     | LA_LB  |          50.3 |          25.9 | -24.4 (-41.7; -13.6)       |        -18.6 |             -0.24 | <0.001  | <0.001   | -18.5 (-28.4; -8.7)         |                                |         |
| Oct-Dec   | anchored     | HOU    |          36.7 |          39.4 | 2.8 (-0.2; 6.3)            |          2   |              0.04 | 0.037   | 0.074    | 3.3 (-0.0; 6.3)             |                                |         |
| Oct-Dec   | anchored     | NYNJ   |          16.5 |          13.9 | -2.6 (-7.9; 3.6)           |         -0.6 |             -0.03 | 0.743   | 0.743    | -2.9 (-19.2; 12.2)          |                                |         |
| Full year | all          | LA_LB  |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.1  | <0.001  | <0.001   | -8.9 (-10.7; -7.0)          | -9.0 (-11.0; -6.9)             |         |
| Full year | all          | HOU    |          18.7 |          18.2 | -0.6 (-2.0; 0.8)           |          0   |             -0.01 | 0.131   | 0.261    | 0.2 (-1.2; 1.6)             | -2.8 (-4.1; -1.5)              |         |
| Full year | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0    | 0.820   | 0.820    | 0.5 (-0.2; 1.3)             | -0.2 (-1.5; 1.1)               |         |
| Full year | anchored     | LA_LB  |          69.9 |          43.2 | -26.7 (-32.8; -17.2)       |        -15.7 |             -0.17 | <0.001  | <0.001   | -9.1 (-13.0; -5.1)          |                                |         |
| Full year | anchored     | HOU    |          38.5 |          42   | 3.5 (1.7; 5.2)             |          2.1 |              0.04 | <0.001  | <0.001   | 3.2 (1.6; 4.9)              |                                |         |
| Full year | anchored     | NYNJ   |          14   |          14.8 | 0.8 (-1.5; 3.9)            |          1.5 |              0.08 | 0.071   | 0.071    | 6.3 (-0.0; 12.8)            |                                |         |

### Same tests - variant (c) [robustness check]

| period    | population   | port   |   median 2021 |   median 2024 | diff of medians (95% CI)   |   HL shift h |   rank-biserial r | MWU p   | Holm p   | diff % >24 h, pp (95% CI)   | diff % anchored, pp (95% CI)   | LOW N   |
|:----------|:-------------|:-------|--------------:|--------------:|:---------------------------|-------------:|------------------:|:--------|:---------|:----------------------------|:-------------------------------|:--------|
| Jan       | all          | LA_LB  |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.15 | <0.001  | <0.001   | -12.9 (-19.4; -6.0)         | -13.8 (-21.5; -6.0)            |         |
| Jan       | all          | HOU    |          20.1 |          14.7 | -5.4 (-10.2; -0.5)         |          0   |             -0.08 | 0.006   | 0.011    | -4.4 (-9.6; 0.6)            | -4.6 (-9.5; 0.3)               |         |
| Jan       | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.03 | 0.158   | 0.158    | -1.4 (-4.1; 1.1)            | -3.4 (-8.3; 1.3)               | LOW N   |
| Jan       | anchored     | LA_LB  |          73.6 |          35   | -38.6 (-72.7; -5.4)        |        -24.3 |             -0.25 | 0.023   | 0.063    | -13.8 (-31.2; 3.1)          |                                |         |
| Jan       | anchored     | HOU    |          44.3 |          34.8 | -9.5 (-15.4; -1.9)         |         -4.6 |             -0.09 | 0.021   | 0.063    | -2.0 (-7.9; 4.0)            |                                |         |
| Jan       | anchored     | NYNJ   |          10.6 |          11.6 | 1.0 (-10.5; 9.3)           |         -0.6 |             -0.04 | 0.803   | 0.803    | -5.8 (-30.2; 18.5)          |                                | LOW N   |
| Oct-Dec   | all          | LA_LB  |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.01 | 0.534   | 0.534    | -4.6 (-7.4; -1.4)           | -0.0 (-3.6; 4.1)               |         |
| Oct-Dec   | all          | HOU    |          18.3 |          14.7 | -3.6 (-6.2; -1.3)          |          0   |             -0.05 | 0.001   | 0.003    | -2.5 (-5.2; 0.2)            | -6.3 (-8.9; -3.8)              |         |
| Oct-Dec   | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |              0.02 | 0.114   | 0.228    | 0.2 (-1.1; 1.5)             | 1.9 (-0.4; 4.3)                |         |
| Oct-Dec   | anchored     | LA_LB  |          50.4 |          24   | -26.5 (-45.4; -17.9)       |        -21.6 |             -0.28 | <0.001  | <0.001   | -21.8 (-32.0; -12.4)        |                                |         |
| Oct-Dec   | anchored     | HOU    |          36.6 |          38.5 | 1.9 (-1.6; 4.9)            |          1.3 |              0.03 | 0.180   | 0.360    | 2.7 (-0.7; 5.8)             |                                |         |
| Oct-Dec   | anchored     | NYNJ   |          17.3 |          13.7 | -3.6 (-9.1; 3.7)           |         -1.1 |             -0.06 | 0.572   | 0.572    | -5.2 (-20.7; 10.3)          |                                |         |
| Full year | all          | LA_LB  |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0.1  | <0.001  | <0.001   | -8.7 (-10.5; -6.8)          | -8.7 (-10.7; -6.6)             |         |
| Full year | all          | HOU    |          18.7 |          17.9 | -0.8 (-2.3; 0.5)           |          0   |             -0.02 | 0.054   | 0.109    | -0.0 (-1.4; 1.4)            | -3.0 (-4.4; -1.7)              |         |
| Full year | all          | NYNJ   |           0   |           0   | 0.0 (0.0; 0.0)             |          0   |             -0    | 0.912   | 0.912    | 0.4 (-0.3; 1.2)             | -0.1 (-1.5; 1.2)               |         |
| Full year | anchored     | LA_LB  |          68.3 |          42.6 | -25.7 (-33.2; -16.0)       |        -15.4 |             -0.17 | <0.001  | <0.001   | -9.3 (-13.5; -5.1)          |                                |         |
| Full year | anchored     | HOU    |          38.5 |          41.6 | 3.1 (1.3; 4.9)             |          1.8 |              0.03 | <0.001  | 0.002    | 3.1 (1.5; 4.7)              |                                |         |
| Full year | anchored     | NYNJ   |          13.8 |          14.4 | 0.7 (-2.1; 3.9)            |          1.3 |              0.07 | 0.115   | 0.115    | 5.2 (-1.8; 12.3)            |                                |         |

Variant (b) (lower bound only) is in `tables/q3_tests.csv` and `tables/q3_periods.csv`; it is drawn as the triangles in `figures/q3_period_summary.png`.

### Months with too few anchored visits (< 30) in variant (a)

NYNJ Jan 2021 (n=28); NYNJ Feb 2021 (n=24); NYNJ Jul 2021 (n=23); NYNJ Oct 2021 (n=18); NYNJ Dec 2021 (n=14); NYNJ Jan 2024 (n=23); NYNJ Feb 2024 (n=29); NYNJ Mar 2024 (n=27); NYNJ Sep 2024 (n=20); NYNJ Oct 2024 (n=24); NYNJ Nov 2024 (n=21); NYNJ Dec 2024 (n=26). All of them are NYNJ. These months are drawn as grey crosses without CI and are not interpreted; NYNJ conclusions rest on the full-year and Oct-Dec comparisons (64 and 71 anchored visits in Oct-Dec) and are weak.

### Visits removed by the `is_partial` rule (affects January and December of both years)

| port_area   |   year |   partial_visits |   of_which_anchored |   in_Jan_or_Dec_arrival |
|:------------|-------:|-----------------:|--------------------:|------------------------:|
| HOU         |   2021 |              156 |                  82 |                     154 |
| HOU         |   2024 |              194 |                  94 |                     189 |
| LA_LB       |   2021 |               76 |                  20 |                      75 |
| LA_LB       |   2024 |               54 |                  13 |                      53 |
| NYNJ        |   2021 |               22 |                   4 |                      22 |
| NYNJ        |   2024 |               27 |                   2 |                      25 |

### Figures

- `figures/q3_monthly_median_a_all.png` (and `_c_gap_le6.png`): per port, monthly median wait of ANCHORED visits (top) and monthly share of ALL visits waiting more than 24 h (bottom), 2021 dashed vs 2024 solid, bootstrap 95% CI bands.
- `figures/q3_difference_a_all.png` (and `_c_gap_le6.png`): per port and month, difference 2024 - 2021 with bootstrap 95% CI (median wait of anchored visits; share of all visits above 24 h).
- `figures/q3_period_summary.png`: difference of medians for Jan, Oct-Dec and full year, variants a / c / b.

### Answer to Q3 (plain language; associations, not causes)

1. **LA_LB: shorter waits in the same months of 2024.** Among anchored visits the median wait was 89 h in Jan 2021 and 35 h in Jan 2024 (difference -54 h, 95% CI -76.5 to -11.5; Holm p = 0.020, r = -0.28, n = 75 / 53),
   and 50 h vs 26 h in Oct-Dec (-24 h, CI -41.7 to -13.6; Holm p <0.001, r = -0.24). Over the full year it is 70 h vs 43 h (-27 h, CI -32.8 to -17.2).
   The share of ALL visits waiting more than 24 h fell by 3.6 pp in Oct-Dec (CI -6.7 to -0.5) and by 15.3 pp in January (CI -22.4 to -8.5).
   In January the share of visits that anchored fell too (-15.8 pp, CI -23.2 to -8.0); in Oct-Dec it did not (+0.6 pp, CI -3.2 to 4.3), so the Oct-Dec difference is about shorter waits, not fewer ships waiting.
   The monthly picture (figure) shows the gap is largest in Aug-Sep, when the 2021 queue peaked, and is absent or reversed in Feb-Mar, May-Jun and Dec.
2. **HOU: no consistent difference.** In Oct-Dec the median of anchored visits is 36.7 h (2021) vs 39.4 h (2024), difference +2.8 h (CI -0.2 to 6.3; Holm p = 0.074); in January 44.3 vs 35.9 h (-8.4 h, CI -14.6 to -0.3; Holm p = 0.127).
   Over the full year anchored waits are +3.5 h longer in 2024 (CI 1.7 to 5.2; p <0.001) but the effect size is negligible (r = 0.04, HL shift +2.1 h), and the pattern is mixed across months (shorter in Jan-Feb 2024, mostly longer in Apr-Aug).
   The share of all visits that anchored is lower in Oct-Dec 2024 (-6.0 pp, CI -8.5 to -3.4) and over the year (-2.8 pp, CI -4.1 to -1.5).
3. **NYNJ: no detectable difference, with little data.** Full-year median of anchored visits 14.0 vs 14.8 h (diff +0.8 h, CI -1.5 to 3.9); Oct-Dec 16.5 vs 13.9 h (diff -2.6 h, CI -7.9 to 3.6, n = 64 / 71).
   January has only 28 / 23 anchored visits (LOW N) and is not interpreted. "No detectable difference" is not "no difference": the intervals are wide.
4. **Robustness to gap handling.** Variant (c) gives the same picture (LA_LB Oct-Dec 50 -> 24 h; full year 68 -> 43 h). Conclusions (significant after Holm at 5%) that differ between (a) and (c): LA_LB Jan anchored-visits (Holm p: a = 0.020, c = 0.063).
   The lower bound (b) shrinks the LA_LB difference to -14 h in Oct-Dec (CI -25.0 to -4.3) and -5 h over the full year (CI -10.8 to 2.9; it includes 0), because it removes long visits, which are commoner among the 2021 visits. So LA_LB being shorter in 2024 holds in the direction in every variant, but the size is uncertain.

### Limitations (Q3)

- Visits that are close in time are correlated (same weather, same congestion episode, same vessel returning), so the p-values and bootstrap intervals, which treat visits as independent, are **optimistic** (too narrow). The monthly intervals are not adjusted for the 36 comparisons per figure: a few intervals excluding 0 are expected by chance.
- Waiting time is estimated from GPS (first stop in an anchorage to first stop at berth); there are no official timestamps to validate it. HOU includes Texas City, Galveston and Freeport; container ships and bulk carriers cannot be separated.
- January and December values are affected by the `is_partial` exclusion (see the table above): visits already waiting on 1 Jan, or not finished on 31 Dec, are dropped in both years, which biases January waits downward more in a year with a large queue (LA_LB 2021). The January LA_LB difference is therefore probably understated, not overstated, but this was not quantified.
- Role B documents (visits/ALGORITHM.md) that in late 2021 the LA queue moved far offshore, outside the zones, so 2021 LA_LB waits are probably underestimated and the LA_LB 2021-2024 difference is probably understated, which is the same direction as the `is_partial` effect. Not quantified.
- Jan 2021 vs Jan 2024 and Oct-Dec compare two single years; a difference between two years is associated with many things (cargo mix, vessel schedules, weather, AIS coverage, the quality of the visit reconstruction) that are not separated here.
- Anchored-only statistics condition on having anchored, and the share that anchored differs between years (LA_LB January, HOU), so the anchored populations of 2021 and 2024 are not exactly comparable; the ALL-visits statistics are shown next to them for that reason.
- The year-wide NYNJ comparison is the only one with reasonable data; monthly NYNJ results (12 of the 24 NYNJ port-months have fewer than 30 anchored visits) should not be used.
<!-- END task5_q3 -->

<!-- BEGIN task6_q2 -->
## Task 6 - Q2: what is waiting time associated with?

**Population: ANCHORED visits only** (`wait_hours > 0`; 15,769 visits in variant a, 15,466 in variant c), is_partial excluded, Cargo/Tanker, 2021 and 2024 pooled. Month, day of week and hour are those of `arrival_ts` in the **port's local time** (for an anchored visit, the start of waiting).
Scopes: all ports pooled, and each port alone (port is confounded with vessel type and length: the share of Cargo among anchored visits is 56% in LA_LB, 17% in HOU and 19% in NYNJ).
**Length classes** (AIS `length`, missing for 303 anchored visits, which are dropped for that factor only): <150, 150-199, 200-249, 250-299, >=300 m. Chosen from the data: the length distribution of anchored visits (median 183 m, quartiles 162 / 228 m) is bimodal with a sharp peak at about 175-200 m and a second mode at about 225-250 m, a trough between them and a thin tail above 300 m (589 visits);
round 50 m edges keep the 175-200 m peak in one class, keep every class above 500 visits in the pooled data, and approximate common ship-size classes (not an exact mapping: AIS length is only a proxy for ship class).
**Tests.** Kruskal-Wallis per factor and scope; effect size epsilon squared = H (n + 1) / (n^2 - 1) (rules of thumb: < 0.01 negligible, < 0.08 weak, < 0.26 moderate, above relatively strong); the Holm p-value in the table is Holm-adjusted across all 25 Kruskal-Wallis tests of the variant; post-hoc = pairwise Mann-Whitney U with Holm correction within each factor and scope (rank-biserial r reported); group medians have 95% percentile-bootstrap CIs (2000 resamples, fixed seed).
Groups with fewer than 30 visits are left out of that factor and scope.
**All p-values and CIs treat visits as independent. Visits that are close in time are correlated (the same weather, queue or vessel), so they are too small / too narrow ("optimistic"). With 15,000 visits almost any difference is "significant", so the effect sizes matter more than the p-values.**

### Kruskal-Wallis and effect sizes - ANCHORED visits, variant (a) headline and (c) robustness

| factor       | scope   |   groups tested |   n visits (a) |   H (a) | Holm p (a)   |   epsilon^2 (a) | effect (a)   | Holm p (c)   |   epsilon^2 (c) | effect (c)   |
|:-------------|:--------|----------------:|---------------:|--------:|:-------------|----------------:|:-------------|:-------------|----------------:|:-------------|
| port         | ALL     |               3 |          15769 |   725.7 | <0.001       |          0.046  | weak         | <0.001       |          0.0443 | weak         |
| vessel_type  | ALL     |               2 |          15769 |     8.9 | 0.028        |          0.0006 | negligible   | 0.124        |          0.0004 | negligible   |
| vessel_type  | LA_LB   |               2 |           1996 |    52.6 | <0.001       |          0.0263 | weak         | <0.001       |          0.0252 | weak         |
| vessel_type  | HOU     |               2 |          13047 |    31.5 | <0.001       |          0.0024 | negligible   | <0.001       |          0.0025 | negligible   |
| vessel_type  | NYNJ    |               2 |            726 |     7   | 0.075        |          0.0096 | negligible   | 0.110        |          0.0095 | negligible   |
| length_class | ALL     |               5 |          15466 |   347.3 | <0.001       |          0.0225 | weak         | <0.001       |          0.0214 | weak         |
| length_class | LA_LB   |               5 |           1962 |   253.3 | <0.001       |          0.1292 | moderate     | <0.001       |          0.1258 | moderate     |
| length_class | HOU     |               5 |          12794 |   157   | <0.001       |          0.0123 | weak         | <0.001       |          0.0121 | weak         |
| length_class | NYNJ    |               3 |            659 |    34   | <0.001       |          0.0517 | weak         | <0.001       |          0.0595 | weak         |
| month        | ALL     |              12 |          15769 |    83   | <0.001       |          0.0053 | negligible   | <0.001       |          0.0057 | negligible   |
| month        | LA_LB   |              12 |           1996 |    71.8 | <0.001       |          0.036  | weak         | <0.001       |          0.0391 | weak         |
| month        | HOU     |              12 |          13047 |    92.7 | <0.001       |          0.0071 | negligible   | <0.001       |          0.0077 | negligible   |
| month        | NYNJ    |              12 |            726 |    12.6 | 1.000        |          0.0173 | weak         | 1.000        |          0.0154 | weak         |
| day_of_week  | ALL     |               7 |          15769 |     3.3 | 1.000        |          0.0002 | negligible   | 1.000        |          0.0002 | negligible   |
| day_of_week  | LA_LB   |               7 |           1996 |     8.7 | 1.000        |          0.0043 | negligible   | 1.000        |          0.0041 | negligible   |
| day_of_week  | HOU     |               7 |          13047 |     2.2 | 1.000        |          0.0002 | negligible   | 1.000        |          0.0001 | negligible   |
| day_of_week  | NYNJ    |               7 |            726 |     6.7 | 1.000        |          0.0092 | negligible   | 1.000        |          0.0096 | negligible   |
| hour         | ALL     |              24 |          15769 |    83.8 | <0.001       |          0.0053 | negligible   | <0.001       |          0.0059 | negligible   |
| hour         | LA_LB   |              24 |           1996 |    40.8 | 0.101        |          0.0204 | weak         | 0.182        |          0.02   | weak         |
| hour         | HOU     |              24 |          13047 |    64.6 | <0.001       |          0.0049 | negligible   | <0.001       |          0.0054 | negligible   |
| hour         | NYNJ    |               9 |            395 |     9.8 | 1.000        |          0.0249 | weak         | 0.757        |          0.032  | weak         |
| hour_block   | ALL     |               6 |          15769 |    58.8 | <0.001       |          0.0037 | negligible   | <0.001       |          0.0042 | negligible   |
| hour_block   | LA_LB   |               6 |           1996 |    13   | 0.166        |          0.0065 | negligible   | 0.182        |          0.0067 | negligible   |
| hour_block   | HOU     |               6 |          13047 |    45.2 | <0.001       |          0.0035 | negligible   | <0.001       |          0.0038 | negligible   |
| hour_block   | NYNJ    |               6 |            726 |    25.6 | 0.001        |          0.0352 | weak         | <0.001       |          0.0387 | weak         |

### Group medians (hours, 95% bootstrap CI) - ANCHORED visits, variant (a)

**Port** (all ports pooled)

| port   | All ports                 | LA_LB    | HOU      | NYNJ     |
|:--------|:--------------------------|:---------|:---------|:---------|
| LA_LB   | 55.1 (50.7-59.2), n=1996  | (n < 30) | (n < 30) | (n < 30) |
| HOU     | 40.3 (39.4-41.1), n=13047 | (n < 30) | (n < 30) | (n < 30) |
| NYNJ    | 14.4 (13.4-16.1), n=726   | (n < 30) | (n < 30) | (n < 30) |

**Vessel type**

| group   | All ports                 | LA_LB                    | HOU                       | NYNJ                    |
|:--------|:--------------------------|:-------------------------|:--------------------------|:------------------------|
| Cargo   | 41.8 (39.7-44.0), n=3499  | 70.9 (63.5-78.2), n=1111 | 36.2 (34.3-38.2), n=2248  | 19.3 (12.4-25.2), n=140 |
| Tanker  | 39.3 (38.5-40.1), n=12270 | 44.2 (40.3-48.9), n=885  | 41.0 (40.2-42.2), n=10799 | 14.1 (13.1-15.4), n=586 |

**Length class**

| group     | All ports                | LA_LB                    | HOU                      | NYNJ                    |
|:----------|:-------------------------|:-------------------------|:-------------------------|:------------------------|
| <150 m    | 30.3 (28.6-32.0), n=2995 | 8.0 (5.7-9.7), n=128     | 33.0 (31.2-34.7), n=2730 | 9.5 (6.7-11.0), n=137   |
| 150-199 m | 39.9 (38.8-41.1), n=7375 | 39.6 (34.9-44.2), n=711  | 42.4 (41.1-43.7), n=6292 | 16.5 (14.8-17.6), n=372 |
| 200-249 m | 43.9 (41.6-46.2), n=2782 | 70.6 (56.5-80.8), n=338  | 44.1 (42.2-47.0), n=2294 | 16.8 (14.0-19.9), n=150 |
| 250-299 m | 44.3 (40.7-46.0), n=1725 | 76.0 (67.7-85.3), n=426  | 38.6 (34.9-41.0), n=1273 | (n < 30)                |
| >=300 m   | 63.4 (56.2-71.3), n=589  | 92.0 (83.4-104.2), n=359 | 48.5 (44.5-53.3), n=205  | (n < 30)                |

**Hour of arrival, 4-hour blocks (port local time)**

| group   | All ports                | LA_LB                   | HOU                      | NYNJ                    |
|:--------|:-------------------------|:------------------------|:-------------------------|:------------------------|
| 00-03   | 41.0 (39.3-42.9), n=1888 | 70.2 (51.1-97.0), n=179 | 41.7 (40.0-43.6), n=1624 | 13.0 (11.0-18.1), n=85  |
| 04-07   | 36.9 (35.2-38.5), n=2597 | 57.7 (49.3-70.2), n=517 | 36.6 (34.9-38.2), n=1916 | 13.0 (11.6-14.8), n=164 |
| 08-11   | 35.5 (33.7-37.6), n=3021 | 46.4 (38.8-54.9), n=376 | 37.1 (34.7-39.4), n=2477 | 12.2 (9.9-14.6), n=168  |
| 12-15   | 41.2 (39.0-43.9), n=2828 | 50.8 (43.9-62.0), n=372 | 42.4 (39.7-44.9), n=2331 | 14.0 (10.7-16.9), n=125 |
| 16-19   | 43.6 (41.6-45.5), n=2851 | 65.2 (48.6-76.7), n=303 | 43.2 (41.5-45.3), n=2463 | 18.1 (15.0-24.8), n=85  |
| 20-23   | 39.8 (38.5-41.9), n=2584 | 57.7 (41.9-66.3), n=249 | 40.3 (38.8-42.5), n=2236 | 16.7 (15.1-21.7), n=99  |

**Day of week of arrival (port local time)**

| group   | All ports                | LA_LB                   | HOU                      | NYNJ                    |
|:--------|:-------------------------|:------------------------|:-------------------------|:------------------------|
| Mon     | 38.8 (37.2-41.1), n=2376 | 48.6 (42.3-61.7), n=365 | 39.0 (37.2-41.5), n=1909 | 13.3 (12.2-18.0), n=102 |
| Tue     | 39.8 (37.9-41.6), n=2192 | 65.0 (50.9-75.3), n=266 | 39.5 (37.6-41.3), n=1830 | 17.9 (13.5-23.7), n=96  |
| Wed     | 38.8 (36.6-40.9), n=2287 | 49.3 (42.3-57.7), n=263 | 39.4 (37.1-42.2), n=1914 | 16.1 (12.7-17.8), n=110 |
| Thu     | 39.6 (37.3-41.7), n=2302 | 53.9 (45.0-73.8), n=307 | 40.5 (38.5-42.7), n=1887 | 14.2 (11.3-16.4), n=108 |
| Fri     | 40.0 (38.4-42.4), n=2241 | 57.7 (50.0-72.1), n=247 | 40.5 (39.0-42.9), n=1892 | 15.1 (11.2-16.9), n=102 |
| Sat     | 41.6 (39.0-44.7), n=2200 | 65.1 (55.2-76.8), n=277 | 41.6 (39.3-44.8), n=1818 | 12.8 (10.1-14.8), n=105 |
| Sun     | 40.2 (37.8-42.2), n=2171 | 51.1 (39.0-62.8), n=271 | 40.9 (38.9-43.7), n=1797 | 14.7 (11.1-20.0), n=103 |

**Month of arrival (port local time; 2021 and 2024 pooled)**

| group   | All ports                | LA_LB                    | HOU                      | NYNJ                   |
|:--------|:-------------------------|:-------------------------|:-------------------------|:-----------------------|
| Jan     | 38.4 (34.8-41.7), n=1150 | 49.0 (39.0-69.3), n=128  | 39.2 (35.2-43.5), n=971  | 11.6 (9.3-16.8), n=51  |
| Feb     | 41.9 (38.6-45.4), n=1138 | 48.8 (39.5-76.9), n=134  | 43.4 (40.2-48.5), n=951  | 11.7 (9.5-14.8), n=53  |
| Mar     | 42.9 (40.5-46.5), n=1306 | 50.1 (44.9-63.6), n=171  | 44.4 (40.9-48.4), n=1074 | 12.4 (10.4-15.1), n=61 |
| Apr     | 36.2 (33.4-39.4), n=1294 | 74.7 (55.5-84.4), n=183  | 35.5 (32.2-38.5), n=1035 | 16.7 (10.9-23.1), n=76 |
| May     | 42.6 (40.6-45.9), n=1472 | 48.8 (37.4-62.8), n=215  | 45.5 (41.9-48.7), n=1170 | 15.8 (12.7-19.8), n=87 |
| Jun     | 40.0 (38.0-42.6), n=1358 | 58.7 (42.7-73.7), n=198  | 40.3 (38.2-43.4), n=1096 | 18.1 (15.4-21.6), n=64 |
| Jul     | 45.1 (42.1-48.6), n=1376 | 57.6 (49.3-67.7), n=186  | 45.5 (42.3-49.1), n=1132 | 14.3 (12.3-19.5), n=58 |
| Aug     | 39.1 (36.8-42.1), n=1481 | 96.0 (73.3-120.9), n=225 | 38.3 (35.8-41.0), n=1180 | 13.8 (10.3-17.6), n=76 |
| Sep     | 39.1 (36.3-42.1), n=1354 | 71.0 (55.2-85.1), n=177  | 38.5 (35.8-41.4), n=1112 | 14.7 (12.8-20.2), n=65 |
| Oct     | 38.1 (36.0-40.7), n=1408 | 45.2 (36.4-55.8), n=168  | 38.7 (36.0-41.0), n=1198 | 13.3 (8.7-17.8), n=42  |
| Nov     | 38.1 (34.7-40.5), n=1293 | 45.5 (35.2-65.9), n=110  | 38.8 (35.6-42.6), n=1130 | 14.4 (9.8-16.6), n=53  |
| Dec     | 34.7 (32.2-37.0), n=1139 | 22.4 (16.7-30.7), n=101  | 36.9 (34.0-39.2), n=998  | 19.6 (9.6-30.6), n=40  |

(The hourly table, 24 groups, is in `tables/q2_group_medians.csv`.)

### Post-hoc pairwise comparisons - variant (a)

| scope   | factor       |   pairs |   significant (Holm < 0.05) | largest significant contrast                    |
|:--------|:-------------|--------:|----------------------------:|:------------------------------------------------|
| ALL     | port         |       3 |                           3 | LA_LB (55.1 h) vs NYNJ (14.4 h), r = 0.58       |
| ALL     | vessel_type  |       1 |                           1 | Cargo (41.8 h) vs Tanker (39.3 h), r = 0.03     |
| ALL     | length_class |      10 |                           9 | <150 m (30.3 h) vs >=300 m (63.4 h), r = -0.36  |
| ALL     | month        |      66 |                          15 | 7 (45.1 h) vs 12 (34.7 h), r = 0.16             |
| ALL     | day_of_week  |      21 |                           0 | -                                               |
| ALL     | hour         |     276 |                          12 | 7 (34.4 h) vs 19 (45.2 h), r = -0.15            |
| ALL     | hour_block   |      15 |                           9 | 08-11 (35.5 h) vs 16-19 (43.6 h), r = -0.10     |
| LA_LB   | vessel_type  |       1 |                           1 | Cargo (70.9 h) vs Tanker (44.2 h), r = 0.19     |
| LA_LB   | length_class |      10 |                           8 | <150 m (8.0 h) vs >=300 m (92.0 h), r = -0.73   |
| LA_LB   | month        |      66 |                          15 | 8 (96.0 h) vs 12 (22.4 h), r = 0.48             |
| LA_LB   | day_of_week  |      21 |                           0 | -                                               |
| LA_LB   | hour         |     276 |                           1 | 5 (71.1 h) vs 9 (34.6 h), r = 0.29              |
| LA_LB   | hour_block   |      15 |                           0 | -                                               |
| HOU     | vessel_type  |       1 |                           1 | Cargo (36.2 h) vs Tanker (41.0 h), r = -0.08    |
| HOU     | length_class |      10 |                           8 | <150 m (33.0 h) vs >=300 m (48.5 h), r = -0.21  |
| HOU     | month        |      66 |                          15 | 4 (35.5 h) vs 7 (45.5 h), r = -0.16             |
| HOU     | day_of_week  |      21 |                           0 | -                                               |
| HOU     | hour         |     276 |                           6 | 5 (35.8 h) vs 19 (45.5 h), r = -0.15            |
| HOU     | hour_block   |      15 |                           6 | 04-07 (36.6 h) vs 16-19 (43.2 h), r = -0.10     |
| NYNJ    | vessel_type  |       1 |                           1 | Cargo (19.3 h) vs Tanker (14.1 h), r = 0.14     |
| NYNJ    | length_class |       3 |                           2 | <150 m (9.5 h) vs 150-199 m (16.5 h), r = -0.33 |
| NYNJ    | month        |      66 |                           0 | -                                               |
| NYNJ    | day_of_week  |      21 |                           0 | -                                               |
| NYNJ    | hour         |      36 |                           0 | -                                               |
| NYNJ    | hour_block   |      15 |                           4 | 08-11 (12.2 h) vs 20-23 (16.7 h), r = -0.27     |

(All pairs are in `tables/q2_posthoc.csv`.)

### Do the conclusions change in variant (c)?

Rows where the significance (Holm p < 0.05) or the effect-size class differs between (a) and (c): ALL vessel_type (a: eps2 0.0006 negligible, Holm p 0.028; c: eps2 0.0004 negligible, Holm p 0.124). In every other row both variants agree; see the table for the numbers.

### Figures

`figures/q2_port.png`, `q2_vessel_type.png`, `q2_length_class.png`, `q2_month.png`, `q2_day_of_week.png`, `q2_hour.png` (median with bootstrap 95% CI per group; panels = all ports and each port; the title of each panel shows the Kruskal-Wallis effect size), and `q2_effect_sizes.png` (epsilon squared of every factor and scope, variants a and c).

### Answer to Q2 (plain language; associations, not causes)

1. **Port is the factor most strongly associated with how long anchored ships wait**: median 55 h in LA_LB, 40 h in HOU and 14 h in NYNJ (epsilon squared 0.046, weak; LA_LB vs NYNJ r = 0.58).
2. **Bigger ships wait longer, most clearly in LA_LB.** In LA_LB the median rises from 8 h for ships under 150 m to 92 h for ships of 300 m or more (epsilon squared 0.13, moderate; largest contrast r = 0.73).
   In HOU the same direction is weak (33 -> 49 h, epsilon squared 0.012); in NYNJ only three classes have enough visits (9 h under 150 m vs 17 h at 200-249 m, epsilon squared 0.052). The visit table cannot say why (for example berth or channel restrictions for large ships, or ship type).
3. **Cargo vs Tanker is not associated with the wait when all ports are pooled** (medians 41.8 vs 39.3 h, epsilon squared 0.0006, negligible). In LA_LB cargo ships wait longer (71 vs 44 h, epsilon squared 0.026, weak), but LA_LB cargo ships are also larger (median length 230 m vs 186 m for tankers), so type and size are mixed up and were not separated here.
4. **Month: a weak association, mostly in LA_LB** (epsilon squared 0.036; median 96 h for August vs 22 h for December), which is consistent with the August 2021 queue peak seen in Q1 (years are pooled here, so month and year are mixed; see Q3 for same-month comparisons). In HOU and when all ports are pooled the month effect is negligible (0.007 and 0.005).
5. **Day of week is not associated with the wait** (epsilon squared <= 0.009 in every scope; no pair significant after Holm).
6. **Hour of arrival: negligible to weak.** Pooled epsilon squared is 0.005 (24 groups) / 0.004 (4-hour blocks). Ships arriving at 16-19 h local time waited a little longer than those arriving at 08-11 h (43.6 vs 35.5 h; r = 0.10), a small difference. LA_LB and NYNJ hourly estimates are very noisy.
7. **Robustness:** the epsilon-squared values of variants (a) and (c) differ by at most 0.008 in any of the 25 factor/scope rows, and the only row whose significance changes is the negligible pooled vessel-type effect (see the (a) vs (c) section).

### Limitations (Q2)

- Associations only: factors are analysed one at a time (marginally), not jointly; port, vessel type, length and year are related to each other. Only the within-port scopes partly separate them. No adjustment, no causal claims.
- The p-values and bootstrap intervals are optimistic because the visits are autocorrelated (see above); "significant" mostly means "n is large". Judge by effect size and by the group medians.
- Waiting time is estimated from GPS; there are no official timestamps. Container ships and bulk carriers cannot be separated; length is only a proxy for ship class; HOU includes Texas City, Galveston and Freeport.
- Anchored visits only: the share of ships that anchored at all (the other half of "does a ship wait") is not modelled here.
- Hour and weekday are of the *arrival at anchor* in local time, not of the berthing; daylight-saving shifts are handled by the time-zone conversion.
- NYNJ has few anchored visits (726); its hourly and length results rest on very few groups and are weak.
<!-- END task6_q2 -->

<!-- BEGIN task7_draft_berth -->
## Task 7 - Draft and berth (short version)

**Population: ALL visits (anchored or not)** that have the stated fields; is_partial excluded, Cargo/Tanker. Berth time = `berth_hours_w` (winsorized at the 99th percentile, 257 h); medians and Spearman correlations do not depend on the cap.

### Draft before vs after: how many visits have both?

Visits with both `draft_before` and `draft_after`: **14,831 of 16,592 in 2021 (89.4%) and 17,962 of 18,211 in 2024 (98.6%)**
(32,793 in total). By port and year:

| port   |   year |   visits |   visits with both drafts |   share of visits (%) |
|:-------|-------:|---------:|--------------------------:|----------------------:|
| HOU    |   2021 |     9033 |                      8115 |                  89.8 |
| HOU    |   2024 |    11018 |                     10903 |                  99   |
| LA_LB  |   2021 |     3724 |                      3260 |                  87.5 |
| LA_LB  |   2024 |     3477 |                      3423 |                  98.4 |
| NYNJ   |   2021 |     3835 |                      3456 |                  90.1 |
| NYNJ   |   2024 |     3716 |                      3636 |                  97.8 |

Coverage is lowest for LA_LB 2021 (87.5%) and highest for HOU 2024 (99.0%). The draft is a field entered by the crew in the AIS message, not measured, and is often not updated; the Role A notes say it is filled in only for part of the raw positions.
Visits without both drafts may differ systematically from those with both, so the results below describe the visits with both drafts, not all visits.

### Did the draft change during the visit?

Status uses my threshold of 0.5 m (sensitivity: the 1 m version is in `tables/q7_draft_by_port_type.csv`): draft decreased = ship probably unloaded, increased = ship probably loaded. Shown per year (the two years behave very differently, see below); pooled rows and Wilcoxon signed-rank p-values are in the CSV.

| port   | vessel type   |   year |   visits with both drafts |   median draft before (m) |   median draft after (m) |   median change (m) |   % decreased (> 0.5 m) |   % increased (> 0.5 m) |   % no clear change |
|:-------|:--------------|-------:|--------------------------:|--------------------------:|-------------------------:|--------------------:|------------------------:|------------------------:|--------------------:|
| HOU    | Cargo         |   2021 |                      2846 |                      10.2 |                     10.2 |                 0   |                     6.6 |                     6   |                87.4 |
| HOU    | Cargo         |   2024 |                      3392 |                       8.3 |                      8.4 |                 0   |                    18.2 |                    18.8 |                63   |
| HOU    | Tanker        |   2021 |                      5269 |                      10   |                     10.7 |                 0   |                     4   |                    15.9 |                80.1 |
| HOU    | Tanker        |   2024 |                      7511 |                       8   |                      9.2 |                 0.6 |                    11.1 |                    50.3 |                38.5 |
| LA_LB  | Cargo         |   2021 |                      2636 |                      12.6 |                     12.4 |                 0   |                    11.7 |                     3.1 |                85.2 |
| LA_LB  | Cargo         |   2024 |                      2611 |                      11   |                     10.5 |                -0.1 |                    38.9 |                     7.7 |                53.4 |
| LA_LB  | Tanker        |   2021 |                       624 |                      13.3 |                     13   |                 0   |                    10.9 |                     0.6 |                88.5 |
| LA_LB  | Tanker        |   2024 |                       812 |                      11.5 |                     10.4 |                -0.3 |                    47.8 |                     6   |                46.2 |
| NYNJ   | Cargo         |   2021 |                      2536 |                      12.6 |                     12.4 |                 0   |                    11.8 |                     3.3 |                85   |
| NYNJ   | Cargo         |   2024 |                      2685 |                      11.3 |                     11   |                -0.1 |                    35   |                     8.2 |                56.8 |
| NYNJ   | Tanker        |   2021 |                       920 |                      11.5 |                     11.3 |                 0   |                    13.4 |                     1.3 |                85.3 |
| NYNJ   | Tanker        |   2024 |                       951 |                       9.9 |                      8.6 |                 0   |                    33.6 |                     4.7 |                61.6 |

**Warning - the two years are not comparable for draft.** In 2021 78% of the visits have exactly the same draft before and after, in 2024 only 31%, and the median `draft_before` is 11.3 m in 2021 vs 8.9 m in 2024. The share of visits with a clear draft change is several times higher in 2024 in every port and type.
This looks like a difference in how the draft is reported or processed between the 2021 and 2024 source data, not a real difference in cargo operations. One possible mechanism: visits/ALGORITHM.md says that missing static values are filled with the last known value in `dim_vessel`, which would make draft_before equal draft_after more often wherever the crew updates the draft less often. It should be checked with Role A/B before any loaded/unloaded analysis across years.

Overall, 16.2% of the 32,793 visits show a draft decrease, 18.7% an increase and 65.1% no clear change; 52.2% have exactly the same draft before and after.

### Berth time vs vessel length (all visits with a known length, variant a)

Spearman correlation between length and winsorized berth time (variant a headline, c robustness):

| scope      |   rho (a) |   rho (c) |   n (a) |
|:-----------|----------:|----------:|--------:|
| ALL        |      0.24 |      0.24 |   34283 |
| ALL Cargo  |      0.25 |      0.25 |   17309 |
| ALL Tanker |      0.3  |      0.3  |   16974 |
| HOU        |      0.19 |      0.2  |   19684 |
| LA_LB      |      0.54 |      0.54 |    7117 |
| NYNJ       |      0.33 |      0.34 |    7482 |

Median berth time (hours, bootstrap 95% CI) by length class (same classes as Q2):

| length_class   | ALL              | LA_LB               | HOU              | NYNJ             |
|:---------------|:-----------------|:--------------------|:-----------------|:-----------------|
| <150 m         | 26.4 (25.6-27.1) | 10.5 (9.4-13.7)     | 30.7 (29.5-31.7) | 10.4 (9.1-12.4)  |
| 150-199 m      | 41.2 (40.5-41.8) | 35.1 (33.5-36.4)    | 44.9 (44.2-45.7) | 32.4 (31.0-33.6) |
| 200-249 m      | 43.6 (42.9-44.4) | 38.0 (37.1-40.5)    | 48.2 (47.5-49.0) | 25.1 (24.1-26.3) |
| 250-299 m      | 38.1 (37.5-38.8) | 45.4 (43.7-46.6)    | 42.5 (41.9-43.0) | 25.3 (24.5-26.0) |
| >=300 m        | 60.4 (58.5-62.1) | 109.7 (108.7-111.1) | 50.4 (49.1-51.8) | 42.8 (42.0-43.6) |

Median berth time by draft status (visits with both drafts, winsorized):

| port   | status          |   visits |   median berth h (winsorized) |
|:-------|:----------------|---------:|------------------------------:|
| HOU    | decreased       |     1853 |                          49.8 |
| HOU    | increased       |     5427 |                          48   |
| HOU    | no clear change |    11738 |                          39.2 |
| LA_LB  | decreased       |     1780 |                          63.9 |
| LA_LB  | increased       |      335 |                          55.8 |
| LA_LB  | no clear change |     4568 |                          47.1 |
| NYNJ   | decreased       |     1681 |                          38.9 |
| NYNJ   | increased       |      359 |                          35.6 |
| NYNJ   | no clear change |     5052 |                          28.5 |

Figures: `figures/q7_draft_change.png` (histogram of the draft change by port, vessel type and year), `figures/q7_berth_vs_length.png` (density of berth time vs length per port; median by length class and vessel type).

### Answer (plain language; associations only)

1. **Draft is available for about 94% of the visits** (89.4% in 2021, 98.6% in 2024), so any loaded/unloaded analysis covers only that part and the 2021 sample is somewhat smaller.
2. **The draft change is not usable across years** (see the warning: 78% unchanged in 2021 vs 31% in 2024). Within 2024 the pattern is consistent with ships unloading in LA_LB (cargo: 39% decreased vs 8% increased) and loading in HOU (tankers: 50% increased vs 11% decreased); this is an interpretation, not a verified cargo status. In 2021 most visits show no change at all.
3. **Longer ships spend longer at berth**: Spearman rho 0.24 for all ports, 0.54 in LA_LB, 0.19 in HOU, 0.33 in NYNJ (variant c: 0.24 overall). The association is weak and port-dependent (see the medians by length class); it does not tell which of size, ship type or cargo operation is behind it. **Surprising value to check:** in LA_LB ships of 300 m or more (n = 2,157; 93% cargo) have a median berth time of 110 h (4.6 days) and 97% of them have a single berth stop, so it is not caused by several stops; it should be looked at in the reliability check (is the berth zone catching ships that are still working elsewhere, or really long stays?).

### Limitations (Task 7)

- Draft is crew-entered, often not updated and missing for part of the visits; "loaded / unloaded" is inferred from a change of at least 0.5 m and is not a verified cargo status. Which direction counts as loading depends on whether the port is an import or export port for that cargo.
- `berth_hours` is the total time of the berth stops (visits/ALGORITHM.md; shifting between berths is not counted), so lay-ups and repairs are included; winsorizing at the 99th percentile limits but does not remove their influence on means.
- Container ships and bulk carriers cannot be separated; HOU includes Texas City, Galveston and Freeport; length is AIS-reported (missing for 1.5% of visits).
- Correlations and group medians are marginal associations; visits are not independent (same vessel returns, same weeks), so intervals are optimistic.
<!-- END task7_draft_berth -->

<!-- BEGIN task8_manual_check -->
## Task 8 - Sample of visits for the reliability check

**What.** `tables/manual_check_sample.csv`: 45 visits, 15 per port (LA_LB, HOU, NYNJ), drawn at random without replacement with fixed seed 20241210 from the prepared dataset (34,803 visits: is_partial excluded, Cargo/Tanker, 2021 and 2024 pooled).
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
<!-- END task8_manual_check -->

<!-- BEGIN manual_check_ai -->
## Reliability check of visits

**Reliability check:** 30 sampled visits (10 per port) were reviewed on maps with automatic checks; 12 correct, 11 roughly correct, 7 errors; the sample over-represents rare visit types, so the shares describe these 30 visits only.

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

1. **Waiting outside the zones is not counted (NYNJ, also HOU).** In 4 sampled visits (NYNJ 3, HOU 1) the ship was stationary at sea, outside every zone, for about 3-8 h before berthing, while `wait_hours` is 0. The two largest cases are NYNJ visits with 7.6 and 7.8 h, 27-33 km from the nearest anchorage zone. This fits the low share of NYNJ visits that anchored (9.7% / 9.5% in 2021 / 2024) and Role B's note that part of the LA queue in 2021 was outside the zones; it suggests waits are **under-estimated** where the waiting place is not in `dim_zone`. The reason the ships stopped (waiting for a berth, a pilot or weather) is not visible in the data. Not quantified for the whole table (it would need all points).
2. **Small harbour craft produce fake visits.** Three NYNJ visits are by 25-29 m vessels typed Tanker. In the whole table 1,377 visits (4.9% in LA_LB, 3.1% in HOU, 5.4% in NYNJ) are by vessels shorter than 50 m; excluding them changes the NYNJ median wait of anchored visits from 14.0 to 15.0 h (2021) and from 14.8 to 17.0 h (2024) (`tables/q1_small_vessel_sensitivity.csv`).
3. **`wait_hours` includes the transit from the anchorage to the berth.** In the 12 sampled visits that anchored, the time slow in the anchorage is on average 94% of `wait_hours`; in the sampled HOU visits the difference is 1.8-6.5 h per visit. Negligible for waits of days, but large for short waits (e.g. 8.3 h reported vs 4.0 h slow at anchor).
4. **Berth, anchor, berth sequences (possible split calls).** Several visits start with an anchor stop less than 6 h after a berth stop of the same ship (rule: anchor after berth = new visit), and one visit is followed by an anchor stop 5.8 h after leaving its berth. Whether these are one call or two is not decidable from the points.
5. **Other:** silences inside long waits (has_gaps) did not change the times in the sampled visits; one visit is a 24-day stay at a berth (lay-up/repair type, outlier for berth_hours).

### Limitations of the check

- 30 visits, not a random sample of the table (rare strata over-represented), so no error rate for the table can be derived; per-port groups have only 10 visits and the second look covers 10.
- The verdict thresholds (60%, 90%, 2 h, 6 h, 50 m, 6 h neighbour gap) are conservative choices and were not validated.
- The check uses the same zones and speed threshold as the visit algorithm, so it can show inconsistencies and missed waits but cannot validate waiting time against official records (there are none).
- Only the track inside the visit window plus 12 h before and after was examined.
<!-- END manual_check_ai -->
