"""Builds the Lakeview dashboard definition `where_ships_wait.lvdash.json`.

Run locally: `python build_dashboard.py [catalog]`. The JSON is then created or updated in the
workspace with `databricks lakeview create/update` (see DATA_PRODUCT_GUIDE.md). All datasets read
the gold tables directly, so the dashboard needs no manual data copies.
"""
from __future__ import annotations

import json
import sys

CAT = sys.argv[1] if len(sys.argv) > 1 else "ships"
G = f"{CAT}.gold"

LENGTH_CLASS = ("CASE WHEN length IS NULL THEN 'unknown' WHEN length < 150 THEN '1: < 150 m' "
                "WHEN length < 250 THEN '2: 150-250 m' WHEN length < 300 THEN '3: 250-300 m' ELSE '4: >= 300 m' END")

METRIC_NAMES = ("CASE metric WHEN 'mae' THEN 'MAE' WHEN 'rmse' THEN 'RMSE' WHEN 'auc' THEN 'AUC' "
                "WHEN 'precision_gt24' THEN 'precision' ELSE 'recall' END")

FEATURE_NAMES = {
    "waiting_place": "where it waits", "length": "ship length", "width": "ship width",
    "draft_before": "draft on arrival", "draft_missing": "draft unknown", "vessel_type": "vessel type",
    "port_area": "port", "arrival_hour_local": "hour of arrival", "arrival_dow_local": "weekday",
    "arrival_month": "month", "is_weekend_num": "weekend", "ships_waiting_port": "ships waiting in port",
    "ships_waiting_same_type": "ships of same type waiting", "ships_waiting_same_anchorage": "ships waiting at same place",
    "arrivals_7d": "arrivals, last 7 days", "berthed_7d": "berthed, last 7 days", "avg_wait_7d": "avg wait, last 7 days",
    "median_wait_7d": "median wait, last 7 days", "avg_wait_7d_same_type": "avg wait same type, last 7 days",
}
FEATURE_CASE = "CASE feature " + " ".join(f"WHEN '{k}' THEN '{v}'" for k, v in FEATURE_NAMES.items()) + " ELSE feature END"

