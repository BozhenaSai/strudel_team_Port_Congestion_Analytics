# Databricks notebook source
# MAGIC %md
# MAGIC # 04. Points to zones → `silver_ais_zoned`
# MAGIC
# MAGIC For each `silver_ais` point of a cargo or tanker ship, finds the zone of `gold.dim_zone`
# MAGIC it is in (`zone_id`, `zone_type`; NULL outside all zones).
# MAGIC
# MAGIC **How:** zone polygons are covered with H3 cells (`h3_coverash3`), every point gets its
# MAGIC H3 cell (`h3_longlatash3`), points and zones are joined on the cell, and the exact
# MAGIC `st_contains` test runs only on those candidates. No cross join, no Python UDF.
# MAGIC A quarter of data takes about half a minute on the serverless warehouse.
# MAGIC
# MAGIC Re-running is safe: the date range is rewritten (`REPLACE WHERE`).
# MAGIC SQL and thresholds: `visit_sql.py`.

# COMMAND ----------

dbutils.widgets.text("catalog", "ships", "Catalog")
dbutils.widgets.text("start_date", "2024-01-01", "First day")
dbutils.widgets.text("end_date", "2024-12-31", "Last day")
dbutils.widgets.text("h3_res", "9", "H3 resolution")
dbutils.widgets.text("min_type_code", "70", "Lowest AIS type code")
dbutils.widgets.text("max_type_code", "89", "Highest AIS type code")

args = {k: dbutils.widgets.get(k) for k in
        ["catalog", "start_date", "end_date", "h3_res", "min_type_code", "max_type_code"]}
args

# COMMAND ----------

import visit_sql as vs

spark.sql(vs.render(vs.CREATE_ZONED, **args))
for start, end in vs.month_chunks(args["start_date"], args["end_date"], 3):
    res = spark.sql(vs.render(vs.INSERT_ZONED, **{**args, "start_date": start, "end_date": end})).collect()
    print(f"{start} … {end}: {res[0]['num_inserted_rows']:,} points")

# COMMAND ----------

display(spark.sql(f"""
  SELECT port_area, coalesce(zone_type, '(outside)') AS zone_type, count(*) AS points
  FROM {args['catalog']}.silver.silver_ais_zoned
  WHERE event_date BETWEEN DATE'{args['start_date']}' AND DATE'{args['end_date']}'
  GROUP BY ALL ORDER BY 1, 2
"""))
