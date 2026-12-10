# Databricks notebook source
# MAGIC %md
# MAGIC # 01. Features → `gold.features_visit`
# MAGIC
# MAGIC One row per visit where the ship waited before berthing (at an anchorage or stopped at sea) with features known
# MAGIC **at the moment of arrival** and the labels `wait_hours`, `wait_gt_24h`.
# MAGIC
# MAGIC | Feature | How it is computed (no data after arrival) |
# MAGIC |---|---|
# MAGIC | `port_area`, `waiting_place` (anchorage, or `outside` at sea), `vessel_type`, `length`, `width`, `draft_before` | from the visit; `draft_before` is reported on arrival |
# MAGIC | `arrival_hour_local`, `arrival_dow_local`, `arrival_month`, `is_weekend` | arrival time in the port's local time zone |
# MAGIC | `ships_waiting_port` / `_same_type` / `_same_anchorage` | other waiting visits that arrived earlier and had **not berthed yet** at this arrival |
# MAGIC | `arrivals_7d` | arrivals of waiting ships in the port in the 7 days before |
# MAGIC | `berthed_7d`, `avg_wait_7d`, `median_wait_7d`, `avg_wait_7d_same_type` | visits that **berthed** in the 7 days before: only finished waits are used |
# MAGIC
# MAGIC `split`: `train` = January–September, `test` = October–December (both years), `warmup` = the first
# MAGIC 14 days of each year, where the "ships waiting" history is incomplete (not used).
# MAGIC Visits cut by the edge of the data (`is_partial`) are left out.

# COMMAND ----------

import ml_sql

dbutils.widgets.text("catalog", "ships", "Catalog")
dbutils.widgets.text("test_from_month", str(ml_sql.DEFAULTS["test_from_month"]), "First test month")
args = {k: dbutils.widgets.get(k) for k in ["catalog", "test_from_month"]}

spark.sql(ml_sql.render(ml_sql.CREATE_FEATURES, **args))
spark.sql(ml_sql.render(ml_sql.INSERT_FEATURES, **args))

# COMMAND ----------

display(spark.sql(f"""
  SELECT year, split, count(*) AS visits, round(100 * avg(wait_gt_24h), 1) AS pct_wait_gt_24h,
         round(percentile_approx(wait_hours, 0.5), 1) AS median_wait_h
  FROM {args['catalog']}.gold.features_visit GROUP BY ALL ORDER BY 1, 2
"""))

# COMMAND ----------

# MAGIC %md
# MAGIC **Leakage check.** The "ships waiting" counts must only use visits that arrived *before* this one.
# MAGIC The check recomputes the count for a sample with an explicit time condition and compares.

# COMMAND ----------

check = spark.sql(f"""
  WITH s AS (SELECT * FROM {args['catalog']}.gold.features_visit WHERE split <> 'warmup' ORDER BY rand(7) LIMIT 200)
  SELECT count_if(s.ships_waiting_port <> x.n) AS mismatches
  FROM s
  JOIN (SELECT s.visit_id, count(o.visit_id) AS n
        FROM s LEFT JOIN {args['catalog']}.gold.fct_port_visit o
          ON o.port_area = s.port_area AND o.wait_hours > 0
         AND o.arrival_ts < s.arrival_ts AND o.berth_ts > s.arrival_ts
         AND o.arrival_ts >= s.arrival_ts - INTERVAL 60 DAYS
        GROUP BY s.visit_id) x ON x.visit_id = s.visit_id
""").first()["mismatches"]
assert check == 0, f"{check} sampled visits have a queue count that does not match the arrival-time definition"
print("leakage check passed on 200 sampled visits")