DATASETS = {
    "ds_visits": f"""
SELECT visit_id, port_area, vessel_type, CAST(year(arrival_date) AS STRING) AS year,
       month(arrival_date) AS month, {LENGTH_CLASS} AS length_class,
       wait_hours, berth_hours,
       CASE WHEN wait_hours > 0 THEN 100.0 ELSE 0.0 END AS waited_pct,
       CASE WHEN waiting_area IN ('outside', 'both') THEN 100.0 ELSE 0.0 END AS at_sea_pct
FROM {G}.fct_port_visit WHERE NOT is_partial""",
    "ds_waited": f"""
SELECT visit_id, port_area, vessel_type, CAST(year(arrival_date) AS STRING) AS year,
       month(arrival_date) AS month, {LENGTH_CLASS} AS length_class,
       wait_hours, CASE WHEN wait_hours > 24 THEN 100.0 ELSE 0.0 END AS gt24_pct
FROM {G}.fct_port_visit WHERE NOT is_partial AND wait_hours > 0""",
}
PORTS = {"LA_LB": "Los Angeles / Long Beach", "HOU": "Houston / Galveston", "NYNJ": "New York / New Jersey"}
DAILY_NOTES = {
    "LA_LB": "Weekly average. From mid-November 2021 ships were held far offshore under the new queueing "
             "system, beyond the area of our data, so the line drops.",
    "HOU": "Weekly average. Sudden dips are gaps in the NOAA feed or storms (Nicholas Sep 2021, Beryl Jul 2024).",
    "NYNJ": "Weekly average. Most New York waiting happens at sea, south of Long Island, not in the anchorages.",
}
for port in PORTS:
    DATASETS[f"ds_map_{port}"] = f"""
SELECT z.zone_name, z.centroid_lat AS lat, z.centroid_lon AS lon, v.vessel_type,
       CAST(year(v.arrival_date) AS STRING) AS year, v.wait_hours
FROM {G}.fct_port_visit v JOIN {G}.dim_zone z ON z.zone_id = v.anchorage_zone_id
WHERE NOT v.is_partial AND v.port_area = '{port}'"""
    # ships waiting per day, averaged by week so 2021 and 2024 fit on one axis
    # (week 53 has only 1-2 days, hence the division by the real number of days)
    DATASETS[f"ds_daily_{port}"] = f"""
SELECT vessel_type, CAST(year(d) AS STRING) AS year, floor((dayofyear(d) - 1) / 7) + 1 AS week,
       count(*) / CASE WHEN dayofyear(d) > 364 THEN dayofyear(last_day(make_date(year(d), 12, 1))) - 364
                       ELSE 7 END AS ships_per_day
FROM (SELECT vessel_type, explode(sequence(to_date(arrival_ts), to_date(berth_ts))) AS d
      FROM {G}.fct_port_visit WHERE wait_hours > 0 AND port_area = '{port}')
WHERE year(d) IN (2021, 2024)
GROUP BY vessel_type, d"""
DATASETS.update({
    "ds_pred": f"""
SELECT f.visit_id, f.port_area, f.vessel_type, CAST(f.year AS STRING) AS year,
       f.wait_hours AS actual_wait_h, p.pred_wait_hours AS predicted_wait_h,
       p.baseline_wait_hours AS baseline_wait_h, p.pred_gt24h_prob, p.model_version
FROM {G}.pred_visit p JOIN {G}.features_visit f USING (visit_id)
WHERE p.split = 'test'""",
    "ds_pred_long": f"""
SELECT f.port_area, f.vessel_type, CAST(f.year AS STRING) AS year, m.model, m.abs_error_h
FROM {G}.pred_visit p JOIN {G}.features_visit f USING (visit_id)
LATERAL VIEW inline(array(
    named_struct('model', 'GBT', 'abs_error_h', abs(p.pred_wait_hours - f.wait_hours)),
    named_struct('model', 'baseline', 'abs_error_h', abs(p.baseline_wait_hours - f.wait_hours)))) m
WHERE p.split = 'test'""",
    "ds_metrics_err": f"""
SELECT CASE model WHEN 'gbt' THEN 'GBT' ELSE model END AS model, {METRIC_NAMES} AS metric, round(value, 1) AS value
FROM {G}.model_metrics
WHERE scope = 'test_all' AND metric IN ('mae', 'rmse')
  AND model_version = (SELECT max_by(model_version, computed_at) FROM {G}.model_metrics)""",
    "ds_metrics_cls": f"""
SELECT CASE model WHEN 'gbt' THEN 'GBT' ELSE model END AS model, {METRIC_NAMES} AS metric, round(value, 3) AS value
FROM {G}.model_metrics
WHERE scope = 'test_all' AND metric IN ('auc', 'precision_gt24', 'recall_gt24')
  AND model_version = (SELECT max_by(model_version, computed_at) FROM {G}.model_metrics)""",
    "ds_importance": f"""
SELECT CASE task WHEN 'regression' THEN 'wait, hours' ELSE 'wait > 24 h' END AS task,
       {FEATURE_CASE} AS feature, round(importance, 3) AS importance
FROM {G}.model_feature_importance""",
    "ds_pred_buckets": f"""
SELECT f.port_area, f.vessel_type, CAST(f.year AS STRING) AS year,
       CASE WHEN f.wait_hours < 12 THEN '1: < 12 h' WHEN f.wait_hours < 24 THEN '2: 12-24 h'
            WHEN f.wait_hours < 48 THEN '3: 1-2 days' WHEN f.wait_hours < 96 THEN '4: 2-4 days'
            ELSE '5: > 4 days' END AS actual_bucket,
       s.series, s.hours
FROM {G}.pred_visit p JOIN {G}.features_visit f USING (visit_id)
LATERAL VIEW inline(array(
    named_struct('series', '1 actual', 'hours', f.wait_hours),
    named_struct('series', '2 GBT', 'hours', p.pred_wait_hours),
    named_struct('series', '3 baseline', 'hours', p.baseline_wait_hours))) s
WHERE p.split = 'test'""",
})

