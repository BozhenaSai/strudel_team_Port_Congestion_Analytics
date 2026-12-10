# Where Ships Wait: data product guide

## Who it is for

* **Port and terminal planners** who want to see where and when the queue of waiting ships grows.
* **Shipping and chartering desks** who need an early estimate of how long a ship that has just
  stopped to wait will wait, and whether the wait is likely to pass 24 hours (demurrage risk).
* **Analysts** comparing the 2021 congestion crisis with a normal year (2024).

The product has two parts: an **AI/BI dashboard** (`ml_dashboard/Where Ships Wait`) and a **model**
whose predictions are stored in `gold.pred_visit`. Both read the gold tables directly; nothing is
copied by hand.

## Using the dashboard

**Global filters** (top left: **Port**, **Vessel type**, **Year**) apply to both pages. The per-port maps and
per-port daily charts already show one port each, so only the vessel type and year filters change them.

**Page "Where ships wait"**

| Chart | Question it answers |
|---|---|
| Counters | How many visits, what share waited, median wait, share waiting > 24 h, share that waited at sea |
| Maps, one per port | Which official anchorages are used; point size = visits, colour = median wait (waiting at sea is not on the maps) |
| 2021 vs 2024 bars | How much shorter the waits are now, per port |
| Ships waiting per day, one chart per port | When the queue built up and cleared, 2021 against 2024 (weekly average) |
| Seasonality | Which months are worst |
| Wait by vessel type and size | Whether big ships or tankers wait longer |

**Page "Prediction"**: model vs baseline metrics, error by port, what the model predicts for short
and long waits, predicted vs actual wait for every test visit, and the features the models rely on.

How to read a wait: it is the time from the ship stopping to wait (at an official anchorage, or at
sea outside every zone and away from the harbour) to the ship stopping at a
berth, estimated from AIS GPS positions and speed (see `visits/ALGORITHM.md`). Ships that go
straight to a berth wait 0 hours and are not part of the wait figures.

## Using the model

For every visit where the ship waited, `gold.pred_visit` holds:

| Column | Meaning |
|---|---|
| `pred_wait_hours` | predicted wait, hours |
| `pred_gt24h_prob` | probability that the wait is longer than 24 hours |
| `baseline_wait_hours`, `baseline_gt24h_prob` | the simple rule the model has to beat |
| `model_version` | e.g. `2026-12-09_reg-gbt_clf-gbt`: training date and chosen model per task |
| `split` | `train` (Jan–Sep), `test` (Oct–Dec), `warmup` (first 14 days of a year) |

Only the `test` rows show honest quality: the model never saw those months. Join on `visit_id` with
`gold.fct_port_visit` for the actual times.

**What the model knows at arrival:** the port and where it waits (anchorage, or at sea), vessel type, length, width and
reported draft, the local hour, weekday and month, how many ships are waiting in the port right now
(all, same type, same place), how many arrived and berthed in the last 7 days, and the waits of
ships that berthed in the last 7 days. Nothing that happens after the arrival is used; the feature
notebook checks this on a sample.

## How good it is

Trained on January–September, tested on October–December of 2021 and 2024 (4 454 visits). A
random split would mix visits of the same week, which share the same queue, and overstate the
quality.

| Model | MAE, h | RMSE, h | AUC (> 24 h) | Precision | Recall |
|---|---|---|---|---|---|
| Gradient-boosted trees | 41.4 | **77.9** | **0.635** (used) | 0.690 | 0.916 |
| Linear / logistic regression | **41.4** (used) | 78.9 | 0.619 | 0.677 | 0.964 |
| Baseline: median of port + vessel type | 43.0 | 78.4 | 0.537 | 0.667 | 0.967 |

For the wait in hours the two models are tied (MAE 41.440 vs 41.445 h); the notebook picks the lower
MAE, here the linear one. For "more than 24 h" the trees are clearly better.

Mean error by port on the test months: LA_LB 83.3 h (baseline 90.3), HOU 36.5 h (37.2),
NYNJ 24.7 h (25.3).

**What it can do.** It ranks visits by risk of a long wait clearly better than the baseline
(AUC 0.64 vs 0.54), and it helps most in LA_LB, where the queue length matters most.

**What it cannot do.**

* The error is still large (about 41 hours on average). The wait depends on berth schedules,
  cargo readiness and pilot and tug availability, none of which AIS shows. Treat a prediction as an
  early estimate, not as a schedule.
* Waits longer than 24 hours are the majority (66 % of visits that waited), so at the 0.5 threshold
  the classifier flags almost every ship (88 %). Use `pred_gt24h_prob` to **rank** ships or pick a
  higher threshold; precision rises above the 66 % base rate only slowly.
* It keeps predicting one to two days: for test visits that really waited under 12 h it predicts
  35 h (median), for those that waited more than 4 days 43 h.
* Draft on arrival is one of its main inputs, but the raw NOAA data reports draft much less often in
  2021 than in 2024, so the feature means slightly different things in the two years.
* Times come from GPS and speed, not from official port records, so the labels themselves are
  estimates.
* 2021 was a crisis year and 2024 a normal one; both are in training and in test, but a new kind of
  disruption would not be predicted.
* Container ships cannot be told apart from bulk carriers in AIS (both are Cargo).

## Refreshing

The Job `where-ships-wait-ingestion` ends with `features` → `train_predict` (serverless
environment version 4, needed for Spark ML on Free Edition). A run rebuilds the features,
retrains, writes new metrics under a new `model_version` and rewrites `pred_visit`; the
dashboard picks up the latest version on the next refresh. To edit the dashboard layout in code:
change `ml_dashboard/build_dashboard.py`, run it, and update the dashboard with
`databricks lakeview update`.
