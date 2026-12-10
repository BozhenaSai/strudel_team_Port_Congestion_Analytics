# Databricks notebook source
# MAGIC %md
# MAGIC # 02. Baseline, Spark ML models, predictions → `gold.pred_visit`, `gold.model_metrics`
# MAGIC
# MAGIC Two tasks, both predicted at arrival at anchor:
# MAGIC * **regression** of `wait_hours` (trained on `log1p(wait_hours)` because the wait is very skewed; MAE and RMSE in hours);
# MAGIC * **classification** of `wait_gt_24h` (AUC, precision, recall of the class "> 24 h" at threshold 0.5).
# MAGIC
# MAGIC Split by time: train = January–September, test = October–December of 2021 and 2024. A random split
# MAGIC would mix visits of the same week, which share the same queue, and make the model look better than it is.
# MAGIC
# MAGIC Compared on the test months:
# MAGIC | Model | Regression | Classification |
# MAGIC |---|---|---|
# MAGIC | baseline | median wait of the same port + vessel type in train | share of > 24 h waits of the same port + vessel type in train |
# MAGIC | linear | `LinearRegression` (one-hot categories) | `LogisticRegression` |
# MAGIC | gbt | `GBTRegressor` (gradient-boosted trees) | `GBTClassifier` |
# MAGIC
# MAGIC The better model of each task (lower MAE, higher AUC) writes `pred_visit` for every visit that waited,
# MAGIC with the baseline next to it. Metrics are kept in `model_metrics`, feature importances in
# MAGIC `model_feature_importance`.

# COMMAND ----------

import datetime as dt

dbutils.widgets.text("catalog", "ships", "Catalog")
dbutils.widgets.text("model_version", "", "Model version (empty = date)")
dbutils.widgets.text("seed", "42", "Seed")

catalog = dbutils.widgets.get("catalog")
seed = int(dbutils.widgets.get("seed"))
run_date = dt.datetime.utcnow().strftime("%Y-%m-%d")
version_base = dbutils.widgets.get("model_version").strip() or run_date

CATEGORICAL = ["port_area", "waiting_place", "vessel_type"]
NUMERIC = ["length", "width", "draft_before", "draft_missing", "arrival_hour_local", "arrival_dow_local",
           "arrival_month", "is_weekend_num", "ships_waiting_port", "ships_waiting_same_type",
           "ships_waiting_same_anchorage", "arrivals_7d", "berthed_7d", "avg_wait_7d", "median_wait_7d",
           "avg_wait_7d_same_type",
           # the ship's history at this port and at its usual berth
           "prev_wait", "days_since_prev", "n_prev_visits", "berth_calls_14d", "berth_median_wait_14d",
           "berth_share_waited_14d", "berth_median_wait_90d", "queue_same_berth",
           # how the ship behaved on arrival (24 h before the stop to 1 h after)
           "approach_sog_24h", "approach_sog_3h", "approach_max_sog", "stop_lat", "stop_lon", "stop_dist_km",
           "stop_status", "first_hour_sog", "first_hour_drift_deg"]

feats = spark.sql(f"""
  SELECT *, CAST(draft_before IS NULL AS DOUBLE) AS draft_missing,
         CAST(is_weekend AS DOUBLE) AS is_weekend_num,
         log1p(wait_hours) AS label_log, CAST(wait_gt_24h AS DOUBLE) AS label_gt24
  FROM {catalog}.gold.features_visit
""")
for c in NUMERIC:
    feats = feats.withColumn(c, feats[c].cast("double"))

train = feats.filter("split = 'train'")
test = feats.filter("split = 'test'")
print("train", train.count(), "test", test.count())

# COMMAND ----------

from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer, OneHotEncoder, VectorAssembler, Imputer
from pyspark.ml.regression import GBTRegressor, LinearRegression
from pyspark.ml.classification import GBTClassifier, LogisticRegression

imputed = [f"{c}_imp" for c in NUMERIC]
indexers = [StringIndexer(inputCol=c, outputCol=f"{c}_idx", handleInvalid="keep") for c in CATEGORICAL]
imputer = Imputer(inputCols=NUMERIC, outputCols=imputed, strategy="median")
onehot = OneHotEncoder(inputCols=[f"{c}_idx" for c in CATEGORICAL], outputCols=[f"{c}_ohe" for c in CATEGORICAL],
                       handleInvalid="keep")