_n = 0


def _name(prefix):
    global _n
    _n += 1
    return f"{prefix}_{_n:02d}"


def f(name, expr=None):
    return {"name": name, "expression": expr or f"`{name}`"}


def chart(kind, ds, fields, enc, title, pos, desc=None, disaggregated=False, version=3, group=False):
    frame = {"showTitle": True, "title": title}
    if desc:
        frame.update(showDescription=True, description=desc)
    return {"widget": {"name": _name(kind),
                       "queries": [{"name": "main_query",
                                    "query": {"datasetName": ds, "fields": fields, "disaggregated": disaggregated}}],
                       "spec": {"version": version, "widgetType": kind, "encodings": enc, "frame": frame,
                                **({"mark": {"layout": "group"}} if group else {})}},
            "position": pos}


def text(paragraphs, pos):
    # the text box glues its lines together, so every paragraph needs its own blank line
    lines = []
    for para in paragraphs:
        lines += [para + "\n", "\n"]
    return {"widget": {"name": _name("text"), "multilineTextboxSpec": {"lines": lines[:-1]}}, "position": pos}


def num_format(places):
    return {"type": "number-plain", "abbreviation": "none", "decimalPlaces": {"type": "max", "places": places}}


def counter(ds, name, expr, title, pos, places=1):
    return chart("counter", ds, [f(name, expr)],
                 {"value": {"fieldName": name, "displayName": title, "format": num_format(places)}},
                 title, pos, version=2)


def P(x, y, w, h):
    return {"x": x, "y": y, "width": w, "height": h}


cat = lambda n, d=None: {"fieldName": n, "scale": {"type": "categorical"}, **({"displayName": d} if d else {})}
qnt = lambda n, d=None: {"fieldName": n, "scale": {"type": "quantitative"}, **({"displayName": d} if d else {})}
tmp = lambda n, d=None: {"fieldName": n, "scale": {"type": "temporal"}, **({"displayName": d} if d else {})}

