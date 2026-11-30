"""Ingestion pipeline functions

Sections:
    1. Download      run(), process_day(), filter_file()        (notebook 01_download_and_bronze)
    2. Silver        build_silver(), dq_summary()               (notebook 02_silver)
    3. Code tables   build_dim_vessel_type(), build_dim_nav_status(), build_dim_date()   (notebook 03)
    4. Zones         build_zones(), plot_zones()                (notebook 03_zones_and_dimensions)
"""
from __future__ import annotations

import io
import contextlib
import csv
import datetime as dt
import logging
import os
import re
import shutil
import tempfile
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Iterator, Optional

import numpy as np
import pandas as pd
import requests
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

import config
from config import CANONICAL_COLUMNS, canonical_name



# ============================================================================
# 1. DOWNLOAD: NOAA daily files -> filtered Parquet in the Volume
# ============================================================================
log = logging.getLogger("pipeline")
_log_lock = threading.Lock()

LOG_FIELDS = ["day", "status", "source_format", "url", "rows_in", "rows_kept", "seconds", "message"]


# --------------------------------------------------------------------------- URLs
def candidate_urls(day: dt.date) -> list[tuple[str, str]]:
    return [
        ("v2", f"{config.NOAA_V2_BASE}/csv{day.year}/ais-{day.isoformat()}.csv.zst"),
        ("legacy", f"{config.NOAA_LEGACY_BASE}/{day.year}/AIS_{day.year}_{day:%m}_{day:%d}.zip"),
    ]


def daterange(start: dt.date, end: dt.date) -> Iterator[dt.date]:
    for i in range((end - start).days + 1):
        yield start + dt.timedelta(days=i)


# ----------------------------------------------------------------------- download
def fetch_to_file(url: str, path: str, retries: int = 3) -> bool:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, timeout=(30, 300)) as resp:
                if resp.status_code == 404:
                    return False
                resp.raise_for_status()
                with open(path, "wb") as out:
                    for block in resp.iter_content(chunk_size=8 * 1024 * 1024):
                        out.write(block)
            return True
        except requests.RequestException as exc:
            last_error = exc
            log.warning("attempt %d/%d failed for %s: %s", attempt, retries, url, exc)
            time.sleep(5 * attempt)
    raise RuntimeError(f"download failed after {retries} attempts: {url}: {last_error}")


@contextlib.contextmanager
def open_csv_stream(path: str):
    if path.endswith(".zst"):
        import zstandard

        with open(path, "rb") as raw:
            yield zstandard.ZstdDecompressor().stream_reader(raw)
    elif path.endswith(".zip"):
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if not names:
                raise ValueError(f"no CSV inside {path}")
            with archive.open(names[0]) as member:
                yield member
    else:
        raise ValueError(f"unsupported file type: {path}")


# ------------------------------------------------------------------------ filter
def _port_labels(lat: pd.Series, lon: pd.Series, ports: dict[str, tuple]) -> np.ndarray:
    conditions = []
    names = []
    for name, (min_lon, min_lat, max_lon, max_lat) in ports.items():
        conditions.append(
            (lat >= min_lat) & (lat <= max_lat) & (lon >= min_lon) & (lon <= max_lon)
        )
        names.append(name)
    return np.select(conditions, names, default="")


def filter_file(path: str, ports: dict[str, tuple], chunksize: int = 500_000) -> tuple[pd.DataFrame, int]:
    kept: list[pd.DataFrame] = []
    rows_in = 0
    with open_csv_stream(path) as stream:
        reader = pd.read_csv(
            stream, dtype=str, chunksize=chunksize,
            keep_default_na=False, na_values=[""], on_bad_lines="warn",
        )
        for chunk in reader:
            rows_in += len(chunk)
            chunk.columns = [canonical_name(c) for c in chunk.columns]
            lat = pd.to_numeric(chunk["latitude"], errors="coerce")
            lon = pd.to_numeric(chunk["longitude"], errors="coerce")
            labels = _port_labels(lat, lon, ports)
            mask = labels != ""
            if mask.any():
                part = chunk.loc[mask].copy()
                part["port_area"] = labels[mask]
                kept.append(part)
    if kept:
        out = pd.concat(kept, ignore_index=True)
    else:
        out = pd.DataFrame(columns=CANONICAL_COLUMNS + ["port_area"])
    for col in CANONICAL_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    return out[CANONICAL_COLUMNS + ["port_area"]], rows_in


