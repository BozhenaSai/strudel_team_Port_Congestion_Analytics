"""Shared loading / preparation / plotting helpers for the Role C analysis.

Usage in any script or notebook (run from the repo root or from analysis/):

    from common import load_visits, variant, population, PORT_COLORS
    df = load_visits()                  # prepared analysis dataset, see rules below
    d  = variant(df, "b_no_gaps")       # sensitivity variant
    a  = population(d, "anchored")      # only visits that anchored

Every rule applied to the raw fct_port_visit table is documented where it is applied.
Counts after each rule are stored in ``df.attrs["funnel"]``.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "figures"
TABLE_DIR = ROOT / "tables"

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
PORTS = ["LA_LB", "HOU", "NYNJ"]
YEARS = [2021, 2024]

# All timestamps in the database are UTC. For hour-of-day / day-of-week analysis they must be
# converted to the local time of the port (LA_LB and HOU/NYNJ are in different zones).
PORT_TZ = {"LA_LB": "America/Los_Angeles", "HOU": "America/Chicago", "NYNJ": "America/New_York"}

# One colour per port, identical in every chart (categorical slots 1-3 of the dataviz palette,
# validated for all-pairs colour-blind separation). Years are NOT given colours: they are
# distinguished by fill style (2021 = hatched/outlined, 2024 = solid) so colour always means "port".
PORT_COLORS = {"LA_LB": "#257de0", "HOU": "#f47230", "NYNJ": "#00b894"}
ALL_COLOR = "#666666"  # neutral grey for "all ports pooled"
PORT_LABELS = {"LA_LB": "Los Angeles / Long Beach", "HOU": "Houston (incl. Texas City, Galveston, Freeport)",
               "NYNJ": "New York / New Jersey"}

# Winsorizing level for berth_hours (see load_visits for the justification).
BERTH_CAP_PERCENTILE = 0.99

# Gap-handling sensitivity variants: name -> (label, filter function on the prepared frame).
VARIANTS = {
    "a_all": ("(a) all visits", lambda d: d),
    "b_no_gaps": ("(b) has_gaps = false", lambda d: d[~d["has_gaps"]]),
    "c_gap_le6": ("(c) max_gap_hours <= 6", lambda d: d[d["max_gap_hours"] <= 6]),
}


# ---------------------------------------------------------------------------
# Loading and preparation
# ---------------------------------------------------------------------------
def load_visits(path: Path | None = None, drop_partial: bool = True) -> pd.DataFrame:
    """Load fct_port_visit.parquet and apply the analysis rules.

    Rules (in order):
      1. is_partial = true is excluded. Those visits are cut off at the data edge (visits that start
         on 1 Jan or end on 31 Dec of a loaded year: the true arrival / departure is unknown, so
         wait_hours / berth_hours are truncated).  Set drop_partial=False only to reproduce raw numbers.
      2. vessel_type in (Cargo, Tanker). (The table already only contains these; the filter is kept
         as a guard so the rule stays explicit.)
      3. Calendar year = year of arrival_ts in UTC (not local time), so that no visit lands in 2020/2025.
    Derived columns:
      * arrival_local / berth_local   : tz-aware local time of the port (see PORT_TZ).
        hour_local, dow_local (0 = Monday), month : taken from arrival_local. NOTE: ``month`` is the
        local-time calendar month of arrival; ``year`` stays the UTC year.
      * anchored (bool)               : visit waited at anchor = wait_hours > 0 OR anchorage_zone_id notna.
        (In the data the two definitions coincide exactly; both are used anyway.)
      * berth_hours                   : UNTRIMMED value, unchanged.
      * berth_hours_w                 : berth_hours capped (winsorized) at the BERTH_CAP_PERCENTILE
        (99th) percentile of the prepared dataset, pooled over ports and years.
        Why p99 and why pooled: the notes say a few ships stay at berth for weeks (repairs/lay-up, up to
        53 days; in our export even 120 days). From p99 (~11 days) to the maximum there are ~350 visits
        whose berth time says nothing about cargo operations. p99 caps only 1% of visits, so medians and
        the body of the distribution are untouched, while the mean no longer depends on a handful of
        lay-ups. A single pooled cap (rather than one per port/year) keeps groups comparable.
        Note: wait_hours is NOT winsorized (not asked for; quantiles are robust). Its tail is reported
        separately in the analysis.
    """
    path = path or DATA_DIR / "fct_port_visit.parquet"
    raw = pd.read_parquet(path)
    funnel = [("raw rows", len(raw))]
    df = raw.copy()

    if drop_partial:
        df = df[~df["is_partial"]]
        funnel.append(("after excluding is_partial", len(df)))
    df = df[df["vessel_type"].isin(["Cargo", "Tanker"])]
    funnel.append(("after vessel_type in (Cargo, Tanker)", len(df)))
    df = df.copy()

    df["year"] = df["arrival_ts"].dt.year
    df["anchored"] = (df["wait_hours"] > 0) | df["anchorage_zone_id"].notna()

    # Local time per port (vectorised per port because the zone differs by port).
    # A single column cannot hold several time zones, so *_local is the naive local wall-clock time
    # (the zone of each row is PORT_TZ[port_area]).
    for col, new in [("arrival_ts", "arrival_local"), ("berth_ts", "berth_local")]:
        local = pd.Series(pd.NaT, index=df.index, dtype="datetime64[us]")
        for port, tz in PORT_TZ.items():
            m = df["port_area"] == port
            local[m] = df.loc[m, col].dt.tz_convert(tz).dt.tz_localize(None).astype("datetime64[us]")
        df[new] = local
    df["hour_local"] = df["arrival_local"].dt.hour
    df["dow_local"] = df["arrival_local"].dt.dayofweek
    df["month"] = df["arrival_local"].dt.month

    cap = df["berth_hours"].quantile(BERTH_CAP_PERCENTILE)
    df["berth_hours_w"] = df["berth_hours"].clip(upper=cap)

    df.attrs["funnel"] = funnel
    df.attrs["berth_cap_hours"] = float(cap)
    return df.reset_index(drop=True)


def load_dim_vessel(path: Path | None = None) -> pd.DataFrame:
    """dim_vessel (SCD2). One row per vessel *version*; is_current marks the latest one."""
    return pd.read_parquet(path or DATA_DIR / "dim_vessel.parquet")


def variant(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Gap-handling sensitivity variant: 'a_all', 'b_no_gaps' (has_gaps = false) or 'c_gap_le6'."""
    return VARIANTS[name][1](df)


def population(df: pd.DataFrame, which: str) -> pd.DataFrame:
    """'all' = all visits (wait_hours >= 0, most are 0: ships went straight to berth);
    'anchored' = only visits that waited at anchor (wait_hours > 0 or anchorage_zone_id notna)."""
    if which == "all":
        return df
    if which == "anchored":
        return df[df["anchored"]]
    raise ValueError(which)


# ---------------------------------------------------------------------------
# Plot helpers
# ---------------------------------------------------------------------------
def setup_matplotlib() -> None:
    import matplotlib as mpl

    mpl.use("Agg")
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 150, "savefig.bbox": "tight",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.7, "axes.axisbelow": True,
        "axes.titlesize": 11, "axes.labelsize": 10, "legend.frameon": False, "legend.fontsize": 9,
        "font.size": 10,
    })


def save_fig(fig, name: str) -> Path:
    FIG_DIR.mkdir(exist_ok=True)
    out = FIG_DIR / name
    fig.savefig(out)
    return out


def save_table(df: pd.DataFrame, name: str) -> Path:
    TABLE_DIR.mkdir(exist_ok=True)
    out = TABLE_DIR / name
    df.to_csv(out, index=False)
    return out
