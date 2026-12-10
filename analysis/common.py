"""Shared loading / preparation / plotting helpers for the Role C analysis.

Usage in any script or notebook (run from the repo root or from analysis/):

    from common import load_visits, variant, population, PORT_COLORS
    df = load_visits()                  # prepared analysis dataset, see rules below
    d  = variant(df, "b_no_gaps")       # sensitivity variant
    a  = population(d, "waited")        # only visits that waited (wait_hours > 0)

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

# The table before the reliability fixes (kept by Role B as ships.gold.fct_port_visit_before_review). Used only for the
# before/after comparison (13_before_after.py) and to reproduce the review sample (08-11).
BEFORE_REVIEW_PATH = DATA_DIR / "fct_port_visit_before_review.parquet"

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
         as a guard so the rule stays explicit.) Vessels shorter than 50 m are no longer in the table (Role B removed
         them after the reliability check), so there is no separate small-vessel filter or sensitivity here.
      3. Calendar year = year of arrival_ts in UTC (not local time), so that no visit lands in 2020/2025.
    Derived columns:
      * arrival_local / berth_local   : tz-aware local time of the port (see PORT_TZ).
        hour_local, dow_local (0 = Monday), month : taken from arrival_local. NOTE: ``month`` is the
        local-time calendar month of arrival; ``year`` stays the UTC year.
      * waited (bool)                 : the visit waited before berthing = wait_hours > 0. Since the fix after the
        reliability check a wait can be at an anchorage, at sea outside every zone, or both (column waiting_area);
        anchorage_zone_id is NULL for ships that waited only at sea, so it must NOT be used to mean "waited".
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
    df["waited"] = df["wait_hours"] > 0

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


def load_visits_before_review() -> pd.DataFrame:
    """The OLD table (before the reliability fixes), prepared with the same rules. Only for the before/after comparison
    and for reproducing the review sample (scripts 08-11), which was drawn from and checked against this table.
    ``anchored`` is the old definition (wait_hours > 0 or anchorage_zone_id notna; identical on the old table)."""
    d = load_visits(BEFORE_REVIEW_PATH)
    d["anchored"] = d["waited"] | d["anchorage_zone_id"].notna()
    return d


def reliability_sentence() -> str:
    """THE one reliability sentence used in the report, the results files, the README and the slides (numbers from
    tables/manual_check_summary.csv, written by 10_manual_check_compile.py). It states the check on the OLD table and what happened since."""
    s = pd.read_csv(TABLE_DIR / "manual_check_summary.csv")
    f = s[(s["scope"] == "ALL") & s["basis"].str.startswith("final")].iloc[0]
    return (f"Reliability check: {int(f['n'])} visits sampled from the earlier version of the visit table were reviewed on maps with automatic checks "
            f"(AI-assisted review, not confirmed by a human): {int(f['correct'])} correct, {int(f['roughly_correct'])} roughly correct and {int(f['error'])} errors in that version "
            "(the sample over-represents rare visit types, so the shares describe these 30 visits only); the check led Role B to count waiting at sea and to remove vessels "
            "under 50 m, so all numbers here come from the rebuilt table, in which split calls (flagged, not merged) and the comparability of draft between the years remain open.")


def load_dim_vessel(path: Path | None = None) -> pd.DataFrame:
    """dim_vessel (SCD2). One row per vessel *version*; is_current marks the latest one."""
    return pd.read_parquet(path or DATA_DIR / "dim_vessel.parquet")


def variant(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Gap-handling sensitivity variant: 'a_all', 'b_no_gaps' (has_gaps = false) or 'c_gap_le6'."""
    return VARIANTS[name][1](df)


def population(df: pd.DataFrame, which: str) -> pd.DataFrame:
    """'all' = all visits (wait_hours >= 0; 0 = went straight to berth);
    'waited' = only visits that waited (wait_hours > 0: at an anchorage, at sea outside the zones, or both)."""
    if which == "all":
        return df
    if which == "waited":
        return df[df["waited"]]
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


# ---------------------------------------------------------------------------
# Statistics helpers (Q2 / Q3)
# ---------------------------------------------------------------------------
SEED = 20241210          # fixed seed for every bootstrap / random sample
N_BOOT = 2000            # bootstrap resamples
MIN_WAITED = 30          # months / groups with fewer visits that waited are flagged and not interpreted

