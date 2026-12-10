# Where Ships Wait: executive summary

**The problem.** A cargo ship or tanker may have to wait, at an anchorage or at sea, before it can berth. Waiting costs time and money. We study Los Angeles / Long Beach (LA_LB), Houston (HOU) and New York / New Jersey (NYNJ) in 2021 (the congestion crisis) and 2024. We measure `wait_hours`: the time from the first waiting stop to the first stop at a berth.

**Data and approach.** Public NOAA AIS ship positions for 2021 and 2024 are cleaned in a bronze/silver/gold lakehouse on Databricks. Anchorages and port polygons (62 + 29 zones) are matched to the points, and 33,962 port visits are reconstructed from slow points; vessels under 50 m are excluded. On this table we built the analysis, a prediction model of the wait and a dashboard.

**Key results** (share of visits that waited, then median wait of those, 2021 → 2024):

- **LA_LB:** 54% → 28%; 88 h → 41 h. In the same months (October–December) the median fell from 66 h to 25 h. Ships waiting at once averaged 26.2, then 8.1.
- **HOU:** 71% → 70%; 39 h → 43 h, a small change (+4.1 h).
- **NYNJ:** 29% → 23%; 25 h → 28 h (+3.0 h, not significant after correction). Most waiting is at sea outside the anchorages (79% of waiting visits in 2021, 73% in 2024).
- Waiting is associated with port (median 68 h LA_LB, 41 h HOU, 26 h NYNJ) and, in LA_LB, with ship length (32 h under 150 m, 103 h from 300 m). These are associations, not causes.
- Role D's model predicts the wait on arrival and beats a simple baseline on held-out months (mean error 41.4 h vs 43.0 h), but the error stays large.

**How reliable it is.** Waits are estimated from GPS; there are no official timestamps. A review of 30 visits on maps with automatic checks found 12 correct, 11 roughly correct and 7 errors. It led Role B to count waiting at sea and remove small vessels, which raised the share that waited in LA_LB 2021 from 32% to 54% and in NYNJ 2021 from 10% to 29%. Open points: draft is not comparable between 2021 and 2024 (the raw data reports it less often in 2021); a ship that shifts berth and waits again may count as two visits; late-2021 LA_LB waits are probably still under-estimated; NYNJ has only 803–1,057 waiting visits per year.

**Next steps.**

1. Decide whether possible split visits should be merged and measure the effect on the medians.
2. Validate the GPS estimates against official arrival and berth times for a sample.
3. Add berth or terminal information to the model.