# --------------------------------------------------------------------- one day
def _write_file(path: str, data: bytes) -> None:
    if os.path.exists(path):
        os.remove(path)
    with open(path, "wb") as fh:
        fh.write(data)


def _append_log(dest: str, record: dict) -> None:
    path = os.path.join(dest, "download_log.csv")
    with _log_lock:
        rows: list[dict] = []
        if os.path.exists(path):
            with open(path, newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
        rows.append({k: record.get(k, "") for k in LOG_FIELDS})
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=LOG_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
        _write_file(path, buf.getvalue().encode("utf-8"))

def output_path(dest: str, day: dt.date) -> str:
    return os.path.join(dest, "raw", str(day.year), f"ais-{day.isoformat()}.parquet")


def process_day(
    day: dt.date,
    dest: str,
    ports: dict[str, tuple],
    fetch: Callable[[str, str], bool] = fetch_to_file,
    force: bool = False,
) -> dict:
    started = time.time()
    target = output_path(dest, day)
    record = {"day": day.isoformat()}
    if os.path.exists(target) and not force:
        record.update(status="skipped", message="already downloaded")
        return record

    tmp_dir = tempfile.mkdtemp(prefix="ais_")
    try:
        for fmt, url in candidate_urls(day):
            local = os.path.join(tmp_dir, os.path.basename(url))
            if not fetch(url, local):
                continue
            df, rows_in = filter_file(local, ports)
            df.insert(0, "source_day", day.isoformat())
            df.insert(1, "source_format", fmt)
            df = df.astype("string")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            tmp_target = os.path.join(tmp_dir, "out.parquet")
            df.to_parquet(tmp_target, index=False)
            with open(tmp_target, "rb") as fh:
                data = fh.read()
            try:
                _write_file(target, data)
            except Exception:
                if os.path.exists(target):
                    os.remove(target)
                raise
            record.update(status="ok", source_format=fmt, url=url,
                          rows_in=rows_in, rows_kept=len(df))
            return record
        record.update(status="missing", message="no file found for any known URL pattern")
        return record
    except Exception as exc:
        log.exception("failed on %s", day)
        record.update(status="error", message=str(exc)[:300])
        return record
    finally:
        record["seconds"] = round(time.time() - started, 1)
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ----------------------------------------------------------------------- driver
def run(
    start: str,
    end: str,
    dest: str,
    ports: dict[str, tuple] | None = None,
    workers: int = 4,
    force: bool = False,
    fetch: Callable[[str, str], bool] = fetch_to_file,
) -> list[dict]:
    ports = ports or config.PORT_AREAS
    days = list(daterange(dt.date.fromisoformat(start), dt.date.fromisoformat(end)))
    os.makedirs(dest, exist_ok=True)
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(process_day, d, dest, ports, fetch, force): d for d in days}
        for fut in as_completed(futures):
            rec = fut.result()
            _append_log(dest, rec)
            results.append(rec)
            log.info("%s %s rows_kept=%s", rec["day"], rec["status"], rec.get("rows_kept", ""))
    results.sort(key=lambda r: r["day"])
    summary = {s: sum(1 for r in results if r["status"] == s) for s in ("ok", "skipped", "missing", "error")}
    log.info("done: %s", summary)
    return results


# ============================================================================
# 2. SILVER: types, data-quality rules, quarantine
# ============================================================================
EARTH_RADIUS_NM = 3440.065

SILVER_COLUMNS = [
    "mmsi", "event_ts", "event_date", "lat", "lon", "sog", "cog", "heading",
    "vessel_name", "imo", "call_sign", "vessel_type_code", "status_code",
    "length", "width", "draft", "cargo", "transceiver", "port_area",
    "source_day", "dq_flags",
]
QUARANTINE_COLUMNS = SILVER_COLUMNS[:-1] + ["raw_base_date_time", "reject_reason"]


