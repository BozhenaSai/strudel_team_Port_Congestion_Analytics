# Q1 - How long do ships wait at anchor?

Role C, Big Data project *Where Ships Wait*. All numbers below come from `analysis/*.py` (tables in `analysis/tables/`, figures in `analysis/figures/`). Ports: LA_LB, HOU (includes Texas City, Galveston, Freeport), NYNJ. Years 2021 and 2024. All timestamps are UTC (hour/weekday analyses, not used here, are converted to port-local time in `common.py`).

## Data used and definitions

- `fct_port_visit`: 35,332 visits; after excluding `is_partial` 34,803; vessel_type Cargo/Tanker keeps all of them. Berth time is winsorized at the 99th percentile = 257.3 h (10.7 days; caps 349 visits), untrimmed value kept as `berth_hours`. (Berth time is not used in Q1; `wait_hours` is NOT trimmed.)
- **All visits** = every visit, `wait_hours >= 0` (0 = went straight to berth). **Anchored visits** = `wait_hours > 0` (identical to `anchorage_zone_id` not null in this data). Every table says which population it uses.
- Gap variants: **(a)** all visits, **(b)** `has_gaps = false`, **(c)** `max_gap_hours <= 6`. Visits per variant: 34,803 / 27,626 / 34,193. `has_gaps` means a silent period of more than 1 hour (max_gap_hours is <= 1 for every visit without gaps).

## Check against Role B's first numbers (LA_LB)

Role B reported a median of 70.8 h (2021) vs 43.7 h (2024) and a share above 24 h of 24% vs 15%. We reproduce them exactly on the raw table. Two clarifications: (1) Role B's numbers include the `is_partial` visits; (2) the **24% / 15% is the share of ALL visits** (including the ones that never anchored), not the share of anchored visits (which is about 76% / 67%).

| dataset                                           |   year |   n_all |   n_anchored |   median wait, anchored (h) |   % >24 h, of ALL visits |   % >24 h, of ANCHORED visits |
|:--------------------------------------------------|-------:|--------:|-------------:|----------------------------:|-------------------------:|------------------------------:|
| raw table (incl. is_partial) = what Role B used   |   2021 |    3800 |         1214 |                        70.8 |                     24.2 |                          75.8 |
| raw table (incl. is_partial) = what Role B used   |   2024 |    3531 |          815 |                        43.7 |                     15.4 |                          66.8 |
| excluding is_partial (variant a)                  |   2021 |    3724 |         1194 |                        69.9 |                     24.2 |                          75.5 |
| excluding is_partial (variant a)                  |   2024 |    3477 |          802 |                        43.2 |                     15.3 |                          66.5 |
| excluding is_partial + has_gaps=false (variant b) |   2021 |    2505 |          583 |                        40.3 |                     15.2 |                          65.2 |
| excluding is_partial + has_gaps=false (variant b) |   2024 |    2782 |          585 |                        35.4 |                     13.1 |                          62.4 |

## Q1 tables

Headline = variant (a); (c) = robustness check; (b) = lower bound only. `ALL` = the three ports pooled (dominated by HOU, about 55-60% of visits). Columns `median`..`p95` refer to `wait_hours` of the population named in the heading; `% anchored` and `% > 24 h` are percentages.

### Variant (a) all visits [HEADLINE] - population: ANCHORED visits only (wait_hours > 0)

| port   |   year |   visits |   anchored |   % anchored |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|-----------:|-------------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     3724 |       1194 |         32.1 |       69.9 |    105.6 |   148.8 |   246.4 |   321.6 |       75.5 |
| LA_LB  |   2024 |     3477 |        802 |         23.1 |       43.2 |     74.4 |    94.4 |   162.6 |   246.7 |       66.5 |
| HOU    |   2021 |     9033 |       6019 |         66.6 |       38.5 |     59.8 |    76.1 |   128.6 |   179.5 |       66.7 |
| HOU    |   2024 |    11018 |       7028 |         63.8 |       42   |     61.2 |    78.6 |   133   |   172.7 |       69.9 |
| NYNJ   |   2021 |     3835 |        373 |          9.7 |       14   |     19.7 |    25.1 |    41.8 |    54.8 |       26.5 |
| NYNJ   |   2024 |     3716 |        353 |          9.5 |       14.8 |     24.1 |    27.8 |    48   |    80   |       32.9 |
| ALL    |   2021 |    16592 |       7586 |         45.7 |       39.1 |     65.1 |    81.3 |   148   |   214   |       66.1 |
| ALL    |   2024 |    18211 |       8183 |         44.9 |       40.3 |     60.9 |    78.3 |   133.8 |   175.2 |       68   |