overview = [
    text(["## Where ships wait",
          "Port visits of cargo ships and tankers rebuilt from AIS positions in Los Angeles / Long Beach (LA_LB), "
          "Houston (HOU) and New York / New Jersey (NYNJ), 2021 and 2024. "
          "A **wait** is the time from stopping to wait (at an anchorage or at sea) to reaching a berth. "
          "Use **Global filters** (top left) for port, vessel type and year."],
         P(0, 0, 6, 2)),
    counter("ds_visits", "visits", "COUNT(`visit_id`)", "Port visits", P(0, 2, 1, 2), places=0),
    counter("ds_visits", "waited", "AVG(`waited_pct`)", "% of ships that waited", P(1, 2, 1, 2)),
    counter("ds_waited", "median_wait", "MEDIAN(`wait_hours`)", "Median wait, h (ships that waited)", P(2, 2, 1, 2)),
    counter("ds_waited", "gt24", "AVG(`gt24_pct`)", "% of them waiting > 24 h", P(3, 2, 1, 2)),
    counter("ds_visits", "at_sea", "AVG(`at_sea_pct`)", "% of ships that waited at sea", P(4, 2, 1, 2)),
    text(["**Reading the numbers.** Ships that go straight to a berth have no wait and are not in the "
          "wait figures. All times are estimated from GPS position and speed."], P(5, 2, 1, 2)),
    *[chart("symbol-map", f"ds_map_{port}",
            [f("lat"), f("lon"), f("zone_name"), f("count(wait_hours)", "COUNT(`wait_hours`)"),
             f("median(wait_hours)", "MEDIAN(`wait_hours`)")],
            {"coordinates": {"latitude": {"fieldName": "lat", "displayName": "latitude"},
                             "longitude": {"fieldName": "lon", "displayName": "longitude"}},
             "size": qnt("count(wait_hours)", "visits that waited here"),
             "color": qnt("median(wait_hours)", "median wait, h"),
             "extra": [{"fieldName": "zone_name", "displayName": "anchorage"}]},
            f"{name}: where ships wait", P(2 * i, 4, 2, 6),
            "Official anchorages only (waiting at sea is in the other charts). Size = visits, colour = median wait (h).",
            version=2)
      for i, (port, name) in enumerate(PORTS.items())],
    chart("bar", "ds_waited", [f("port_area"), f("year"), f("median(wait_hours)", "MEDIAN(`wait_hours`)")],
          {"x": cat("port_area", "port"), "y": qnt("median(wait_hours)", "median wait, h"),
           "color": cat("year", "year")},
          "2021 vs 2024: median wait of ships that waited, h", P(0, 10, 3, 5), group=True),
    chart("bar", "ds_waited", [f("port_area"), f("year"), f("avg(gt24_pct)", "AVG(`gt24_pct`)")],
          {"x": cat("port_area", "port"), "y": qnt("avg(gt24_pct)", "% waiting > 24 h"), "color": cat("year", "year")},
          "2021 vs 2024: share of waiting ships waiting > 24 h, %", P(3, 10, 3, 5), group=True),
    *[chart("line", f"ds_daily_{port}", [f("week"), f("year"), f("sum(ships_per_day)", "SUM(`ships_per_day`)")],
            {"x": qnt("week", "week of the year"), "y": qnt("sum(ships_per_day)", "ships waiting per day"),
             "color": cat("year", "year")},
            f"{name}: ships waiting per day", P(2 * i, 15, 2, 5), DAILY_NOTES[port])
      for i, (port, name) in enumerate(PORTS.items())],
    chart("line", "ds_waited", [f("month"), f("year"), f("median(wait_hours)", "MEDIAN(`wait_hours`)")],
          {"x": qnt("month", "month"), "y": qnt("median(wait_hours)", "median wait, h"), "color": cat("year", "year")},
          "Seasonality: median wait by month", P(0, 20, 3, 5)),
    chart("bar", "ds_waited", [f("length_class"), f("vessel_type"), f("median(wait_hours)", "MEDIAN(`wait_hours`)")],
          {"x": cat("length_class", "ship length"), "y": qnt("median(wait_hours)", "median wait, h"),
           "color": cat("vessel_type", "type")},
          "Wait by vessel type and size", P(3, 20, 3, 5),
          "AIS can't tell container ships from bulk carriers: both are Cargo.", group=True),
]