# --------------------------------------------------------------------- casting
def cast_bronze(bronze: DataFrame) -> DataFrame:
    as_double = lambda c: F.expr(f"try_cast(`{c}` as double)")
    as_int = lambda c: F.expr(f"try_cast(try_cast(`{c}` as double) as int)")
    return bronze.select(
        F.trim(F.col("mmsi")).alias("mmsi"),
        F.col("base_date_time").alias("raw_base_date_time"),
        F.expr("try_to_timestamp(base_date_time)").alias("event_ts"),
        as_double("latitude").alias("lat"),
        as_double("longitude").alias("lon"),
        as_double("sog").alias("sog"),
        as_double("cog").alias("cog"),
        as_int("heading").alias("heading"),
        F.when(F.trim(F.col("vessel_name")) == "", None).otherwise(F.trim(F.col("vessel_name"))).alias("vessel_name"),
        F.col("imo").alias("imo"),
        F.col("call_sign").alias("call_sign"),
        as_int("vessel_type").alias("vessel_type_code"),
        as_int("status").alias("status_code"),
        as_double("length").alias("length"),
        as_double("width").alias("width"),
        as_double("draft").alias("draft"),
        as_int("cargo").alias("cargo"),
        F.col("transceiver").alias("transceiver"),
        F.col("port_area").alias("port_area"),
        F.col("source_day").alias("source_day"),
    )


# ------------------------------------------------------------------ hard rules
def _hard_reason() -> "F.Column":
    lat, lon, sog = F.col("lat"), F.col("lon"), F.col("sog")
    bad_coordinates = (
        lat.isNull() | lon.isNull()
        | (F.abs(lat) > 90) | (F.abs(lon) > 180)
        | ((lat == 0) & (lon == 0))
    )
    lo, hi = config.SOG_RANGE
    return (
        F.when(F.col("event_ts").isNull(), "bad_timestamp")
        .when(F.col("mmsi").isNull() | ~F.col("mmsi").rlike(config.MMSI_REGEX), "bad_mmsi")
        .when(bad_coordinates, "bad_coordinates")
        .when(sog.isNotNull() & ((sog < lo) | (sog > hi)), "speed_out_of_range")
    )


# ------------------------------------------------------------------ soft rules
def _apply_soft_rules(df: DataFrame) -> DataFrame:
    checks = [
        ("cog", "cog_out_of_range", config.COG_RANGE),
        ("heading", "heading_out_of_range", config.HEADING_RANGE),
        ("draft", "draft_out_of_range", config.DRAFT_RANGE),
        ("length", "length_out_of_range", config.LENGTH_RANGE),
        ("width", "width_out_of_range", config.WIDTH_RANGE),
    ]
    flags = [F.when(F.col("sog").isNull(), F.lit("sog_missing"))]
    out_of_range_by_column = {}
    for column, code, (low, high) in checks:
        out_of_range = F.col(column).isNotNull() & ((F.col(column) < low) | (F.col(column) > high))
        out_of_range_by_column[column] = out_of_range
        flags.append(F.when(out_of_range, F.lit(code)))
    # Flags first, computed on the original values; only then null the values.
    df = df.withColumn("dq_flags", F.array_compact(F.array(*flags)))
    for column, out_of_range in out_of_range_by_column.items():
        df = df.withColumn(column, F.when(out_of_range, F.lit(None)).otherwise(F.col(column)))
    return df


# ----------------------------------------------------------------- jump check
def _haversine_nm(lat1, lon1, lat2, lon2):
    p1, p2 = F.radians(lat1), F.radians(lat2)
    dphi, dlambda = F.radians(lat2 - lat1), F.radians(lon2 - lon1)
    a = F.sin(dphi / 2) ** 2 + F.cos(p1) * F.cos(p2) * F.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_NM * F.asin(F.sqrt(a))


