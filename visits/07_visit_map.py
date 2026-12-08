# Databricks notebook source
# MAGIC %md
# MAGIC # 07. Visit on a map (for the manual check)
# MAGIC
# MAGIC Enter a `visit_id` from `gold.fct_port_visit` (or leave `random` to pick one at random in
# MAGIC `port_area`). The map shows the ship's track from `hours_around` before arrival to
# MAGIC `hours_around` after departure, coloured by state, together with the zones of the port.
# MAGIC Below the map: the visit row, so you can compare the times with the track.
# MAGIC
# MAGIC Colours: **orange** = slow in an anchorage (waiting), **green** = slow in a port zone (berth),
# MAGIC **blue** = moving or outside zones. Hover over a point for its time and speed.

# COMMAND ----------

# MAGIC %pip install folium shapely --quiet

# COMMAND ----------

dbutils.widgets.text("catalog", "ships", "Catalog")
dbutils.widgets.text("visit_id", "random", "visit_id")
dbutils.widgets.dropdown("port_area", "LA_LB", ["LA_LB", "HOU", "NYNJ"], "Port (for random)")
dbutils.widgets.text("hours_around", "6", "Hours before/after")
dbutils.widgets.text("stop_sog_kn", "1.0", "stop_sog_kn")

catalog = dbutils.widgets.get("catalog")
visit_id = dbutils.widgets.get("visit_id").strip()
port_area = dbutils.widgets.get("port_area")
hours = int(dbutils.widgets.get("hours_around"))
stop_sog = float(dbutils.widgets.get("stop_sog_kn"))

# COMMAND ----------

if visit_id in ("", "random"):
    v = spark.sql(f"SELECT * FROM {catalog}.gold.fct_port_visit WHERE port_area = '{port_area}' "
                  f"ORDER BY rand() LIMIT 1").first()
else:
    v = spark.sql(f"SELECT * FROM {catalog}.gold.fct_port_visit WHERE visit_id = '{visit_id}'").first()
assert v is not None, f"visit {visit_id} not found"
print("visit_id:", v["visit_id"])

track = spark.sql(f"""
  SELECT event_ts, lat, lon, sog, zone_id, zone_type
  FROM {catalog}.silver.silver_ais_zoned
  WHERE mmsi = '{v['mmsi']}' AND port_area = '{v['port_area']}'
    AND event_date BETWEEN date_sub(DATE'{v['arrival_ts']:%Y-%m-%d}', 1) AND date_add(DATE'{v['departure_ts']:%Y-%m-%d}', 1)
    AND event_ts BETWEEN TIMESTAMP'{v['arrival_ts']}' - INTERVAL {hours} HOURS
                     AND TIMESTAMP'{v['departure_ts']}' + INTERVAL {hours} HOURS
  ORDER BY event_ts
""").toPandas()
zones = spark.sql(f"SELECT zone_id, zone_type, zone_name, geometry_wkt FROM {catalog}.gold.dim_zone "
                  f"WHERE port_area = '{v['port_area']}'").toPandas()
print(len(track), "points")

# COMMAND ----------

import folium
from shapely import wkt
from shapely.geometry import mapping

m = folium.Map(location=[track.lat.mean(), track.lon.mean()], zoom_start=11, tiles="OpenStreetMap")
zone_colors = {"anchorage": "#e8a33d", "port": "#3a9a5b", "berth": "#3a9a5b"}
for z in zones.itertuples():
    highlight = z.zone_id in (v["anchorage_zone_id"], v["berth_zone_id"])
    folium.GeoJson(
        mapping(wkt.loads(z.geometry_wkt)),
        style_function=lambda _, c=zone_colors.get(z.zone_type, "#888"), h=highlight: {
            "color": c, "weight": 3 if h else 1, "fillOpacity": 0.25 if h else 0.08},
        tooltip=f"{z.zone_name} ({z.zone_type}, {z.zone_id})",
    ).add_to(m)

folium.PolyLine(track[["lat", "lon"]].values.tolist(), color="#555", weight=1).add_to(m)
for p in track.itertuples():
    if p.zone_type == "anchorage" and p.sog <= stop_sog:
        color = "#e8a33d"
    elif p.zone_type in ("port", "berth") and p.sog <= stop_sog:
        color = "#3a9a5b"
    else:
        color = "#2f6fdf"
    folium.CircleMarker([p.lat, p.lon], radius=2, color=color, fill=True,
                        tooltip=f"{p.event_ts:%Y-%m-%d %H:%M} UTC · {p.sog} kn · {p.zone_id or 'outside'}").add_to(m)

displayHTML(m._repr_html_())

# COMMAND ----------

display(spark.sql(f"""
  SELECT visit_id, vessel_name, vessel_type, arrival_ts, berth_ts, departure_ts, wait_hours, berth_hours,
         anchorage_zone_id, berth_zone_id, draft_before, draft_after, has_gaps, max_gap_hours, is_partial
  FROM {catalog}.gold.fct_port_visit WHERE visit_id = '{v['visit_id']}'
"""))
