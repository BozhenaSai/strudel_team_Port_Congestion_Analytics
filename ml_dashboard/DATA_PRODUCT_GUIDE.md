# Where Ships Wait: data product guide

## Who it is for

* **Port and terminal planners** who want to see where and when the anchorage queue grows.
* **Shipping and chartering desks** who need an early estimate of how long a ship that has just
  stopped at anchor will wait, and whether the wait is likely to pass 24 hours (demurrage risk).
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
| Counters | How many visits, what share waited at anchor, median wait, share waiting > 24 h |
| Maps, one per port | Where ships wait; point size = number of anchored visits, colour = median wait |
| 2021 vs 2024 bars | How much shorter the waits are now, per port |
| Ships at anchor per day, one chart per port | When the queue built up and cleared, 2021 against 2024 (weekly average) |
| Seasonality | Which months are worst |
| Wait by vessel type and size | Whether big ships or tankers wait longer |

**Page "Prediction"**: model vs baseline metrics, error by port, what the model predicts for short
and long waits, predicted vs actual wait for every test visit, and the features the models rely on.

How to read a wait: it is the time from the ship stopping at an anchorage to the ship stopping at a
berth, estimated from AIS GPS positions and speed (see `visits/ALGORITHM.md`). Ships that go
straight to a berth wait 0 hours and are not part of the anchor figures.

## Using the model

For every visit where the ship anchored, `gold.pred_visit` holds:

| Column | Meaning |
|---|---|
| `pred_wait_hours` | predicted wait, hours |
| `pred_gt24h_prob` | probability that the wait is longer than 24 hours |
| `baseline_wait_hours`, `baseline_gt24h_prob` | the simple rule the model has to beat |
| `model_version` | e.g. `2026-12-09_reg-gbt_clf-gbt`: training date and chosen model per task |
| `split` | `train` (Jan–Sep), `test` (Oct–Dec), `warmup` (first 14 days of a year) |

Only the `test` rows show honest quality: the model never saw those months. Join on `visit_id` with
`gold.fct_port_visit` for the actual times.

**What the model knows at arrival:** the port and anchorage, vessel type, length, width and
reported draft, the local hour, weekday and month, how many ships are waiting in the port right now
(all, same type, same anchorage), how many arrived and berthed in the last 7 days, and the waits of
ships that berthed in the last 7 days. Nothing that happens after the arrival is used; the feature
notebook checks this on a sample.

## How good it is

Trained on January–September, tested on October–December of 2021 and 2024 (3 849 visits). A
random split would mix visits of the same week, which share the same queue, and overstate the
quality.

| Model | MAE, h | RMSE, h | AUC (> 24 h) | Precision | Recall |
|---|---|---|---|---|---|
| **Gradient-boosted trees (used)** | **37.1** | **67.3** | **0.647** | 0.682 | 0.943 |
| Linear / logistic regression | 37.2 | 67.4 | 0.619 | 0.670 | 0.977 |
| Baseline: median of port + vessel type | 38.5 | 67.4 | 0.545 | 0.663 | 0.985 |

Mean error by port on the test months: LA_LB 66.7 h (baseline 74.0), HOU 34.7 h (35.5),
NYNJ 13.5 h (14.0).

**What it can do.** It ranks visits by risk of a long wait clearly better than the baseline
(AUC 0.65 vs 0.55), and it helps most in LA_LB, where the queue length matters most.

**What it cannot do.**

* The error is still large (about 37 hours on average). The wait depends on berth schedules,
  cargo readiness and pilot and tug availability, none of which AIS shows. Treat a prediction as an
  early estimate, not as a schedule.
* Waits longer than 24 hours are the majority (65 % of anchored visits), so at the 0.5 threshold
  the classifier flags almost every ship (90 %). Use `pred_gt24h_prob` to **rank** ships or pick a
  higher threshold; precision rises above the 65 % base rate only slowly.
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