# statistic name -> function of a 2-D array (rows = bootstrap resamples), applied along axis 1
BOOT_STATS = {
    "median": lambda a: np.median(a, axis=1),
    "p90": lambda a: np.quantile(a, 0.9, axis=1),
    "share_gt24h": lambda a: (a > 24).mean(axis=1),
    "share_waited": lambda a: (a > 0).mean(axis=1),
    "mean": lambda a: a.mean(axis=1),
}


def _resample_stat(x: np.ndarray, stat: str, rng: np.random.Generator, n_boot: int = N_BOOT, chunk: int = 200) -> np.ndarray:
    """Statistic of n_boot resamples (with replacement) of x. Resamples are over VISITS (iid), so the intervals
    ignore the correlation between visits that are close in time and are therefore somewhat too narrow."""
    x = np.asarray(x, dtype=float)
    out = []
    for i in range(0, n_boot, chunk):
        idx = rng.integers(0, len(x), size=(min(chunk, n_boot - i), len(x)))
        out.append(BOOT_STATS[stat](x[idx]))
    return np.concatenate(out)


def boot_ci(x, stat: str = "median", seed: int = SEED, n_boot: int = N_BOOT) -> tuple[float, float]:
    """Percentile bootstrap 95% CI of ``stat`` for one sample (nan, nan if empty)."""
    x = np.asarray(x, dtype=float)
    if len(x) == 0:
        return (np.nan, np.nan)
    b = _resample_stat(x, stat, np.random.default_rng(seed), n_boot)
    return tuple(np.quantile(b, [0.025, 0.975]))


def boot_diff_ci(x_new, x_old, stat: str = "median", seed: int = SEED, n_boot: int = N_BOOT) -> tuple[float, float]:
    """95% CI of stat(x_new) - stat(x_old): independent bootstrap of both samples (new = 2024, old = 2021)."""
    if len(x_new) == 0 or len(x_old) == 0:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    d = _resample_stat(x_new, stat, rng, n_boot) - _resample_stat(x_old, stat, rng, n_boot)
    return tuple(np.quantile(d, [0.025, 0.975]))


def stat_value(x, stat: str) -> float:
    x = np.asarray(x, dtype=float)
    return float(BOOT_STATS[stat](x[None, :])[0]) if len(x) else np.nan


def mannwhitney(x, y) -> dict:
    """Two-sided Mann-Whitney U of x vs y with the rank-biserial correlation r = 2U/(n1 n2) - 1
    (r > 0: values of x tend to be larger than values of y; |r| < 0.1 negligible, 0.1-0.3 small, 0.3-0.5 medium, > 0.5 large)."""
    from scipy.stats import mannwhitneyu
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 2 or len(y) < 2:
        return dict(U=np.nan, p=np.nan, r_rb=np.nan)
    u, p = mannwhitneyu(x, y, alternative="two-sided")
    return dict(U=float(u), p=float(p), r_rb=float(2 * u / (len(x) * len(y)) - 1))


def hodges_lehmann(x_new, y_old, n_pairs: int = 1_000_000, seed: int = SEED) -> float:
    """Hodges-Lehmann shift = median of all pairwise differences x_new_i - y_old_j. For large samples the full
    set of pairs is too big, so n_pairs random pairs are drawn (fixed seed): an approximation."""
    x, y = np.asarray(x_new, float), np.asarray(y_old, float)
    if len(x) == 0 or len(y) == 0:
        return np.nan
    rng = np.random.default_rng(seed)
    return float(np.median(x[rng.integers(0, len(x), n_pairs)] - y[rng.integers(0, len(y), n_pairs)]))


def holm(pvals) -> np.ndarray:
    """Holm-Bonferroni adjusted p-values (same order as the input; nan stays nan)."""
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    pv = p[ok]
    order = np.argsort(pv)
    m = len(pv)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * pv[i])
        adj[i] = min(1.0, run)
    out[ok] = adj
    return out


def write_section(name: str, text: str, path: Path | None = None) -> None:
    """Insert or replace a named section in results_Q2_Q3.md (idempotent: re-running a task script rewrites its own section)."""
    path = path or ROOT / "results_Q2_Q3.md"
    begin, end = f"<!-- BEGIN {name} -->", f"<!-- END {name} -->"
    block = f"{begin}\n{text.rstrip()}\n{end}\n"
    doc = path.read_text() if path.exists() else "# Q2 and Q3 - what waiting time is associated with, and 2021 vs 2024 (same months)\n\n"
    if begin in doc:
        a, b = doc.index(begin), doc.index(end) + len(end) + 1
        doc = doc[:a] + block + doc[b:]
    else:
        doc = doc.rstrip("\n") + "\n\n" + block
    path.write_text(doc)
