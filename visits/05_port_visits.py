# Databricks notebook source
# MAGIC %md
# MAGIC # 05. Port visits → `gold.fct_port_visit`
# MAGIC
# MAGIC Rebuilds every port visit from `silver_ais_zoned`: arrival at anchor, waiting, berth, departure.
# MAGIC One row per visit.
# MAGIC
# MAGIC | Step | What happens |
# MAGIC |---|---|
# MAGIC | point state | at ≤ `stop_sog_kn`: `anchor` in an anchorage, `berth` in a port zone, `outside` in no zone and away from the harbour, i.e. waiting at sea (inside the harbour it is more likely an undrawn berth); otherwise `move` |
# MAGIC | runs | consecutive points with the same state and zone (`lag` + running sum); a silence > `split_gap_hours` cuts a run |
# MAGIC | stops | stationary runs of the same kind closer than `merge_gap_minutes` are merged (GPS flicker at zone borders) |
# MAGIC | filter | waiting stops < `min_anchor_minutes` and berth stops < `min_berth_minutes` are dropped; ships shorter than `min_length_m` are dropped |
# MAGIC | visits | a new visit starts after a gap > `link_gap_hours` or when a waiting stop follows a berth stop; a visit needs ≥ 1 berth stop, so ships passing by are not visits |
# MAGIC | measures | `wait_hours` = berth − arrival (0 if the ship went straight to berth; includes the trip to the berth), `wait_anchorage_hours` / `wait_outside_hours` = time actually stopped, `hours_since_prev_visit`, `berth_hours` = time at berth, drafts, `has_gaps` (silence > `max_gap_minutes`), `is_partial` (visit touches the edge of the loaded data) |
# MAGIC
# MAGIC Visits are assigned to the range by `arrival_date`; `context_days` of extra data are read on both
# MAGIC sides so visits that cross the range border are complete. Re-running rewrites the range.
# MAGIC The notebook fails if a visit has times out of order, a negative wait or a duplicate id.

# COMMAND ----------

import visit_sql as vs

dbutils.widgets.text("catalog", "ships", "Catalog")
dbutils.widgets.text("start_date", "2024-01-01", "First arrival day")
dbutils.widgets.text("end_date", "2024-12-31", "Last arrival day")
for name in ["visit_table", "stop_sog_kn", "merge_gap_minutes", "min_anchor_minutes", "min_berth_minutes",
             "min_length_m", "harbour_buffer_deg", "split_gap_hours", "link_gap_hours", "max_gap_minutes", "context_days"]:
    dbutils.widgets.text(name, str(vs.DEFAULTS[name]), name)

args = {k: dbutils.widgets.get(k) for k in
        ["catalog", "start_date", "end_date", "visit_table", "stop_sog_kn", "merge_gap_minutes", "min_anchor_minutes",
         "min_berth_minutes", "min_length_m", "harbour_buffer_deg", "split_gap_hours", "link_gap_hours", "max_gap_minutes", "context_days"]}
args

# COMMAND ----------

spark.sql(vs.render(vs.CREATE_VISITS, **args))
for start, end in vs.month_chunks(args["start_date"], args["end_date"], 3):
    res = spark.sql(vs.render(vs.INSERT_VISITS, **{**args, "start_date": start, "end_date": end})).collect()
    print(f"{start} … {end}: {res[0]['num_inserted_rows']:,} visits")

# COMMAND ----------

checks = spark.sql(vs.render(vs.VISIT_CHECKS, **args))
display(checks)
bad = checks.selectExpr("sum(duplicate_ids + bad_order + negative_wait + stops_longer_than_wait) AS bad").first()["bad"]
assert not bad, f"{bad} visits break the rules (duplicate id, times out of order, negative wait or stops longer than the wait)"