prediction = [
    text(["## Predicting the wait on arrival",
          "When a ship stops to wait (at an anchorage or at sea), the model predicts how many hours it will wait and the chance that the "
          "wait goes over 24 h. It is trained on January–September and tested on **October–December** of 2021 "
          "and 2024, months it has never seen. The **baseline** is simply the median wait for the same port and "
          "vessel type."],
         P(0, 0, 6, 2)),
    chart("bar", "ds_metrics_err", [f("metric"), f("model"), f("sum(value)", "SUM(`value`)")],
          {"x": cat("metric", "metric"), "y": qnt("sum(value)", "hours"), "color": cat("model", "model")},
          "Wait in hours: error, model vs baseline", P(0, 2, 2, 5),
          "MAE and RMSE on the test months, in hours. Lower is better.", group=True),
    chart("bar", "ds_metrics_cls", [f("metric"), f("model"), f("sum(value)", "SUM(`value`)")],
          {"x": cat("metric", "metric"), "y": qnt("sum(value)", "score"), "color": cat("model", "model")},
          "Wait over 24 h: model vs baseline", P(2, 2, 2, 5),
          "AUC, precision and recall for \"waits more than 24 h\" on the test months. Higher is better.", group=True),
    chart("bar", "ds_pred_long", [f("port_area"), f("model"), f("avg(abs_error_h)", "AVG(`abs_error_h`)")],
          {"x": cat("port_area", "port"), "y": qnt("avg(abs_error_h)", "mean absolute error, h"),
           "color": cat("model", "model")},
          "Error by port, h", P(4, 2, 2, 5), "Mean absolute error on the test months. Lower is better.", group=True),
    chart("bar", "ds_pred_buckets", [f("actual_bucket"), f("series"), f("median(hours)", "MEDIAN(`hours`)")],
          {"x": cat("actual_bucket", "actual wait"), "y": qnt("median(hours)", "median, h"),
           "color": cat("series", "")},
          "Short and long waits: what the model predicts", P(0, 7, 3, 7),
          "Test visits grouped by their actual wait. The model moves in the right direction, but it keeps "
          "predicting 1-2 days: it can't foresee very short or very long waits.", group=True),
    chart("scatter", "ds_pred", [f("actual_wait_h"), f("predicted_wait_h"), f("port_area")],
          {"x": qnt("actual_wait_h", "actual wait, h"), "y": qnt("predicted_wait_h", "predicted wait, h"),
           "color": cat("port_area", "port")},
          "Predicted vs actual wait, one point per test visit", P(3, 7, 3, 7),
          "A perfect model would put every point on the diagonal.", disaggregated=True),
    chart("bar", "ds_importance", [f("feature"), f("task"), f("sum(importance)", "SUM(`importance`)")],
          {"x": {**cat("feature", "feature"), "scale": {"type": "categorical", "sort": {"by": "y-reversed"}}},
           "y": qnt("sum(importance)", "importance"), "color": cat("task", "model")},
          "What the models rely on (GBT feature importance)", P(0, 14, 6, 6), group=True),
    text(["**What the model can and can't do.** It beats the baseline, mostly in LA_LB, but the error is "
          "still large: the wait depends on berth schedules and cargo, which AIS doesn't show. "
          "Use it as an early estimate, not as a schedule."], P(0, 20, 6, 1)),
]


def filter_widget(field, title, pos, kind="filter-multi-select"):
    dss = [ds for ds, sql in DATASETS.items() if f" AS {field}" in sql or f"{field}," in sql.split("FROM")[0]
           or f" {field}\n" in sql.split("FROM")[0]]
    queries = [{"name": f"f_{ds}_{field}",
                "query": {"datasetName": ds, "fields": [f(field)], "disaggregated": False}} for ds in dss]
    return {"widget": {"name": _name("filter"), "queries": queries,
                       "spec": {"version": 2, "widgetType": kind,
                                "encodings": {"fields": [{"fieldName": field, "displayName": title,
                                                          "queryName": q["name"]} for q in queries]},
                                "frame": {"showTitle": True, "title": title}}},
            "position": pos}


filters = [filter_widget("port_area", "Port", P(0, 0, 2, 1)),
           filter_widget("vessel_type", "Vessel type", P(2, 0, 2, 1)),
           filter_widget("year", "Year", P(4, 0, 2, 1))]

dashboard = {
    "datasets": [{"name": n, "displayName": n.replace("ds_", ""), "queryLines": [l + "\n" for l in sql.strip().splitlines()]}
                 for n, sql in DATASETS.items()],
    "pages": [
        {"name": "overview", "displayName": "Where ships wait", "pageType": "PAGE_TYPE_CANVAS", "layout": overview},
        {"name": "prediction", "displayName": "Prediction", "pageType": "PAGE_TYPE_CANVAS", "layout": prediction},
        {"name": "filters", "displayName": "Filters", "pageType": "PAGE_TYPE_GLOBAL_FILTERS", "layout": filters},
    ],
    "uiSettings": {"theme": {"widgetHeaderAlignment": "ALIGNMENT_UNSPECIFIED"}, "applyModeEnabled": False},
}

if __name__ == "__main__":
    out = "where_ships_wait.lvdash.json"
    with open(out, "w") as fh:
        json.dump(dashboard, fh, indent=1)
    for fw in filters:
        print(fw["widget"]["spec"]["encodings"]["fields"][0]["displayName"], "->",
              [q["query"]["datasetName"] for q in fw["widget"]["queries"]])
    print("written", out)