# trees can use the category index as is (and the importances stay readable), linear models need one-hot
tree_inputs = [f"{c}_idx" for c in CATEGORICAL] + imputed
vec_tree = VectorAssembler(inputCols=tree_inputs, outputCol="features_tree")
vec_lin = VectorAssembler(inputCols=[f"{c}_ohe" for c in CATEGORICAL] + imputed, outputCol="features_lin")
prep = [*indexers, imputer, onehot, vec_tree, vec_lin]

models = {
    ("regression", "gbt"): GBTRegressor(featuresCol="features_tree", labelCol="label_log", maxIter=150,
                                        maxDepth=5, stepSize=0.05, maxBins=96, seed=seed),
    ("regression", "linear"): LinearRegression(featuresCol="features_lin", labelCol="label_log",
                                               regParam=0.05, elasticNetParam=0.0),
    ("classification", "gbt"): GBTClassifier(featuresCol="features_tree", labelCol="label_gt24", maxIter=150,
                                             maxDepth=5, stepSize=0.05, maxBins=96, seed=seed),
    ("classification", "linear"): LogisticRegression(featuresCol="features_lin", labelCol="label_gt24",
                                                     regParam=0.05, elasticNetParam=0.0),
}

fitted = {}
for key, est in models.items():
    fitted[key] = Pipeline(stages=prep + [est]).fit(train)
    print("trained", key)

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.ml.functions import vector_to_array


def predict(key, df):
    out = fitted[key].transform(df)
    if key[0] == "regression":
        return out.select("visit_id", F.greatest(F.expm1("prediction"), F.lit(0.0)).alias("pred"))
    return out.select("visit_id", vector_to_array("probability")[1].alias("pred"))


# baseline from the training months only
base = train.groupBy("port_area", "vessel_type").agg(
    F.percentile_approx("wait_hours", 0.5).alias("base_wait"), F.avg("label_gt24").alias("base_prob"))

preds = feats.select("visit_id", "split", "year", "port_area", "vessel_type", "wait_hours", "label_gt24") \
    .join(base, ["port_area", "vessel_type"], "left")
for key in models:
    preds = preds.join(predict(key, feats).withColumnRenamed("pred", f"{key[0][:3]}_{key[1]}"), "visit_id")
preds = preds.withColumnRenamed("base_wait", "reg_baseline").withColumnRenamed("base_prob", "cla_baseline")
preds.createOrReplaceTempView("all_preds")

# COMMAND ----------

# Test-month metrics, overall and per year. AUC is done by hand in SQL (Mann-Whitney, rank based),
# so we don't depend on which evaluators serverless Spark Connect happens to support.
metric_rows = []
for model in ["baseline", "linear", "gbt"]:
    for scope, cond in [("test_all", "split = 'test'"), ("test_2021", "split = 'test' AND year = 2021"),
                        ("test_2024", "split = 'test' AND year = 2024")]:
        r = spark.sql(f"""
          WITH t AS (SELECT * FROM all_preds WHERE {cond}),
          -- ties get the average rank: the baseline gives whole groups the same probability
          ranked AS (SELECT label_gt24,
                            rank() OVER (ORDER BY cla_{model}) + (count(*) OVER (PARTITION BY cla_{model}) - 1) / 2.0 AS rk
                     FROM t),
          auc AS (SELECT (sum(CASE WHEN label_gt24 = 1 THEN rk END) - count_if(label_gt24 = 1) * (count_if(label_gt24 = 1) + 1) / 2)
                         / (count_if(label_gt24 = 1) * count_if(label_gt24 = 0)) AS auc FROM ranked)
          SELECT count(*) AS n,
                 avg(abs(reg_{model} - wait_hours)) AS mae,
                 sqrt(avg(pow(reg_{model} - wait_hours, 2))) AS rmse,
                 (SELECT auc FROM auc) AS auc,
                 count_if(cla_{model} >= 0.5 AND label_gt24 = 1) / nullif(count_if(cla_{model} >= 0.5), 0) AS precision_gt24,
                 count_if(cla_{model} >= 0.5 AND label_gt24 = 1) / nullif(count_if(label_gt24 = 1), 0) AS recall_gt24
          FROM t
        """).first()
        for metric in ["mae", "rmse", "auc", "precision_gt24", "recall_gt24"]:
            metric_rows.append((model, scope, metric, float(r[metric]) if r[metric] is not None else None, int(r["n"])))