### Variant (a) all visits [HEADLINE] - population: ALL visits (wait_hours >= 0; the median is 0 where most ships go straight to berth)

| port   |   year |   visits |   anchored |   % anchored |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|-----------:|-------------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     3724 |       1194 |         32.1 |        0   |     33.9 |    20.7 |   121.4 |   201.6 |       24.2 |
| LA_LB  |   2024 |     3477 |        802 |         23.1 |        0   |     17.2 |     0   |    52.6 |   104.5 |       15.3 |
| HOU    |   2021 |     9033 |       6019 |         66.6 |       18.7 |     39.9 |    53.5 |   105.3 |   148.1 |       44.4 |
| HOU    |   2024 |    11018 |       7028 |         63.8 |       18.2 |     39   |    54.8 |   107.3 |   145.3 |       44.6 |
| NYNJ   |   2021 |     3835 |        373 |          9.7 |        0   |      1.9 |     0   |     0   |    13.7 |        2.6 |
| NYNJ   |   2024 |     3716 |        353 |          9.5 |        0   |      2.3 |     0   |     0   |    14   |        3.1 |
| ALL    |   2021 |    16592 |       7586 |         45.7 |        0   |     29.7 |    34.3 |    89.5 |   140.3 |       30.2 |
| ALL    |   2024 |    18211 |       8183 |         44.9 |        0   |     27.4 |    34.8 |    85.3 |   127.5 |       30.5 |

### Variant (c) max_gap_hours <= 6 [robustness check] - population: ANCHORED visits only (wait_hours > 0)

| port   |   year |   visits |   anchored |   % anchored |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|-----------:|-------------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     3633 |       1146 |         31.5 |       68.3 |    104.5 |   146   |   243.4 |   322.5 |       75.4 |
| LA_LB  |   2024 |     3419 |        781 |         22.8 |       42.6 |     73.6 |    93.3 |   162.6 |   245.5 |       66.1 |
| HOU    |   2021 |     8997 |       5993 |         66.6 |       38.5 |     59.8 |    76.1 |   128.4 |   179.7 |       66.7 |
| HOU    |   2024 |    10786 |       6861 |         63.6 |       41.6 |     60.5 |    77.8 |   131.1 |   169.1 |       69.8 |
| NYNJ   |   2021 |     3722 |        349 |          9.4 |       13.8 |     19.8 |    25.4 |    42.1 |    56.5 |       27.2 |
| NYNJ   |   2024 |     3636 |        336 |          9.2 |       14.4 |     23.6 |    27.4 |    46.4 |    75.4 |       32.4 |
| ALL    |   2021 |    16352 |       7488 |         45.8 |       39   |     64.8 |    81.1 |   146.2 |   212.2 |       66.2 |
| ALL    |   2024 |    17841 |       7978 |         44.7 |       40   |     60.2 |    77.4 |   131.9 |   172.3 |       67.9 |

### Variant (c) max_gap_hours <= 6 [robustness check] - population: ALL visits (wait_hours >= 0; the median is 0 where most ships go straight to berth)

| port   |   year |   visits |   anchored |   % anchored |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|-----------:|-------------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     3633 |       1146 |         31.5 |        0   |     33   |    19.5 |   117.4 |   196.3 |       23.8 |
| LA_LB  |   2024 |     3419 |        781 |         22.8 |        0   |     16.8 |     0   |    52   |   101.1 |       15.1 |
| HOU    |   2021 |     8997 |       5993 |         66.6 |       18.7 |     39.9 |    53.4 |   105.4 |   148   |       44.4 |
| HOU    |   2024 |    10786 |       6861 |         63.6 |       17.9 |     38.5 |    54.4 |   105.7 |   144.4 |       44.4 |
| NYNJ   |   2021 |     3722 |        349 |          9.4 |        0   |      1.9 |     0   |     0   |    12.7 |        2.6 |
| NYNJ   |   2024 |     3636 |        336 |          9.2 |        0   |      2.2 |     0   |     0   |    13.5 |        3   |
| ALL    |   2021 |    16352 |       7488 |         45.8 |        0   |     29.7 |    34.4 |    89.2 |   138.8 |       30.3 |
| ALL    |   2024 |    17841 |       7978 |         44.7 |        0   |     26.9 |    34.5 |    83.8 |   125.1 |       30.4 |

