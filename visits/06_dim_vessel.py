# Databricks notebook source
# MAGIC %md
# MAGIC # 06. Vessel history → `gold.dim_vessel` (SCD Type 2)
# MAGIC
# MAGIC Every change of a ship's name, type, length, width or **draft** opens a new row with
# MAGIC `valid_from`, `valid_to` and `is_current`. A change of draft means the ship was loaded or unloaded.
# MAGIC
# MAGIC **How:** one Delta `MERGE` per month, in time order. The MERGE closes the current row of a ship
# MAGIC (`valid_to`, `is_current = false`) and inserts its new versions.
# MAGIC
# MAGIC **AIS noise:** missing values are filled with the last known value, and some ships flip between
# MAGIC two drafts every few minutes (two transponders). The attributes are reduced to the most common
# MAGIC value per `version_bucket_hours` bucket; a new value becomes a version only if it holds for
# MAGIC `min_version_buckets` buckets in a row.
# MAGIC
# MAGIC Months must be loaded in time order. `full_refresh = yes` empties the table first, so load 2021
# MAGIC with `full_refresh = yes` and then 2024 with `no`, or run the whole range at once.
# MAGIC Re-running a month that is already loaded changes nothing.

# COMMAND ----------

import visit_sql as vs

dbutils.widgets.text("catalog", "ships", "Catalog")
dbutils.widgets.text("start_date", "2021-01-01", "First day")
dbutils.widgets.text("end_date", "2024-12-31", "Last day")
dbutils.widgets.dropdown("full_refresh", "no", ["yes", "no"], "Empty the table first")
dbutils.widgets.text("version_bucket_hours", str(vs.DEFAULTS["version_bucket_hours"]), "version_bucket_hours")
dbutils.widgets.text("min_version_buckets", str(vs.DEFAULTS["min_version_buckets"]), "min_version_buckets")

args = {k: dbutils.widgets.get(k) for k in
        ["catalog", "start_date", "end_date", "version_bucket_hours", "min_version_buckets"]}
full_refresh = dbutils.widgets.get("full_refresh") == "yes"
args, full_refresh

# COMMAND ----------

spark.sql(vs.render(vs.CREATE_DIM_VESSEL, **args))
if full_refresh:
    # DELETE needs only MODIFY (TRUNCATE needs ownership); the Job runs as its owner, not the table owner
    spark.sql(f"DELETE FROM {args['catalog']}.gold.dim_vessel")

# Months without data (for example 2022-2023) are skipped by the MERGE itself: no rows, no change.
for start, end in vs.month_chunks(args["start_date"], args["end_date"], 1):
    if spark.sql(f"SELECT 1 FROM {args['catalog']}.silver.silver_ais_zoned "
                 f"WHERE event_date BETWEEN DATE'{start}' AND DATE'{end}' LIMIT 1").isEmpty():
        continue
    res = spark.sql(vs.render(vs.MERGE_DIM_VESSEL, **{**args, "start_date": start, "end_date": end})).first()
    print(f"{start[:7]}: {res['num_inserted_rows']:,} new versions, {res['num_updated_rows']:,} closed")

# COMMAND ----------

checks = spark.sql(vs.render(vs.DIM_VESSEL_CHECKS, **args))
display(checks)
c = checks.first()
assert c["vessels_with_two_current"] == 0, "a vessel has two rows with is_current = true"
assert c["bad_intervals"] == 0, "a version ends before it starts"