def _flag_jumps(df: DataFrame) -> DataFrame:
    w = Window.partitionBy("mmsi").orderBy("event_ts")
    ts = F.col("event_ts").cast("double")

    def leg(prev_next: str):
        lat_n, lon_n, ts_n = (F.lag if prev_next == "prev" else F.lead)(F.col("lat")).over(w), \
            (F.lag if prev_next == "prev" else F.lead)(F.col("lon")).over(w), \
            (F.lag if prev_next == "prev" else F.lead)(ts).over(w)
        dist = _haversine_nm(F.col("lat"), F.col("lon"), lat_n, lon_n)
        seconds = F.abs(ts - ts_n)
        speed = F.when(seconds >= config.MIN_JUMP_DT_SECONDS, dist / (seconds / 3600.0))
        return F.coalesce((speed > config.MAX_JUMP_KNOTS) & (dist > config.MIN_JUMP_NM), F.lit(False))

    return df.withColumn("is_jump", leg("prev") & leg("next"))


# --------------------------------------------------------------------- driver
def build_silver(bronze: DataFrame) -> tuple[DataFrame, DataFrame]:
    bronze.sparkSession.conf.set("spark.sql.session.timeZone", "UTC")

    typed = cast_bronze(bronze).withColumn("reject_reason", _hard_reason())
    typed = _apply_soft_rules(typed).withColumn("event_date", F.to_date("event_ts"))

    rejected_early = typed.filter(F.col("reject_reason").isNotNull())
    candidates = typed.filter(F.col("reject_reason").isNull())

    dedup_window = Window.partitionBy("mmsi", "event_ts").orderBy(
        F.col("lat"), F.col("lon"), F.col("sog").asc_nulls_last(), F.col("source_day"),
    )
    candidates = candidates.withColumn("_rn", F.row_number().over(dedup_window))
    duplicates = candidates.filter(F.col("_rn") > 1).withColumn("reject_reason", F.lit("duplicate"))
    unique = candidates.filter(F.col("_rn") == 1)

    flagged = _flag_jumps(unique)
    jumps = flagged.filter(F.col("is_jump")).withColumn("reject_reason", F.lit("position_jump"))
    good = flagged.filter(~F.col("is_jump"))

    silver = good.select(*SILVER_COLUMNS)
    quarantine = (
        rejected_early.unionByName(duplicates.drop("_rn"))
        .unionByName(jumps.drop("_rn", "is_jump"))
        .select(*QUARANTINE_COLUMNS)
    )
    return silver, quarantine


# ------------------------------------------------------------------ DQ report
def dq_summary(n_bronze: int, silver: DataFrame, quarantine: DataFrame, run_info: dict | None = None) -> DataFrame:
    spark = silver.sparkSession
    n_silver = silver.count()
    rows = [("rows_in_bronze", n_bronze), ("rows_in_silver", n_silver)]
    rows += [(f"rejected:{r['reject_reason']}", r["count"])
             for r in quarantine.groupBy("reject_reason").count().orderBy("reject_reason").collect()]
    df = spark.createDataFrame(rows, ["metric", "rows"]).withColumn(
        "pct_of_bronze", F.round(F.col("rows") / F.lit(max(n_bronze, 1)) * 100, 3)
    )
    for key, value in (run_info or {}).items():
        df = df.withColumn(key, F.lit(value))
    return df.withColumn("computed_at", F.current_timestamp())


# ============================================================================
# 3. CODE TABLES: vessel types, navigation status, calendar
# ============================================================================
def _vessel_type_rows() -> list[tuple[int, str, str]]:
    rows: list[tuple[int, str, str]] = [(0, "Unknown", "Not available")]
    for code in range(1, 20):
        rows.append((code, "Reserved", "Reserved for future use"))
    for code in range(20, 30):
        rows.append((code, "Other", "Wing in ground (WIG)"))
    named = {
        30: ("Fishing", "Fishing"),
        31: ("Tug/Tow", "Towing"),
        32: ("Tug/Tow", "Towing (length over 200 m or breadth over 25 m)"),
        33: ("Other", "Dredging or underwater operations"),
        34: ("Other", "Diving operations"),
        35: ("Military", "Military operations"),
        36: ("Pleasure", "Sailing"),
        37: ("Pleasure", "Pleasure craft"),
        50: ("Other", "Pilot vessel"),
        51: ("Other", "Search and rescue vessel"),
        52: ("Tug/Tow", "Tug"),
        53: ("Other", "Port tender"),
        54: ("Other", "Anti-pollution equipment"),
        55: ("Other", "Law enforcement"),
        58: ("Other", "Medical transport"),
        59: ("Other", "Noncombatant ship"),
    }
    for code in range(30, 60):
        if code in named:
            group, desc = named[code]
            rows.append((code, group, desc))
        elif 40 <= code < 50:
            rows.append((code, "Other", "High-speed craft (HSC)"))
        else:
            rows.append((code, "Other", "Reserved"))
    for code in range(60, 70):
        rows.append((code, "Passenger", "Passenger"))
    for code in range(70, 80):
        rows.append((code, "Cargo", "Cargo (includes container ships and bulk carriers)"))
    for code in range(80, 90):
        rows.append((code, "Tanker", "Tanker"))
    for code in range(90, 100):
        rows.append((code, "Other", "Other type"))
    return rows