### Variant (b) has_gaps = false [LOWER BOUND: removes long visits] - population: ANCHORED visits only (wait_hours > 0)

| port   |   year |   visits |   anchored |   % anchored |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|-----------:|-------------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     2505 |        583 |         23.3 |       40.3 |     68.2 |    88.9 |   162   |   229.4 |       65.2 |
| LA_LB  |   2024 |     2782 |        585 |         21   |       35.4 |     62.8 |    82.6 |   137   |   206.9 |       62.4 |
| HOU    |   2021 |     6847 |       4306 |         62.9 |       32.3 |     47.3 |    61.6 |   103.3 |   134.5 |       61.5 |
| HOU    |   2024 |     9099 |       5607 |         61.6 |       38.5 |     54.9 |    72.1 |   119.3 |   152   |       67.3 |
| NYNJ   |   2021 |     3121 |        260 |          8.3 |       12.3 |     18.2 |    22.8 |    40   |    50.3 |       23.5 |
| NYNJ   |   2024 |     3272 |        273 |          8.3 |       13.9 |     22   |    25.1 |    45.9 |    73.8 |       29.3 |
| ALL    |   2021 |    12473 |       5149 |         41.3 |       31.4 |     48.2 |    62.1 |   107.4 |   143   |       60   |
| ALL    |   2024 |    15153 |       6465 |         42.7 |       36.9 |     54.2 |    71.1 |   118.8 |   153.4 |       65.3 |

### Variant (b) has_gaps = false [LOWER BOUND: removes long visits] - population: ALL visits (wait_hours >= 0; the median is 0 where most ships go straight to berth)

| port   |   year |   visits |   anchored |   % anchored |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|-----------:|-------------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     2505 |        583 |         23.3 |        0   |     15.9 |     0   |    48.8 |   101.7 |       15.2 |
| LA_LB  |   2024 |     2782 |        585 |         21   |        0   |     13.2 |     0   |    39.5 |    86.1 |       13.1 |
| HOU    |   2021 |     6847 |       4306 |         62.9 |       14.3 |     29.7 |    41.4 |    81.3 |   113.7 |       38.7 |
| HOU    |   2024 |     9099 |       5607 |         61.6 |       15.2 |     33.8 |    48.4 |    92.7 |   129.4 |       41.5 |
| NYNJ   |   2021 |     3121 |        260 |          8.3 |        0   |      1.5 |     0   |     0   |     9.5 |        2   |
| NYNJ   |   2024 |     3272 |        273 |          8.3 |        0   |      1.8 |     0   |     0   |    11.6 |        2.4 |
| ALL    |   2021 |    12473 |       5149 |         41.3 |        0   |     19.9 |    23.7 |    63.5 |    97.3 |       24.8 |
| ALL    |   2024 |    15153 |       6465 |         42.7 |        0   |     23.1 |    29.3 |    74   |   110.1 |       27.8 |

Variant (c) stays within about 2 hours of (a) for every median, so it is the robustness check. Variant (b) is shown only as a lower bound: it removes the visits with silent periods, and those are disproportionately the long ones (see next section).

## How much do the conclusions change with gap handling?

| port   | variant                                                 |   median anch. 2021 |   median anch. 2024 |   % of all >24 h, 2021 |   % of all >24 h, 2024 |   n anchored 2021 |   n anchored 2024 |
|:-------|:--------------------------------------------------------|--------------------:|--------------------:|-----------------------:|-----------------------:|------------------:|------------------:|
| LA_LB  | (a) all visits [HEADLINE]                               |                69.9 |                43.2 |                   24.2 |                   15.3 |              1194 |               802 |
| LA_LB  | (c) max_gap_hours <= 6 [robustness check]               |                68.3 |                42.6 |                   23.8 |                   15.1 |              1146 |               781 |
| LA_LB  | (b) has_gaps = false [LOWER BOUND: removes long visits] |                40.3 |                35.4 |                   15.2 |                   13.1 |               583 |               585 |
| HOU    | (a) all visits [HEADLINE]                               |                38.5 |                42   |                   44.4 |                   44.6 |              6019 |              7028 |
| HOU    | (c) max_gap_hours <= 6 [robustness check]               |                38.5 |                41.6 |                   44.4 |                   44.4 |              5993 |              6861 |
| HOU    | (b) has_gaps = false [LOWER BOUND: removes long visits] |                32.3 |                38.5 |                   38.7 |                   41.5 |              4306 |              5607 |
| NYNJ   | (a) all visits [HEADLINE]                               |                14   |                14.8 |                    2.6 |                    3.1 |               373 |               353 |
| NYNJ   | (c) max_gap_hours <= 6 [robustness check]               |                13.8 |                14.4 |                    2.6 |                    3   |               349 |               336 |
| NYNJ   | (b) has_gaps = false [LOWER BOUND: removes long visits] |                12.3 |                13.9 |                    2   |                    2.4 |               260 |               273 |