metrics = spark.createDataFrame(metric_rows, "model STRING, scope STRING, metric STRING, value DOUBLE, n_visits LONG")
display(metrics.filter("scope = 'test_all'").groupBy("model").pivot("metric").agg(F.first("value")))

# COMMAND ----------

m = {(r["model"], r["metric"]): r["value"] for r in metrics.filter("scope = 'test_all'").collect()}
best_reg = min(["baseline", "linear", "gbt"], key=lambda k: m[(k, "mae")])
best_cla = max(["baseline", "linear", "gbt"], key=lambda k: m[(k, "auc")])
model_version = f"{version_base}_reg-{best_reg}_clf-{best_cla}"
print("best regression:", best_reg, "| best classification:", best_cla, "| version:", model_version)

spark.sql(f"""CREATE TABLE IF NOT EXISTS {catalog}.gold.model_metrics (
  model_version STRING, model STRING, scope STRING, metric STRING, value DOUBLE, n_visits LONG,
  is_selected BOOLEAN, computed_at TIMESTAMP) COMMENT 'test metrics of the wait-time models'""")
spark.sql(f"DELETE FROM {catalog}.gold.model_metrics WHERE model_version = '{model_version}'")
metrics.withColumn("model_version", F.lit(model_version)) \
    .withColumn("is_selected", ((F.col("model") == best_reg) & F.col("metric").isin("mae", "rmse"))
                | ((F.col("model") == best_cla) & F.col("metric").isin("auc", "precision_gt24", "recall_gt24"))) \
    .withColumn("computed_at", F.current_timestamp()) \
    .select("model_version", "model", "scope", "metric", "value", "n_visits", "is_selected", "computed_at") \
    .write.mode("append").saveAsTable(f"{catalog}.gold.model_metrics")

# COMMAND ----------

pred_query = f"""
  SELECT visit_id,
         round(reg_{best_reg}, 2) AS pred_wait_hours,
         round(cla_{best_cla}, 4) AS pred_gt24h_prob,
         '{model_version}' AS model_version,
         round(reg_baseline, 2) AS baseline_wait_hours,
         round(cla_baseline, 4) AS baseline_gt24h_prob,
         split,
         current_timestamp() AS predicted_at
  FROM all_preds
"""
# same trick as in ml_sql.py: create once, then INSERT OVERWRITE (the Job can write but doesn't own the table)
spark.sql(f"""CREATE TABLE IF NOT EXISTS {catalog}.gold.pred_visit
  COMMENT 'predicted wait at arrival for every visit that waited, with the baseline next to it'
  AS SELECT * FROM ({pred_query}) LIMIT 0""")
spark.sql(f"INSERT OVERWRITE {catalog}.gold.pred_visit {pred_query}")
display(spark.sql(f"SELECT split, count(*) FROM {catalog}.gold.pred_visit GROUP BY 1"))

# COMMAND ----------

# GBT feature importances. Trees get one input per feature, so names map 1:1.
rows = []
for task in ["regression", "classification"]:
    imp = fitted[(task, "gbt")].stages[-1].featureImportances.toArray()
    rows += [(model_version, task, name.replace("_idx", "").replace("_imp", ""), float(v))
             for name, v in zip(tree_inputs, imp)]
spark.sql(f"""CREATE TABLE IF NOT EXISTS {catalog}.gold.model_feature_importance (
  model_version STRING, task STRING, feature STRING, importance DOUBLE)
  COMMENT 'feature importance of the GBT models'""")
spark.createDataFrame(rows, "model_version STRING, task STRING, feature STRING, importance DOUBLE") \
    .write.insertInto(f"{catalog}.gold.model_feature_importance", overwrite=True)
display(spark.table(f"{catalog}.gold.model_feature_importance").orderBy("task", F.desc("importance")))