_NAV_STATUS = [
    (0, "Under way using engine"),
    (1, "At anchor"),
    (2, "Not under command"),
    (3, "Restricted manoeuvrability"),
    (4, "Constrained by her draught"),
    (5, "Moored"),
    (6, "Aground"),
    (7, "Engaged in fishing"),
    (8, "Under way sailing"),
    (9, "Reserved (HSC)"),
    (10, "Reserved (WIG)"),
    (11, "Power-driven vessel towing astern"),
    (12, "Power-driven vessel pushing ahead or towing alongside"),
    (13, "Reserved"),
    (14, "AIS-SART, MOB-AIS or EPIRB-AIS active"),
    (15, "Undefined"),
]


def build_dim_vessel_type(spark: SparkSession) -> DataFrame:
    return spark.createDataFrame(_vessel_type_rows(), ["vessel_type_code", "vessel_group", "description"])


def build_dim_nav_status(spark: SparkSession) -> DataFrame:
    return spark.createDataFrame(_NAV_STATUS, ["status_code", "description"])


def build_dim_date(spark: SparkSession, start: str, end: str) -> DataFrame:
    days = spark.sql(
        f"SELECT explode(sequence(to_date('{start}'), to_date('{end}'), interval 1 day)) AS date"
    )
    return days.select(
        F.col("date"),
        F.date_format("date", "yyyyMMdd").cast("int").alias("date_key"),
        F.year("date").alias("year"),
        F.quarter("date").alias("quarter"),
        F.month("date").alias("month"),
        F.date_format("date", "MMMM").alias("month_name"),
        F.weekofyear("date").alias("week_of_year"),
        F.dayofmonth("date").alias("day_of_month"),
        F.dayofweek("date").alias("day_of_week_num"),
        F.date_format("date", "EEEE").alias("day_of_week"),
        F.dayofweek("date").isin(1, 7).alias("is_weekend"),
    )


# ============================================================================
# 4. ZONES: anchorages and port polygons -> dim_zone
# ============================================================================

ZONE_TYPES = ("anchorage", "port", "berth")
PRIORITY = {"berth": 1, "port": 2, "anchorage": 3}
_NAME_CANDIDATES = ("anchorageName", "NAME", "Name", "name", "ANCHORAGE", "Anchorage", "AREA_NAME", "FEATURE")
OUTPUT_COLUMNS = ["zone_id", "zone_name", "zone_type", "port_area", "priority",
                  "source", "centroid_lat", "centroid_lon", "geometry_wkt"]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_") or "unnamed"


def _bbox_polygon(bbox: tuple):
    from shapely.geometry import box
    min_lon, min_lat, max_lon, max_lat = bbox
    return box(min_lon, min_lat, max_lon, max_lat)


def _to_wgs84_valid(gdf):
    import shapely
    if gdf.crs is None:
        raise ValueError("input has no CRS; set one in the file")
    out = gdf.to_crs(4326).copy()
    out["geometry"] = out.geometry.apply(lambda g: shapely.make_valid(g) if g is not None and not g.is_valid else g)
    return out[~out.geometry.is_empty & out.geometry.notna()]