The gap filter is **not neutral**: in LA_LB, 51% of anchored visits in 2021 have gaps versus 27% in 2024 (and 24% / 18% of the visits that did not anchor). A plausible reason (not tested) is that long waits are more likely to contain a silent period, or that ships at outer anchorages are received less well, so variant (b) cuts away mainly long waits and shrinks LA_LB 2021 the most. Decision: (a) is the headline, (c) the robustness check, and (b) only a lower bound for waiting time, because it removes long visits; the gaps themselves are mostly NOAA coverage outages (Role B's notes), not ships turning AIS off.

## Tail of the wait distribution (anchored visits, variant a)

| port   |   year |   anchored |   p99 h |   max h |   % > 7 d |   % > 14 d |
|:-------|-------:|-----------:|--------:|--------:|----------:|-----------:|
| LA_LB  |   2021 |       1194 |     514 |     994 |      21.2 |        4.4 |
| LA_LB  |   2024 |        802 |     482 |     740 |       9.5 |        3   |
| HOU    |   2021 |       6019 |     331 |     944 |       5.8 |        1   |
| HOU    |   2024 |       7028 |     292 |     944 |       5.4 |        0.6 |
| NYNJ   |   2021 |        373 |      98 |     172 |       0.3 |        0   |
| NYNJ   |   2024 |        353 |     143 |     174 |       0.3 |        0   |
| ALL    |   2021 |       7586 |     379 |     994 |       7.9 |        1.5 |
| ALL    |   2024 |       8183 |     319 |     944 |       5.6 |        0.9 |

Waits of several weeks (up to 994 h = 41 days) are probably not queueing for a berth (lay-up, waiting for orders, lightering/bunkering) - the wait is *time at anchor before the first berth stop*, nothing more. The p95 and p99 are therefore reported, and no result relies on the mean.

## Figures

- `figures/q1_hist_anchored_a_all.png`, `q1_hist_anchored_b_no_gaps.png`, `q1_hist_anchored_c_gap_le6.png`: histogram of `wait_hours` for **anchored visits**, log x-axis, one panel per port, 2021 (dashed outline) vs 2024 (filled); vertical lines = medians; y = % of that port-year's anchored visits per bin.
- `figures/q1_summary_variants.png`: median wait of anchored visits and share of ALL visits above 24 h, per port and year, for variants (a), (b), (c) (columns ordered as in the files; (b) is the lower bound).
- `figures/q1_queue_daily.png`: daily number of ships waiting at anchor per port (rows) and year (columns), variant (a) with the 7-day average of (b) overlaid.

## Queue dynamics (Task 4)

Queue = number of anchored visits (wait_hours > 0) whose interval [arrival_ts, berth_ts] contains a given hour; daily value = mean over the 24 hours of the port's local day (daily max is in `tables/q1_queue_daily.csv`). Population: anchored visits, `is_partial` excluded.

Monthly mean number of ships waiting at anchor, variant (a):

| port   |   year |    1 |    2 |    3 |    4 |    5 |    6 |    7 |    8 |    9 |   10 |   11 |   12 |
|:-------|-------:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| HOU    |   2021 | 31.8 | 43.6 | 47.6 | 36.4 | 44.4 | 40.9 | 42.7 | 42   | 42.7 | 45.4 | 43.3 | 32.6 |
| HOU    |   2024 | 37.4 | 48.4 | 53.9 | 42.7 | 55.9 | 51   | 57.8 | 56.6 | 47.4 | 48.2 | 49   | 39.1 |
| LA_LB  |   2021 |  9   | 10.8 | 10.2 | 20   | 12.8 | 14.3 | 15.2 | 25.3 | 22.4 | 16.3 | 11   |  5.4 |
| LA_LB  |   2024 |  4.7 |  7.3 |  8.2 |  6.2 |  7.5 |  9   |  8.5 |  7.7 |  7.6 |  5.5 |  5.2 |  4.1 |
| NYNJ   |   2021 |  0.6 |  0.6 |  0.8 |  1   |  1.3 |  1   |  0.5 |  0.9 |  1.5 |  0.4 |  0.9 |  0.7 |
| NYNJ   |   2024 |  0.5 |  0.6 |  0.6 |  1.2 |  1.9 |  1.1 |  1.5 |  1.2 |  1   |  0.7 |  0.7 |  0.7 |

Within-year summary, variant (a):

| port   |   year |   mean queue |   Jan-Jun |   Jul-Dec |   Jan-Mar |   Oct-Dec |   max daily mean | date of max   |   OLS slope (ships / 30 d) |   Spearman rho |     p |
|:-------|-------:|-------------:|----------:|----------:|----------:|----------:|-----------------:|:--------------|---------------------------:|---------------:|------:|
| HOU    |   2021 |         41.1 |      40.8 |      41.4 |      40.9 |      40.4 |             75.1 | 2021-03-01    |                       0.08 |           0.07 | 0.165 |
| HOU    |   2024 |         49   |      48.2 |      49.7 |      46.5 |      45.4 |             89.4 | 2024-07-10    |                       0.07 |           0.04 | 0.498 |
| LA_LB  |   2021 |         14.4 |      12.8 |      15.9 |      10   |      10.9 |             31.4 | 2021-08-13    |                       0.17 |           0.09 | 0.094 |
| LA_LB  |   2024 |          6.8 |       7.2 |       6.4 |       6.7 |       4.9 |             14.1 | 2024-03-01    |                      -0.13 |          -0.19 | 0     |
| NYNJ   |   2021 |          0.8 |       0.9 |       0.8 |       0.7 |       0.7 |              3.6 | 2021-09-26    |                       0    |          -0.04 | 0.463 |
| NYNJ   |   2024 |          1   |       1   |       1   |       0.6 |       0.7 |              5.7 | 2024-05-17    |                       0    |           0.04 | 0.496 |

**Did the LA_LB queue visibly grow over 2021?** Partly. The monthly mean rose from 10.0 ships (Jan-Mar) to a peak in August-September (daily maximum 31.4 on 2021-08-13), and Jul-Dec averaged 15.9 vs 12.8 for Jan-Jun. But it is not a steady build-up: it fell back to 10.9 in Oct-Dec (Jan-Mar was 10.0), the linear trend is weak (Spearman rho 0.09, p = 0.09; descriptive only because days are autocorrelated) and December is very low. In 2024 the LA_LB queue averaged 6.8 ships vs 14.4 in 2021. Variant (b) shows the same peak in August but is an undercount (mean 4.5) because it drops about half of the anchored LA_LB visits in 2021.

**Caveats specific to the queue**

- *Year edges.* Visits cut off at 1 Jan / 31 Dec are excluded (`is_partial`), so the queue is too low in the first and last weeks of each year (e.g. LA_LB 2021, first 14 days: 12.1 with the rule vs 18.1 if partial visits are kept; HOU 2024, last 14 days: 33.5 vs 45.8). January and December values should not be over-interpreted.
- *Suspicious days.* `tables/q1_queue_anomalies.csv` lists 39 days where the queue collapses to under 25% of its surrounding median and 7 days with a burst of new anchored arrivals (more than 3x the surrounding median). Excluding the year edges, the clearest case is HOU 2024-07-06..09 (queue falls to 0.3 ships on 7 July, then 93 anchored arrivals on 9 July vs about 18 per day around it). LA_LB 2021 has several isolated days with a queue of 0 amid queues of 10-20 (e.g. 2021-01-23, 02-07, 03-24, 05-15, 06-26, 08-01, 11-28), and several of them are followed within 1-2 days by a burst of arrivals (2021-02-08, 05-16, 06-28, 08-02). Anchored visits arriving on the burst days do not have shorter waits than other anchored visits (median about 69 h in both ports; the other anchored visits of those years: 70 h in LA_LB, 42 h in HOU), so there is no evidence that visits were split and their wait restarted. But the gold tables cannot tell whether these are real events (weather or port closures) or data outages; this needs a check of daily point counts in Silver by Role A/B. The 7-day averages in the figure smooth these days but do not remove them.
- *Houston includes ships at anchor for reasons other than waiting for a berth*, so a mean of about 41-49 ships at anchor at the same time is an upper bound for 'queue'. It is consistent with the visit table (anchored visits x mean wait / hours in the year).

## Answer to Q1 (plain language)

1. Most visits do not wait at all in NYNJ (only 10% / 10% of visits in 2021 / 2024 anchored), a minority do in LA_LB (32% / 23%), and most do in HOU (67% / 64%).
2. Among visits that anchored, waiting is long and very skewed: the median is about 14-15 h in NYNJ, 39-42 h in HOU and 43-70 h in LA_LB, while the 95th percentile reaches 322 h (LA_LB 2021) and the mean is well above the median.
3. In LA_LB, shorter waiting in 2024 than in 2021 is observed (headline, variant a): median wait of anchored visits 70 h -> 43 h and the share of all visits above 24 h 24% -> 15%. The robustness check (c) gives 68 h -> 43 h. The lower bound (b, which removes long visits) shows a much smaller drop (40 h -> 35 h, 15% -> 13%), so the direction is robust and the size of the drop is uncertain.
4. HOU and NYNJ changed little between the years (HOU median 38.5 -> 42.0 h in (a), 38.5 -> 41.6 h in (c); NYNJ 14.0 -> 14.8 h in (a)); the small increases in 2024 are tested in the Q3 section of results_Q2_Q3.md.
5. The number of ships waiting at the same time in LA_LB averaged 14.4 in 2021 and 6.8 in 2024, with a summer peak in 2021 (August) rather than a steady rise through the year.

## Limits and honest caveats

- Waiting time is **estimated from GPS** (first stop at an anchorage to first stop at berth). There are no official timestamps (pilot, berth, port-authority records) to validate against; Reliability check: 30 sampled visits (10 per port) were reviewed on maps with automatic checks; 12 correct, 11 roughly correct, 7 errors; the sample over-represents rare visit types, so the shares describe these 30 visits only. It found waits outside the zones that are not counted, small harbour craft, transit counted as wait and possible split calls (section 'Reliability check of visits' in `results_Q2_Q3.md`).
- The shortest anchored wait in the data is 1.55 h: no waits between 0 and that value exist, so very short waits are presumably counted as 0 (consistent with the minimum anchor stop of 60 minutes in visits/ALGORITHM.md).
- **HOU** includes Texas City, Galveston and Freeport so it is not 'the Port of Houston' alone.
- **Cargo includes container ships and bulk carriers** (AIS codes cannot separate them); no per-ship-class conclusion is possible in Q1.
- Role B documents (visits/ALGORITHM.md, limitations) that in late 2021 Los Angeles moved its queue far offshore, outside the anchorage zones; those waits are not visible in the data, so **LA_LB waits in 2021 (and the 2021 queue) are probably underestimated**, which would make the 2021-2024 difference in LA_LB smaller than it really was. Not quantified here.
- `draft_before` is missing for 10-12% of visits in 2021 but only 1-2% in 2024 (check before using draft in Q2/Q3).
- `is_partial` visits are cut off at the data edge at **both** ends of each year (1 Jan and 31 Dec), not only in late Dec 2021 as the notes say; 529 visits are excluded.
- The notes say berth time goes up to 53 days; in the export the longest non-partial berth stay is 78 days and the longest overall 121 days (a partial visit); 11 visits exceed 53 days. The longest wait is 41 days.
- Data volume per port and year (variant a, monthly): 

| port_area   |   year |   visits |   anchored |   min_visits_month |   min_anchored_month |
|:------------|-------:|---------:|-----------:|-------------------:|---------------------:|
| HOU         |   2021 |     9033 |       6019 |                493 |                  349 |
| HOU         |   2024 |    11018 |       7028 |                823 |                  531 |
| LA_LB       |   2021 |     3724 |       1194 |                223 |                   41 |
| LA_LB       |   2024 |     3477 |        802 |                261 |                   51 |
| NYNJ        |   2021 |     3835 |        373 |                227 |                   14 |
| NYNJ        |   2024 |     3716 |        353 |                278 |                   20 |

  NYNJ has few anchored visits (about 350-370 per year, 14-45 per month) and LA_LB 2024 has 802; monthly comparisons in those ports rest on small numbers. HOU 2021 has a lower and more variable monthly volume than 2024.
- 2021 vs 2024 comparisons are for the full year here; the same-calendar-month comparison (Q3) is still to do.
- All statements are associations in observed data, not causes.
