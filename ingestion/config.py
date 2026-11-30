"""Shared configuration for the ingestion layer (role A).

Everything the team has to agree on lives here: table names, port areas,
data-quality thresholds, and the column names of the NOAA files. Other roles
import table names from this file instead of hard-coding them.
"""
from __future__ import annotations

import re

# --- Unity Catalog layout --------------------------------------------------
CATALOG = "ships"
SCHEMA_BRONZE = "bronze"
SCHEMA_SILVER = "silver"
SCHEMA_GOLD = "gold"
VOLUME_RAW = "raw_ais" 


def table(schema: str, name: str, catalog: str = CATALOG) -> str:
    return f"{catalog}.{schema}.{name}"


def raw_volume_path(catalog: str = CATALOG) -> str:
    return f"/Volumes/{catalog}/{SCHEMA_BRONZE}/{VOLUME_RAW}"


# Table names agreed with the team
BRONZE_AIS = "bronze_ais"
SILVER_AIS = "silver_ais"
SILVER_QUARANTINE = "silver_ais_quarantine"
SILVER_DQ_REPORT = "silver_dq_report"
DIM_ZONE = "dim_zone"
DIM_VESSEL_TYPE = "dim_vessel_type"
DIM_NAV_STATUS = "dim_nav_status"
DIM_DATE = "dim_date"

# --- Port areas --------------------------------------------------------------
PORT_AREAS = {
    "LA_LB": (-118.60, 33.30, -117.90, 33.90),   # Los Angeles / Long Beach
    "HOU":   (-95.45, 28.80, -94.40, 29.85),     # Houston / Galveston
    "NYNJ":  (-74.45, 40.20, -73.60, 40.90),     # New York / New Jersey
}

# --- NOAA sources --------------------------------------------------------------
# Daily files, one per day. Both patterns are tried in this order.
#   v2     : https://noaaocm.blob.core.windows.net/ais/csv2/csv2024/ais-2024-01-01.csv.zst
#   legacy : https://coast.noaa.gov/htdata/CMSP/AISDataHandler/2021/AIS_2021_10_01.zip
NOAA_V2_BASE = "https://noaaocm.blob.core.windows.net/ais/csv2"
NOAA_LEGACY_BASE = "https://coast.noaa.gov/htdata/CMSP/AISDataHandler"
ANCHORAGE_URL = "https://marinecadastre.gov/downloads/data/mc/Anchorage.zip"

# --- Data-quality thresholds (silver) ---------------------------------------------
MMSI_REGEX = r"^[2-7][0-9]{8}$"
SOG_RANGE = (0.0, 99.9)
COG_RANGE = (0.0, 359.9)
HEADING_RANGE = (0, 359)
DRAFT_RANGE = (1.0, 24.0)
LENGTH_RANGE = (1.0, 509.0)
WIDTH_RANGE = (1.0, 61.0)

MAX_JUMP_KNOTS = 50.0
MIN_JUMP_NM = 0.5
MIN_JUMP_DT_SECONDS = 30


# --- Column names of the NOAA files -----------------------------------------------
CANONICAL_COLUMNS = [
    "mmsi", "base_date_time", "latitude", "longitude", "sog", "cog", "heading",
    "vessel_name", "imo", "call_sign", "vessel_type", "status", "length",
    "width", "draft", "cargo", "transceiver",
]

_ALIASES = {
    "mmsi": "mmsi",
    "basedatetime": "base_date_time",
    "lat": "latitude", "latitude": "latitude",
    "lon": "longitude", "longitude": "longitude",
    "sog": "sog", "cog": "cog", "heading": "heading",
    "vesselname": "vessel_name",
    "imo": "imo",
    "callsign": "call_sign",
    "vesseltype": "vessel_type",
    "status": "status",
    "length": "length", "width": "width", "draft": "draft",
    "cargo": "cargo",
    "transceiverclass": "transceiver", "transceiver": "transceiver",
}


def canonical_name(raw: str) -> str:
    """Return the canonical column name, or a cleaned snake_case name if unknown."""
    key = re.sub(r"[^a-z0-9]", "", raw.strip().lower())
    if key in _ALIASES:
        return _ALIASES[key]
    return re.sub(r"[^a-z0-9]+", "_", raw.strip().lower()).strip("_")

EXCLUDED_ANCHORAGE_TYPES = {"special", "small craft", "naval", "dead ship", "safety zone", "security zone"}
PORT_POLYGON_EXCLUDE = {
    (-94.75, 28.95, -94.60, 29.15): "offshore lightering area in the Gulf, south-east of Galveston",
    (-74.08, 40.43, -74.02, 40.47): "Naval Weapons Station Earle pier, Sandy Hook Bay",
}