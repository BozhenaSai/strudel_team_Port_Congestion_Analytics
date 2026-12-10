# Q1 - How long do ships wait before berthing?

Role C, Big Data project *Where Ships Wait*. All numbers below come from `analysis/*.py` (tables in `analysis/tables/`, figures in `analysis/figures/`). Ports: LA_LB, HOU (includes Texas City, Galveston, Freeport), NYNJ. Years 2021 and 2024. All timestamps are UTC (hour/weekday analyses, not used here, are converted to port-local time in `common.py`). All numbers use the **rebuilt** visit table (Role B's fixes after the reliability check); the comparison with the earlier table is in the section 'Before and after the reliability check' of `results_Q2_Q3.md`.

## Data used and definitions

- `fct_port_visit`: 33,962 visits; after excluding `is_partial` 33,411; vessel_type Cargo/Tanker keeps all of them. Berth time is winsorized at the 99th percentile = 257.6 h (10.7 days; caps 335 visits), untrimmed value kept as `berth_hours`. (Berth time is not used in Q1; `wait_hours` is NOT trimmed.)
- **All visits** = every visit, `wait_hours >= 0` (0 = went straight to berth). **Visits that waited** ("waited") = `wait_hours > 0`: the ship stopped (<= 1 kn for at least 1 h) at an anchorage, at sea outside every zone, or both, before berthing. `anchorage_zone_id` is NULL for ships that waited only at sea, so it is NOT used to mean "waited". `wait_hours` runs to the berth, so it includes the trip from the waiting place to the berth (median 1-5 h; `wait_anchorage_hours` and `wait_outside_hours` give the time actually stopped). Every table says which population it uses.
- Gap variants: **(a)** all visits, **(b)** `has_gaps = false`, **(c)** `max_gap_hours <= 6`. Visits per variant: 33,411 / 25,876 / 32,745. `has_gaps` means a silent period of more than 1 hour (max_gap_hours is <= 1 for every visit without gaps).

## Check against Role B's first numbers (LA_LB), and the rebuilt table

Role B first reported a median of 70.8 h (2021) vs 43.7 h (2024) and a share above 24 h of 24% vs 15% for LA_LB. We reproduce them exactly on the old table (`fct_port_visit_before_review`, including the `is_partial` visits). Two clarifications: (1) Role B's numbers include the `is_partial` visits; (2) the **24% / 15% is the share of ALL visits** (including the ones that never waited), not the share of the visits that waited. After the fixes the same statistics on the rebuilt table are in the lower rows (headline: excluding `is_partial`).

| dataset                                                      |   year |   n_all |   n waited |   median wait, waited (h) |   % >24 h, of ALL visits |   % >24 h, of WAITED visits |
|:-------------------------------------------------------------|-------:|--------:|-----------:|--------------------------:|-------------------------:|----------------------------:|
| OLD table, incl. is_partial = what Role B reported first     |   2021 |    3800 |       1214 |                      70.8 |                     24.2 |                        75.8 |
| OLD table, incl. is_partial = what Role B reported first     |   2024 |    3531 |        815 |                      43.7 |                     15.4 |                        66.8 |
| OLD table, excluding is_partial                              |   2021 |    3724 |       1194 |                      69.9 |                     24.2 |                        75.5 |
| OLD table, excluding is_partial                              |   2024 |    3477 |        802 |                      43.2 |                     15.3 |                        66.5 |
| NEW table, incl. is_partial                                  |   2021 |    3531 |       1889 |                      87.9 |                     43.1 |                        80.5 |
| NEW table, incl. is_partial                                  |   2024 |    3451 |        966 |                      41.5 |                     17.9 |                        64   |
| NEW table, excluding is_partial (variant a) = headline       |   2021 |    3444 |       1852 |                      88   |                     43.3 |                        80.5 |
| NEW table, excluding is_partial (variant a) = headline       |   2024 |    3395 |        949 |                      41   |                     17.8 |                        63.6 |
| NEW table, excluding is_partial + has_gaps=false (variant b) |   2021 |    2034 |        798 |                      45.9 |                     26.8 |                        68.2 |
| NEW table, excluding is_partial + has_gaps=false (variant b) |   2024 |    2727 |        699 |                      33.6 |                     15.2 |                        59.5 |

## Q1 tables

Headline = variant (a); (c) = robustness check; (b) = lower bound only. `ALL` = the three ports pooled (dominated by HOU, about 55-60% of visits). Columns `median`..`p95` refer to `wait_hours` of the population named in the heading; `% waited` and `% > 24 h` are percentages.

### Variant (a) all visits [HEADLINE] - population: WAITED visits only (wait_hours > 0)

| port   |   year |   visits |   waited |   % waited |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|---------:|-----------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     3444 |     1852 |       53.8 |       88   |    124.1 |   179   |   276.3 |   354   |       80.5 |
| LA_LB  |   2024 |     3395 |      949 |       28   |       41   |     75   |    94.2 |   167.8 |   269.9 |       63.6 |
| HOU    |   2021 |     8955 |     6319 |       70.6 |       38.9 |     61   |    77.5 |   132   |   185.1 |       66.9 |
| HOU    |   2024 |    10477 |     7349 |       70.1 |       43.1 |     63.2 |    81.1 |   137   |   180.9 |       70.5 |
| NYNJ   |   2021 |     3641 |     1057 |       29   |       24.7 |     41.5 |    53.1 |    88.9 |   118.6 |       50.6 |
| NYNJ   |   2024 |     3499 |      803 |       23   |       27.7 |     40.6 |    52.8 |    87   |   116.5 |       57.3 |
| ALL    |   2021 |    16040 |     9228 |       57.5 |       41.5 |     71.4 |    88.7 |   167.5 |   236.3 |       67.8 |
| ALL    |   2024 |    17371 |     9101 |       52.4 |       41.2 |     62.4 |    79.7 |   136.3 |   183.6 |       68.6 |

### Variant (a) all visits [HEADLINE] - population: ALL visits (wait_hours >= 0; the median is 0 where most ships go straight to berth)

| port   |   year |   visits |   waited |   % waited |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|---------:|-----------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     3444 |     1852 |       53.8 |        9.7 |     66.7 |    96.9 |   212.5 |   282.4 |       43.3 |
| LA_LB  |   2024 |     3395 |      949 |       28   |        0   |     21   |     8.2 |    65.5 |   120   |       17.8 |
| HOU    |   2021 |     8955 |     6319 |       70.6 |       21.4 |     43.1 |    57.8 |   110.6 |   157.2 |       47.2 |
| HOU    |   2024 |    10477 |     7349 |       70.1 |       23.4 |     44.3 |    61.5 |   116.4 |   156.2 |       49.5 |
| NYNJ   |   2021 |     3641 |     1057 |       29   |        0   |     12   |     8   |    39.8 |    68.1 |       14.7 |
| NYNJ   |   2024 |     3499 |      803 |       23   |        0   |      9.3 |     0   |    31.6 |    59.7 |       13.2 |
| ALL    |   2021 |    16040 |     9228 |       57.5 |       11.7 |     41.1 |    50.3 |   117.4 |   181.4 |       39   |
| ALL    |   2024 |    17371 |     9101 |       52.4 |        7.4 |     32.7 |    43.7 |    96.1 |   139.1 |       36   |

### Variant (c) max_gap_hours <= 6 [robustness check] - population: WAITED visits only (wait_hours > 0)

| port   |   year |   visits |   waited |   % waited |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|---------:|-----------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     3331 |     1753 |       52.6 |       84.7 |    121.3 |   172.5 |   271.4 |   353.2 |       79.6 |
| LA_LB  |   2024 |     3333 |      924 |       27.7 |       40.5 |     74.1 |    92   |   166.6 |   261.3 |       63.2 |
| HOU    |   2021 |     8908 |     6281 |       70.5 |       38.8 |     60.8 |    77.2 |   131.7 |   184.8 |       66.9 |
| HOU    |   2024 |    10244 |     7164 |       69.9 |       42.7 |     62.1 |    80   |   134.7 |   175.3 |       70.3 |
| NYNJ   |   2021 |     3518 |      989 |       28.1 |       24   |     40.5 |    50.8 |    86.3 |   114   |       49.6 |
| NYNJ   |   2024 |     3411 |      759 |       22.2 |       27.2 |     40.3 |    51.2 |    88.3 |   117.4 |       56.8 |
| ALL    |   2021 |    15757 |     9023 |       57.3 |       41.1 |     70.3 |    87.4 |   164.5 |   232   |       67.5 |
| ALL    |   2024 |    16988 |     8847 |       52.1 |       40.7 |     61.5 |    78.6 |   134.4 |   178.2 |       68.4 |

### Variant (c) max_gap_hours <= 6 [robustness check] - population: ALL visits (wait_hours >= 0; the median is 0 where most ships go straight to berth)

| port   |   year |   visits |   waited |   % waited |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|---------:|-----------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     3331 |     1753 |       52.6 |        7.7 |     63.8 |    89.6 |   206.5 |   276.5 |       41.9 |
| LA_LB  |   2024 |     3333 |      924 |       27.7 |        0   |     20.5 |     8   |    64.7 |   117.5 |       17.5 |
| HOU    |   2021 |     8908 |     6281 |       70.5 |       21.4 |     42.9 |    57.5 |   110.4 |   156.5 |       47.2 |
| HOU    |   2024 |    10244 |     7164 |       69.9 |       23   |     43.4 |    60.5 |   113.4 |   153.7 |       49.2 |
| NYNJ   |   2021 |     3518 |      989 |       28.1 |        0   |     11.4 |     6.9 |    37.2 |    65.4 |       14   |
| NYNJ   |   2024 |     3411 |      759 |       22.2 |        0   |      9   |     0   |    30.2 |    56.5 |       12.6 |
| ALL    |   2021 |    15757 |     9023 |       57.3 |       11.4 |     40.3 |    49.3 |   114.6 |   176.3 |       38.6 |
| ALL    |   2024 |    16988 |     8847 |       52.1 |        7.1 |     32   |    42.8 |    94.3 |   136.8 |       35.6 |

### Variant (b) has_gaps = false [LOWER BOUND: removes long visits] - population: WAITED visits only (wait_hours > 0)

| port   |   year |   visits |   waited |   % waited |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|---------:|-----------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     2034 |      798 |       39.2 |       45.9 |     75.3 |   100.4 |   186.2 |   237.1 |       68.2 |
| LA_LB  |   2024 |     2727 |      699 |       25.6 |       33.6 |     62.1 |    81.7 |   137.5 |   207.9 |       59.5 |
| HOU    |   2021 |     6698 |     4477 |       66.8 |       32.5 |     47.3 |    62   |   103.6 |   135   |       61.5 |
| HOU    |   2024 |     8542 |     5813 |       68   |       39.3 |     56.2 |    73.6 |   121.1 |   155.7 |       67.7 |
| NYNJ   |   2021 |     2853 |      678 |       23.8 |       21.6 |     34.7 |    43.9 |    77.6 |   101.5 |       44.4 |
| NYNJ   |   2024 |     3022 |      615 |       20.3 |       26.2 |     37.9 |    49.6 |    79.8 |   107.6 |       54.8 |
| ALL    |   2021 |    11585 |     5953 |       51.4 |       31.9 |     49.6 |    63.7 |   110.3 |   153.4 |       60.5 |
| ALL    |   2024 |    14291 |     7127 |       49.9 |       37.5 |     55.2 |    72.1 |   120.3 |   155.7 |       65.8 |

### Variant (b) has_gaps = false [LOWER BOUND: removes long visits] - population: ALL visits (wait_hours >= 0; the median is 0 where most ships go straight to berth)

| port   |   year |   visits |   waited |   % waited |   median h |   mean h |   p75 h |   p90 h |   p95 h |   % > 24 h |
|:-------|-------:|---------:|---------:|-----------:|-----------:|---------:|--------:|--------:|--------:|-----------:|
| LA_LB  |   2021 |     2034 |      798 |       39.2 |        0   |     29.5 |    27.5 |    99.6 |   164.7 |       26.8 |
| LA_LB  |   2024 |     2727 |      699 |       25.6 |        0   |     15.9 |     4.5 |    49   |    94.3 |       15.2 |
| HOU    |   2021 |     6698 |     4477 |       66.8 |       16.2 |     31.6 |    44.4 |    84.5 |   116.1 |       41.1 |
| HOU    |   2024 |     8542 |     5813 |       68   |       19.9 |     38.2 |    54.5 |   100.4 |   139   |       46.1 |
| NYNJ   |   2021 |     2853 |      678 |       23.8 |        0   |      8.3 |     0   |    26   |    49.2 |       10.5 |
| NYNJ   |   2024 |     3022 |      615 |       20.3 |        0   |      7.7 |     0   |    26.4 |    49.9 |       11.2 |
| ALL    |   2021 |    11585 |     5953 |       51.4 |        5.5 |     25.5 |    33.1 |    75.9 |   111.4 |       31.1 |
| ALL    |   2024 |    14291 |     7127 |       49.9 |        0   |     27.5 |    37.5 |    82.6 |   120.3 |       32.8 |

Variant (c) stays within about 2 hours of (a) for every median, so it is the robustness check. Variant (b) is shown only as a lower bound: it removes the visits with silent periods, and those are disproportionately the long ones (see next section).

## How much do the conclusions change with gap handling?

| port   | variant                                                 |   median waited 2021 |   median waited 2024 |   % of all >24 h, 2021 |   % of all >24 h, 2024 |   n waited 2021 |   n waited 2024 |
|:-------|:--------------------------------------------------------|---------------------:|---------------------:|-----------------------:|-----------------------:|----------------:|----------------:|
| LA_LB  | (a) all visits [HEADLINE]                               |                 88   |                 41   |                   43.3 |                   17.8 |            1852 |             949 |
| LA_LB  | (c) max_gap_hours <= 6 [robustness check]               |                 84.7 |                 40.5 |                   41.9 |                   17.5 |            1753 |             924 |
| LA_LB  | (b) has_gaps = false [LOWER BOUND: removes long visits] |                 45.9 |                 33.6 |                   26.8 |                   15.2 |             798 |             699 |
| HOU    | (a) all visits [HEADLINE]                               |                 38.9 |                 43.1 |                   47.2 |                   49.5 |            6319 |            7349 |
| HOU    | (c) max_gap_hours <= 6 [robustness check]               |                 38.8 |                 42.7 |                   47.2 |                   49.2 |            6281 |            7164 |
| HOU    | (b) has_gaps = false [LOWER BOUND: removes long visits] |                 32.5 |                 39.3 |                   41.1 |                   46.1 |            4477 |            5813 |
| NYNJ   | (a) all visits [HEADLINE]                               |                 24.7 |                 27.7 |                   14.7 |                   13.2 |            1057 |             803 |
| NYNJ   | (c) max_gap_hours <= 6 [robustness check]               |                 24   |                 27.2 |                   14   |                   12.6 |             989 |             759 |
| NYNJ   | (b) has_gaps = false [LOWER BOUND: removes long visits] |                 21.6 |                 26.2 |                   10.5 |                   11.2 |             678 |             615 |

The gap filter is **not neutral**: in LA_LB, 57% of waited visits in 2021 have gaps versus 26% in 2024 (and 22% / 17% of the visits that did not wait). A plausible reason (not tested) is that long waits are more likely to contain a silent period, or that ships at outer anchorages are received less well, so variant (b) cuts away mainly long waits and shrinks LA_LB 2021 the most. Decision: (a) is the headline, (c) the robustness check, and (b) only a lower bound for waiting time, because it removes long visits; the gaps themselves are mostly NOAA coverage outages (Role B's notes), not ships turning AIS off.

## Where visits waited (`waiting_area`, new column)

`waiting_area` says where the stop(s) of the wait took place: `anchorage` = only in an official anchorage, `outside` = only at sea outside every zone (and away from the harbour), `both` = in both. Population: visits that waited (`wait_hours > 0`), variant (a), `is_partial` excluded. Source: `tables/q1_waiting_area.csv`; figure `figures/q1_waiting_area.png`. `median wait` is `wait_hours` (includes the trip to the berth); `median stopped` is `wait_anchorage_hours + wait_outside_hours` (time actually stopped).

| port   |   year | waiting area   |   visits |   % of waited visits |   % of all visits |   median wait h |   p90 wait h |   median stopped h |
|:-------|-------:|:---------------|---------:|---------------------:|------------------:|----------------:|-------------:|-------------------:|
| LA_LB  |   2021 | anchorage      |      971 |                 52.4 |              28.2 |            71.7 |        233.2 |               70.3 |
| LA_LB  |   2021 | outside        |      706 |                 38.1 |              20.5 |            93.8 |        269.6 |               89.7 |
| LA_LB  |   2021 | both           |      175 |                  9.4 |               5.1 |           199.1 |        495.1 |              190.5 |
| LA_LB  |   2021 | all waited     |     1852 |                100   |              53.8 |            88   |        276.3 |               85.4 |
| LA_LB  |   2024 | anchorage      |      755 |                 79.6 |              22.2 |            41.9 |        160.6 |               40.7 |
| LA_LB  |   2024 | outside        |      151 |                 15.9 |               4.4 |            17.4 |        140.3 |               14.6 |
| LA_LB  |   2024 | both           |       43 |                  4.5 |               1.3 |            96.8 |        499.6 |               94   |
| LA_LB  |   2024 | all waited     |      949 |                100   |              28   |            41   |        167.8 |               39   |
| HOU    |   2021 | anchorage      |     5792 |                 91.7 |              64.7 |            38.6 |        128.4 |               34.1 |
| HOU    |   2021 | outside        |      283 |                  4.5 |               3.2 |            27.5 |         96.7 |               21.1 |
| HOU    |   2021 | both           |      244 |                  3.9 |               2.7 |            76.7 |        217.4 |               67.7 |
| HOU    |   2021 | all waited     |     6319 |                100   |              70.6 |            38.9 |        132   |               34.2 |
| HOU    |   2024 | anchorage      |     6610 |                 89.9 |              63.1 |            42.3 |        133.1 |               37.6 |
| HOU    |   2024 | outside        |      344 |                  4.7 |               3.3 |            20.5 |         96   |               13.7 |
| HOU    |   2024 | both           |      395 |                  5.4 |               3.8 |            81.9 |        232.7 |               73.3 |
| HOU    |   2024 | all waited     |     7349 |                100   |              70.1 |            43.1 |        137   |               38.3 |
| NYNJ   |   2021 | anchorage      |      226 |                 21.4 |               6.2 |            15.8 |         47.6 |               13   |
| NYNJ   |   2021 | outside        |      619 |                 58.6 |              17   |            22.9 |         83.9 |               18.4 |
| NYNJ   |   2021 | both           |      212 |                 20.1 |               5.8 |            56.1 |        139.2 |               47.9 |
| NYNJ   |   2021 | all waited     |     1057 |                100   |              29   |            24.7 |         88.9 |               20.9 |
| NYNJ   |   2024 | anchorage      |      216 |                 26.9 |               6.2 |            17   |         73.1 |               14.7 |
| NYNJ   |   2024 | outside        |      404 |                 50.3 |              11.6 |            25   |         74.8 |               20.3 |
| NYNJ   |   2024 | both           |      183 |                 22.8 |               5.2 |            52.9 |        120.9 |               46.9 |
| NYNJ   |   2024 | all waited     |      803 |                100   |              23   |            27.7 |         87   |               23.3 |

In NYNJ most visits that waited spent time at sea outside the official anchorages: 59% (2021) and 50% (2024) waited only outside the zones and a further 20% / 23% in both (79% / 73% in total). In LA_LB the share waiting only at sea fell from 38% of the visits that waited in 2021 to 16% in 2024, and the visits that used both places have the longest waits (median 199 h in 2021). In HOU 92% / 90% waited only at an anchorage. Waiting at sea is seen only inside the area of the data (about 30 nm around each port), so the `outside` share is a lower bound.

## Tail of the wait distribution (waited visits, variant a)

| port   |   year |   waited |   p99 h |   max h |   % > 7 d |   % > 14 d |
|:-------|-------:|---------:|--------:|--------:|----------:|-----------:|
| LA_LB  |   2021 |     1852 |     567 |    1067 |      27.5 |        5.8 |
| LA_LB  |   2024 |      949 |     519 |     740 |      10   |        3.5 |
| HOU    |   2021 |     6319 |     344 |    1464 |       6   |        1.1 |
| HOU    |   2024 |     7349 |     313 |     965 |       5.9 |        0.8 |
| NYNJ   |   2021 |     1057 |     232 |     701 |       2.5 |        0.6 |
| NYNJ   |   2024 |      803 |     187 |     422 |       1.7 |        0.2 |
| ALL    |   2021 |     9228 |     424 |    1464 |       9.9 |        2   |
| ALL    |   2024 |     9101 |     335 |     965 |       6   |        1   |

Waits of several weeks (up to 1464 h = 61 days) are probably not queueing for a berth (lay-up, waiting for orders, lightering/bunkering) - the wait is the time from the first stop (at an anchorage or at sea) to the first berth stop, nothing more. The p95 and p99 are therefore reported, and no result relies on the mean.

## Figures

- `figures/q1_hist_waited_a_all.png`, `q1_hist_waited_b_no_gaps.png`, `q1_hist_waited_c_gap_le6.png`: histogram of `wait_hours` for **waited visits**, log x-axis, one panel per port, 2021 (dashed outline) vs 2024 (filled); vertical lines = medians; y = % of that port-year's waited visits per bin.
- `figures/q1_summary_variants.png`: median wait of waited visits and share of ALL visits above 24 h, per port and year, for variants (a), (b), (c) (columns ordered as in the files; (b) is the lower bound).
- `figures/q1_waiting_area.png`: share of all visits by where they waited (anchorage / both / at sea only), per port and year.
- `figures/q1_queue_daily.png`: daily number of ships waiting per port (rows) and year (columns), variant (a) with the 7-day average of (b) overlaid.

## Queue dynamics (Task 4)

Queue = number of visits that waited (wait_hours > 0) whose interval [arrival_ts, berth_ts] contains a given hour; daily value = mean over the 24 hours of the port's local day (daily max is in `tables/q1_queue_daily.csv`). Population: visits that waited, `is_partial` excluded. Since the fix, `arrival_ts` is the start of the first stop, at an anchorage or at sea outside the zones, so the queue counts both; the last part of each interval is the trip to the berth (median 1-5 h), so the queue is slightly larger than the number of ships that are stopped.

Monthly mean number of ships waiting, variant (a):

| port   |   year |    1 |    2 |    3 |    4 |    5 |    6 |    7 |    8 |    9 |   10 |   11 |   12 |
|:-------|-------:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| HOU    |   2021 | 33.6 | 46   | 49.9 | 37.8 | 47.2 | 45.5 | 46.8 | 45.9 | 46.1 | 48.7 | 46.8 | 34   |
| HOU    |   2024 | 40.9 | 52.5 | 58.1 | 46.1 | 59.2 | 53.8 | 64.6 | 58.3 | 51.4 | 53.2 | 54.2 | 41.9 |
| LA_LB  |   2021 | 15.8 | 22.4 | 17.1 | 32   | 18.9 | 19.7 | 23.2 | 45.8 | 50.5 | 35.4 | 24.5 |  9.8 |
| LA_LB  |   2024 |  5   |  9.1 |  9.5 |  7.6 |  9.5 | 10.8 |  9.8 |  8.8 |  9.1 |  5.6 |  6.2 |  6.1 |
| NYNJ   |   2021 |  4.3 |  3.7 |  6.6 |  6.8 |  6.1 |  4.2 |  2.5 |  5.4 |  7.8 |  4   |  4   |  4.7 |
| NYNJ   |   2024 |  1.7 |  2   |  3.4 |  4.3 |  5.7 |  4.7 |  4.8 |  4.5 |  4.8 |  3.6 |  2.4 |  2.6 |

Within-year summary, variant (a):

| port   |   year |   mean queue |   Jan-Jun |   Jul-Dec |   Jan-Mar |   Oct-Dec |   max daily mean | date of max   |   OLS slope (ships / 30 d) |   Spearman rho |     p |
|:-------|-------:|-------------:|----------:|----------:|----------:|----------:|-----------------:|:--------------|---------------------------:|---------------:|------:|
| HOU    |   2021 |         44   |      43.3 |      44.7 |      43.1 |      43.1 |             78.5 | 2021-03-01    |                       0.15 |           0.09 | 0.08  |
| HOU    |   2024 |         52.9 |      51.8 |      54   |      50.4 |      49.7 |            102.9 | 2024-07-10    |                       0.1  |           0.06 | 0.289 |
| LA_LB  |   2021 |         26.2 |      20.9 |      31.5 |      18.3 |      23.2 |             62.8 | 2021-09-16    |                       0.86 |           0.16 | 0.002 |
| LA_LB  |   2024 |          8.1 |       8.6 |       7.6 |       7.8 |       6   |             16.4 | 2024-06-17    |                      -0.12 |          -0.15 | 0.004 |
| NYNJ   |   2021 |          5   |       5.3 |       4.7 |       4.9 |       4.2 |             14.8 | 2021-09-26    |                      -0.04 |          -0.04 | 0.471 |
| NYNJ   |   2024 |          3.7 |       3.6 |       3.8 |       2.4 |       2.9 |             11.2 | 2024-10-04    |                       0.04 |           0.07 | 0.193 |

**Did the LA_LB queue visibly grow over 2021?** Partly. The monthly mean rose from 18.3 ships (Jan-Mar) to a peak in Aug-Sep (daily maximum 62.8 on 2021-09-16), and Jul-Dec averaged 31.5 vs 20.9 for Jan-Jun. But it is not a steady build-up: it fell back to 23.2 in Oct-Dec (Jan-Mar was 18.3) and December is low; the linear trend is weak (Spearman rho 0.16, p = 0.002; descriptive only because days are autocorrelated). In 2024 the LA_LB queue averaged 8.1 ships vs 26.2 in 2021. Variant (b) shows the same peak but is an undercount (mean 6.9 in 2021) because it drops 57% of the LA_LB visits that waited in 2021.

Because ships waiting at sea are now counted, the queues are larger than in the earlier version of the table, whose queue figures are no longer valid (mean queue now: LA_LB 26.2 / 8.1, HOU 44.0 / 52.9, NYNJ 5.0 / 3.7 in 2021 / 2024).

**Caveats specific to the queue**

- *Year edges.* Visits cut off at 1 Jan / 31 Dec are excluded (`is_partial`), so the queue is too low in the first and last weeks of each year (e.g. LA_LB 2021, first 14 days: 18.3 with the rule vs 27.3 if partial visits are kept; HOU 2024, last 14 days: 35.4 vs 49.0). January and December values should not be over-interpreted.
- *Suspicious days.* `tables/q1_queue_anomalies.csv` lists 74 days where the queue collapses to under 25% of its surrounding median and 11 days with a burst of new arrivals that waited (more than 3x the surrounding median); 56 of the collapse days are away from the year edges. The clearest single case is HOU 2024-07-06..09: the queue falls to 4.1 ships (daily mean, lowest of 6-9 July) and then 102 arrivals that waited on 9 July vs a median of 20 per day around it. LA_LB 2021 has several isolated days with a queue near 0 amid queues of 15-35 (2021-01-23, 2021-02-07, 2021-03-24, 2021-05-15, 2021-06-26, 2021-06-27, 2021-07-31, 2021-08-01, 2021-11-28), and many of them are followed within 1-3 days by a burst of arrivals. The visits that waited and arrived on burst days (LA_LB 292, HOU 102) have a median wait of 89 h (LA_LB) and 65 h (HOU), against 65 h and 41 h for the other visits that waited, so there is no evidence that visits were split and their wait restarted. But the gold tables cannot tell whether these are real events (weather or port closures) or data outages; this needs a check of daily point counts in Silver by Role A/B. The 7-day averages in the figure smooth these days but do not remove them.
- *Consistency with the visit table.* The mean queue equals the total wait of the visits that waited divided by the hours in the year (sum of `wait_hours` / hours; this is the check that the queue code and the visit table agree), rounded to 0.1 ships: LA_LB 2021: 26.2 vs 26.2; LA_LB 2024: 8.1 vs 8.1; HOU 2021: 44.0 vs 44.0; HOU 2024: 52.9 vs 52.9; NYNJ 2021: 5.0 vs 5.0; NYNJ 2024: 3.7 vs 3.7 (sum of waits / hours vs mean queue).
- *Houston includes ships that wait for reasons other than a berth* (orders, bunkering, weather), so a mean of about 44-53 ships waiting at the same time is an upper bound for 'queue'.

## Answer to Q1 (plain language)

1. The share of visits that waited differs by port: LA_LB 54% (2021) and 28% (2024), HOU 71% and 70%, NYNJ 29% and 23%. In NYNJ most of the visits that waited spent time at sea outside the anchorages (79% in 2021, 73% in 2024), which the earlier table version did not count.
2. Among visits that waited, waiting is long and very skewed: the median is about 25-28 h in NYNJ, 39-43 h in HOU and 41-88 h in LA_LB, while the 95th percentile reaches 354 h (LA_LB 2021) and the mean is well above the median.
3. In LA_LB, shorter waiting in 2024 than in 2021 is observed (headline, variant a): median wait of the visits that waited 88 h -> 41 h and the share of all visits above 24 h 43% -> 18%. The robustness check (c) gives 85 h -> 40 h. The lower bound (b, which removes long visits) shows a smaller drop (46 h -> 34 h, 27% -> 15%), so the direction is robust and the size of the drop is uncertain.
4. HOU and NYNJ changed less between the years (HOU median 38.9 -> 43.1 h in (a), 38.8 -> 42.7 h in (c); NYNJ 24.7 -> 27.7 h in (a), with the share that waited 29% -> 23%); these differences are tested in the Q3 section of results_Q2_Q3.md.
5. The number of ships waiting at the same time in LA_LB averaged 26.2 in 2021 and 8.1 in 2024, with a peak in Aug-Sep 2021 rather than a steady rise through the year; HOU averaged 44.0 and 52.9, NYNJ 5.0 and 3.7.

## Limits and honest caveats

- Waiting time is **estimated from GPS** (first stop of the visit, at an anchorage or at sea outside the zones, to the first stop at the berth, at <= 1 kn for at least 1 h). There are no official timestamps (pilot, berth, port-authority records) to validate against. Reliability check: 30 visits sampled from the earlier version of the visit table were reviewed on maps with automatic checks: 12 correct, 11 roughly correct and 7 errors in that version (the sample over-represents rare visit types, so the shares describe these 30 visits only); the check led Role B to count waiting at sea and to remove vessels under 50 m, so all numbers here come from the rebuilt table, in which split calls (flagged, not merged) and the comparability of draft between the years remain open.
- The shortest wait in the data is 1.55 h: no waits between 0 and that value exist, so very short waits are counted as 0 (consistent with the minimum waiting stop of 60 minutes in visits/ALGORITHM.md).
- **HOU** includes Texas City, Galveston and Freeport so it is not 'the Port of Houston' alone.
- **Cargo includes container ships and bulk carriers** (AIS codes cannot separate them); no per-ship-class conclusion is possible in Q1.
- Waiting at sea is counted only inside the area of the data (about 30 nm around each port). From mid-November 2021 Los Angeles held ships much further offshore (Role B, `visits/ALGORITHM.md`); those waits are not visible, so **late-2021 waits and the 2021 queue in LA_LB are still under-estimated**, which would make the 2021-2024 difference in LA_LB larger than measured. Waiting inside the harbour but outside an official anchorage is not counted either. Not quantified here.
- **Split calls are not merged.** A ship that leaves a berth and waits again a few hours later (e.g. a berth shift via an anchorage) is two visits; `hours_since_prev_visit` flags such pairs. Their effect on the medians was not quantified.
- **Draft is not comparable between 2021 and 2024.** In the raw NOAA data a ship reports one draft per month in 75% of cases in 2021 but only 24% in 2024 (Role B, `visits/ALGORITHM.md`), so draft and draft change are not used for any comparison between the years.
- `draft_before` is missing for 8.0% of the visits in 2021 and 0.3% in 2024.
- `is_partial` visits are cut off at the data edge at **both** ends of each year (1 Jan and 31 Dec), not only in late Dec 2021 as the notes say; 551 visits are excluded.
- The notes say berth time goes up to 53 days; in the export the longest non-partial berth stay is 78 days and the longest overall 121 days (a partial visit); 8 visits exceed 53 days. The longest wait is 61 days.
- Data volume per port and year (variant a, monthly): 

| port_area   |   year |   visits |   waited |   min_visits_month |   min_waited_month |
|:------------|-------:|---------:|---------:|-------------------:|-------------------:|
| HOU         |   2021 |     8955 |     6319 |                487 |                369 |
| HOU         |   2024 |    10477 |     7349 |                789 |                553 |
| LA_LB       |   2021 |     3444 |     1852 |                199 |                 57 |
| LA_LB       |   2024 |     3395 |      949 |                252 |                 60 |
| NYNJ        |   2021 |     3641 |     1057 |                225 |                 61 |
| NYNJ        |   2024 |     3499 |      803 |                258 |                 45 |

  NYNJ has the fewest visits that waited (803-1057 per year, 45-117 per month) and LA_LB 2024 has 949; monthly comparisons in those ports rest on small numbers. HOU 2021 has a lower and more variable monthly volume than 2024.
- 2021 vs 2024 comparisons for the same calendar months (Jan, Oct-Dec) are in `results_Q2_Q3.md`, section Q3.
- All statements are associations in observed data, not causes.