def load_anchorages(path: str, port_areas: Optional[dict] = None) -> pd.DataFrame:
    import geopandas as gpd
    port_areas = port_areas or config.PORT_AREAS
    gdf = _to_wgs84_valid(gpd.read_file(path))
    if "anchorageType" in gdf.columns:
        gdf = gdf[~gdf["anchorageType"].astype(str).str.lower().isin(config.EXCLUDED_ANCHORAGE_TYPES)]
    boxes = {name: _bbox_polygon(b) for name, b in port_areas.items()}
    name_col = next((c for c in _NAME_CANDIDATES if c in gdf.columns), None)

    rows = []
    for position, (_, feature) in enumerate(gdf.iterrows()):
        geom = feature.geometry
        overlaps = {n: geom.intersection(b).area for n, b in boxes.items()}
        port_area, best = max(overlaps.items(), key=lambda kv: kv[1])
        if best <= 0:
            continue
        name = feature[name_col] if name_col and pd.notna(feature[name_col]) else f"anchorage_{position}"
        rows.append(_row(name, "anchorage", port_area, geom, "noaa_anchorage"))
    return pd.DataFrame(rows, columns=OUTPUT_COLUMNS)


def load_port_polygons(path: str) -> pd.DataFrame:
    import geopandas as gpd
    gdf = gpd.read_file(path)
    if "reference" in gdf.columns:
        is_reference = gdf["reference"].map(lambda v: str(v).strip().lower() in {"true", "1", "1.0", "yes"})
        gdf = gdf[~is_reference]
    if gdf.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)
    if gdf.crs is None:
        gdf = gdf.set_crs(4326)
    gdf = _to_wgs84_valid(gdf)
    missing = {"name", "zone_type", "port_area"} - set(gdf.columns)
    if missing:
        raise ValueError(f"{path}: features lack properties {sorted(missing)}")
    bad_type = set(gdf["zone_type"]) - {"port", "berth"}
    if bad_type:
        raise ValueError(f"{path}: zone_type must be 'port' or 'berth', got {sorted(bad_type)}")
    bad_area = set(gdf["port_area"]) - set(config.PORT_AREAS)
    if bad_area:
        raise ValueError(f"{path}: unknown port_area {sorted(bad_area)}; known: {sorted(config.PORT_AREAS)}")
    return pd.DataFrame(
        [_row(r["name"], r["zone_type"], r["port_area"], r.geometry, "manual") for _, r in gdf.iterrows()],
        columns=OUTPUT_COLUMNS,
    )


def _row(name, zone_type, port_area, geom, source) -> dict:
    centroid = geom.centroid
    return {
        "zone_id": f"{port_area}-{zone_type}-{_slug(name)}",
        "zone_name": str(name),
        "zone_type": zone_type,
        "port_area": port_area,
        "priority": PRIORITY[zone_type],
        "source": source,
        "centroid_lat": round(centroid.y, 6),
        "centroid_lon": round(centroid.x, 6),
        "geometry_wkt": geom.wkt,
    }


def build_zones(anchorage_path: str, port_polygons_path: str, require_ports: bool = True) -> pd.DataFrame:
    anchorages = load_anchorages(anchorage_path)
    if os.path.exists(port_polygons_path):
        ports = load_port_polygons(port_polygons_path)
    elif require_ports:
        raise FileNotFoundError(f"{port_polygons_path} not found: draw the port polygons (see zones/README.md)")
    else:
        print(f"WARNING: {port_polygons_path} not found, building anchorages only")
        ports = pd.DataFrame(columns=OUTPUT_COLUMNS)
    zones = pd.concat([anchorages, ports], ignore_index=True)

    zones["zone_id"] = zones["zone_id"] + zones.groupby("zone_id").cumcount().map(lambda n: "" if n == 0 else f"_{n + 1}")

    problems = check_zones(zones)
    if require_ports and problems:
        raise ValueError("zones are incomplete:\n- " + "\n- ".join(problems))
    for p in problems:
        print("WARNING:", p)
    return zones


def check_zones(zones: pd.DataFrame) -> list[str]:
    problems = []
    for area in config.PORT_AREAS:
        types = set(zones.loc[zones["port_area"] == area, "zone_type"])
        if "anchorage" not in types:
            problems.append(f"{area}: no anchorage polygons found (check the bounding box)")
        if not types & {"port", "berth"}:
            problems.append(f"{area}: no port or berth polygon (draw it in zones/port_polygons.geojson)")
    return problems


def plot_zones(zones: pd.DataFrame, out_png: str, points: Optional[pd.DataFrame] = None) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from shapely import wkt

    colours = {"anchorage": "#1f77b4", "port": "#ff7f0e", "berth": "#d62728"}
    areas = list(config.PORT_AREAS)
    fig, axes = plt.subplots(1, len(areas), figsize=(6 * len(areas), 6))
    for ax, area in zip(axes if len(areas) > 1 else [axes], areas):
        for _, z in zones[zones["port_area"] == area].iterrows():
            geom = wkt.loads(z["geometry_wkt"])
            for part in getattr(geom, "geoms", [geom]):
                x, y = part.exterior.xy
                ax.fill(x, y, alpha=0.35, color=colours[z["zone_type"]])
                ax.plot(x, y, color=colours[z["zone_type"]], linewidth=1)
        if points is not None and len(points):
            sub = points[points["port_area"] == area] if "port_area" in points else points
            ax.scatter(sub["lon"], sub["lat"], s=2, color="black", alpha=0.4)
        min_lon, min_lat, max_lon, max_lat = config.PORT_AREAS[area]
        ax.set_xlim(min_lon, max_lon)
        ax.set_ylim(min_lat, max_lat)
        ax.set_title(area)
        ax.set_aspect("equal")
    fig.tight_layout()
    buf = io.BytesIO()  
    fig.savefig(buf, format="png", dpi=120)
    _write_file(out_png, buf.getvalue())
    plt.close(fig)




# ============================================================================
# 5. PORT POLYGONS FROM AIS: where cargo ships and tankers lie moored
# ============================================================================

def derive_port_polygons(
    silver: DataFrame,
    anchorages: pd.DataFrame,
    cell_deg: float = 0.005,
    min_vessels: int = 5,
    close_deg: float = 0.004,
    min_area_cells: float = 1.0,
) -> dict:
    import shapely.geometry
    import shapely.wkt
    from shapely.ops import unary_union

    moored = silver.filter(
        (F.col("status_code") == 5)
        & (F.coalesce(F.col("sog"), F.lit(0.0)) < 0.5)
        & F.col("vessel_type_code").between(70, 89)
    )
    cells = (
        moored.groupBy(
            "port_area",
            F.floor(F.col("lon") / cell_deg).cast("long").alias("gx"),
            F.floor(F.col("lat") / cell_deg).cast("long").alias("gy"),
        )
        .agg(F.countDistinct("mmsi").alias("vessels"))
        .filter(F.col("vessels") >= min_vessels)
        .toPandas()
    )

    features = []
    for area in sorted(cells["port_area"].unique()) if len(cells) else []:
        sub = cells[cells["port_area"] == area]
        boxes = [shapely.geometry.box(gx * cell_deg, gy * cell_deg, (gx + 1) * cell_deg, (gy + 1) * cell_deg)
                 for gx, gy in zip(sub["gx"], sub["gy"])]
        shape = unary_union(boxes).buffer(close_deg, join_style=2).buffer(-close_deg, join_style=2)
        anch = anchorages[anchorages["port_area"] == area]["geometry_wkt"]
        if len(anch):
            shape = shape.difference(unary_union([shapely.wkt.loads(w) for w in anch]))
        parts = list(getattr(shape, "geoms", [shape]))
        parts = [g for g in parts if g.area >= min_area_cells * cell_deg ** 2]
        parts = [g for g in parts if not any( 
            shapely.geometry.box(*b).contains(g.centroid) for b in config.PORT_POLYGON_EXCLUDE)]
        parts.sort(key=lambda g: g.area, reverse=True)
        for i, geom in enumerate(parts, start=1):
            features.append({
                "type": "Feature",
                "properties": {"name": f"{area} port {i}", "zone_type": "port", "port_area": area,
                               "source": "ais_moored"},
                "geometry": shapely.geometry.mapping(geom.simplify(cell_deg / 10)),
            })
    return {"type": "FeatureCollection", "features": features}