"""Reliability check of 30 sampled visits (10 per port): maps and automatic checks.

What it does
  1. selects 10 visits per port from tables/manual_check_sample.csv (the first 30 rows are only HOU and LA_LB, so the
     selection is made per port: round-robin over the strata anchored/not x has_gaps/no gaps, then earliest arrival);
  2. SELECTs the vessel's points from ships.silver.silver_ais_zoned (mmsi + port_area + event_date filter, window arrival-12 h ..
     departure+12 h) and the zones from ships.gold.dim_zone. SELECT only. Credentials come from environment variables only.
     Points are cached in analysis/data/manual_check_points/ (gitignored) so that re-runs need no database access;
  3. computes automatic checks (see check_visit) and an automatic provisional verdict;
  4. draws one image per visit into figures/manual_check/ (map with zones + speed/zone timeline).
The verdicts after looking at the images are compiled by 10_manual_check_compile.py.
Usage: python analysis/09_manual_check_review.py [--no-fetch]
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from shapely import wkt

from common import BEFORE_REVIEW_PATH, DATA_DIR, FIG_DIR, TABLE_DIR, PORTS, load_visits_before_review, save_table, setup_matplotlib

setup_matplotlib()
PTS_DIR = DATA_DIR / "manual_check_points"
IMG_DIR = FIG_DIR / "manual_check"
STOP_SOG = 1.0  # kn, same as visits/visit_sql.py stop_sog_kn
PAD_H = 12      # hours of track before arrival / after departure


# ---------------------------------------------------------------------------
# 1. Selection
# ---------------------------------------------------------------------------
def select_visits() -> pd.DataFrame:
    s = pd.read_csv(TABLE_DIR / "manual_check_sample.csv")
    full = load_visits_before_review().set_index("visit_id")  # the reviewed visit_ids belong to the table before the fixes
    s = s.join(full[["mmsi", "vessel_name", "vessel_type", "anchored", "n_anchor_stops", "n_berth_stops", "max_gap_hours", "berth_zone_id", "year", "length"]], on="visit_id")
    for c in ["arrival_ts", "berth_ts", "departure_ts"]:
        s[c] = pd.to_datetime(s[c].str.replace(" UTC", ""), utc=True)
    s["stratum"] = np.where(s.anchored, "anchored", "not anchored") + " / " + np.where(s.has_gaps, "has_gaps", "no gaps")
    picks = []
    for port in PORTS:
        g = s[s.port_area == port].sort_values("arrival_ts").copy()
        g["rank_in_stratum"] = g.groupby("stratum").cumcount()
        picks.append(g.sort_values(["rank_in_stratum", "arrival_ts"]).head(10))  # round-robin across strata
    return pd.concat(picks).sort_values(["port_area", "arrival_ts"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 2. Database access (SELECT only)
# ---------------------------------------------------------------------------
def fetch(sel: pd.DataFrame) -> None:
    from databricks import sql
    PTS_DIR.mkdir(parents=True, exist_ok=True)
    with sql.connect(server_hostname=os.environ["DATABRICKS_HOST"], http_path=os.environ["DATABRICKS_HTTP_PATH"],
                     access_token=os.environ["DATABRICKS_TOKEN"]) as conn, conn.cursor() as cur:
        cur.execute("SELECT zone_id, zone_type, zone_name, port_area, geometry_wkt FROM ships.gold.dim_zone")
        cur.fetchall_arrow().to_pandas().to_parquet(DATA_DIR / "dim_zone.parquet", index=False)
        for v in sel.itertuples():
            f = PTS_DIR / f"{v.visit_id}.parquet"
            if f.exists():
                continue
            assert v.mmsi.isdigit() and v.port_area in PORTS  # values come from our own table; guard anyway
            t0, t1 = v.arrival_ts - pd.Timedelta(hours=PAD_H), v.departure_ts + pd.Timedelta(hours=PAD_H)
            q = f"""SELECT event_ts, lat, lon, sog, zone_id, zone_type FROM ships.silver.silver_ais_zoned
                    WHERE mmsi = '{v.mmsi}' AND port_area = '{v.port_area}'
                      AND event_date BETWEEN DATE'{t0:%Y-%m-%d}' AND DATE'{t1:%Y-%m-%d}'
                      AND event_ts BETWEEN TIMESTAMP'{t0:%Y-%m-%d %H:%M:%S}+00:00' AND TIMESTAMP'{t1:%Y-%m-%d %H:%M:%S}+00:00'
                    ORDER BY event_ts"""
            cur.execute(q)
            cur.fetchall_arrow().to_pandas().to_parquet(f, index=False)
            print("fetched", v.visit_id)


def load_points(visit_id: str) -> pd.DataFrame:
    p = pd.read_parquet(PTS_DIR / f"{visit_id}.parquet")
    p["event_ts"] = pd.to_datetime(p["event_ts"], utc=True)  # naive values are UTC (silver event_ts is UTC)
    p["state"] = np.select([(p.zone_type == "anchorage") & (p.sog <= STOP_SOG), p.zone_type.isin(["port", "berth"]) & (p.sog <= STOP_SOG),
                            p.zone_id.isna() & (p.sog <= STOP_SOG)], ["anchor", "berth", "slow_outside"], "move")
    return p.sort_values("event_ts").reset_index(drop=True)


# ---------------------------------------------------------------------------
# 3. Automatic checks and provisional verdict
# ---------------------------------------------------------------------------
ALL_VISITS = pd.read_parquet(BEFORE_REVIEW_PATH, columns=["visit_id", "mmsi", "port_area", "arrival_ts", "departure_ts", "is_partial"])


def hours(td) -> float:
    return td.total_seconds() / 3600


def check_visit(v, p: pd.DataFrame) -> dict:
    """Automatic checks of one visit against its points. Thresholds are mine (conservative) and are listed in the notes."""
    r = {"n_points_window": len(p)}
    inside = p[(p.event_ts >= v.arrival_ts) & (p.event_ts <= v.departure_ts)]
    r["n_points_visit"] = len(inside)
    r["points_per_hour"] = len(inside) / max(hours(v.departure_ts - v.arrival_ts), 1e-6)
    r["first_point_offset_h"] = hours((p.event_ts - v.arrival_ts).abs().min()) if len(p) else np.nan
    # waiting interval [arrival, berth)
    w = p[(p.event_ts >= v.arrival_ts) & (p.event_ts < v.berth_ts)]
    r["wait_n_points"] = len(w)
    r["wait_share_anchor_state"] = (w.state == "anchor").mean() if len(w) else np.nan
    r["wait_median_sog"] = w.sog.median() if len(w) else np.nan
    # berth interval [berth, departure]
    b = p[(p.event_ts >= v.berth_ts) & (p.event_ts <= v.departure_ts)]
    r["berth_n_points"] = len(b)
    r["berth_share_berth_state"] = (b.state == "berth").mean() if len(b) else np.nan
    r["berth_share_in_port_zone"] = b.zone_type.isin(["port", "berth"]).mean() if len(b) else np.nan
    r["berth_median_sog"] = b.sog.median() if len(b) else np.nan
    r["berth_share_fast_gt3kn"] = (b.sog > 3).mean() if len(b) else np.nan
    # largest silence between consecutive points inside the visit
    dt = inside.event_ts.diff().dt.total_seconds().div(3600)
    r["largest_gap_h"] = dt.max() if len(dt) > 1 else np.nan
    # slow points OUTSIDE all zones in the PAD_H hours before arrival (a possible missed wait, e.g. an offshore queue)
    pre = p[(p.event_ts < v.arrival_ts) & (p.event_ts >= v.arrival_ts - pd.Timedelta(hours=PAD_H))]
    slow_out = pre[pre.state == "slow_outside"]
    med_dt = max(p.event_ts.diff().dt.total_seconds().median() / 3600, 1 / 60) if len(p) > 2 else 0.05
    r["pre_slow_outside_h"] = len(slow_out) * med_dt
    r["pre_anchor_state_h"] = (pre.state == "anchor").sum() * med_dt
    # after departure: is the ship still stationary in a zone? (departure too early / visit cut)
    post = p[(p.event_ts > v.departure_ts) & (p.event_ts <= v.departure_ts + pd.Timedelta(hours=3))]
    r["post_share_stationary"] = (post.state.isin(["anchor", "berth"])).mean() if len(post) else np.nan
    # neighbouring visits of the same vessel within 24 h (possible split or double count)
    o = ALL_VISITS[(ALL_VISITS.mmsi == v.mmsi) & (ALL_VISITS.visit_id != v.visit_id)]
    prev = o[o.departure_ts <= v.arrival_ts].sort_values("departure_ts").tail(1)
    nxt = o[o.arrival_ts >= v.departure_ts].sort_values("arrival_ts").head(1)
    r["prev_visit_gap_h"] = hours(v.arrival_ts - prev.departure_ts.iloc[0]) if len(prev) else np.nan
    r["prev_visit_id"] = prev.visit_id.iloc[0] if len(prev) and r["prev_visit_gap_h"] < 24 else ""
    r["next_visit_gap_h"] = hours(nxt.arrival_ts.iloc[0] - v.departure_ts) if len(nxt) else np.nan
    r["next_visit_id"] = nxt.visit_id.iloc[0] if len(nxt) and r["next_visit_gap_h"] < 24 else ""
    return r


def auto_verdict(v, r: dict) -> tuple[str, str]:
    major, minor = [], []
    if r["n_points_visit"] < 10:
        minor.append("fewer than 10 points in the visit (hard to verify)")
    if v.anchored and r["wait_n_points"] >= 5 and r["wait_share_anchor_state"] < 0.5:
        major.append(f"only {r['wait_share_anchor_state']*100:.0f}% of the points in the waiting interval are slow in an anchorage")
    elif v.anchored and r["wait_n_points"] >= 5 and r["wait_share_anchor_state"] < 0.8:
        minor.append(f"{r['wait_share_anchor_state']*100:.0f}% of the waiting interval is slow in an anchorage")
    if r["berth_n_points"] >= 5 and r["berth_share_berth_state"] < 0.5:
        major.append(f"only {r['berth_share_berth_state']*100:.0f}% of the points in the berth interval are slow in a port zone")
    elif r["berth_n_points"] >= 5 and r["berth_share_berth_state"] < 0.8:
        minor.append(f"{r['berth_share_berth_state']*100:.0f}% of the berth interval is slow in a port zone")
    if r["pre_slow_outside_h"] >= 6:
        major.append(f"{r['pre_slow_outside_h']:.0f} h of slow points outside all zones just before arrival (possible missed wait)")
    elif r["pre_slow_outside_h"] >= 2:
        minor.append(f"{r['pre_slow_outside_h']:.1f} h of slow points outside zones before arrival")
    if r["pre_anchor_state_h"] >= 2 and not v.anchored:
        minor.append(f"{r['pre_anchor_state_h']:.1f} h slow in an anchorage before arrival, but wait = 0")
    for k, name in [("prev_visit_gap_h", "previous"), ("next_visit_gap_h", "next")]:
        g = r[k]
        if pd.notna(g) and g < 6:
            major.append(f"{name} visit of the same vessel only {g:.1f} h away (possible split visit)")
        elif pd.notna(g) and g < 24:
            minor.append(f"{name} visit of the same vessel {g:.1f} h away")
    if pd.notna(r["largest_gap_h"]) and r["largest_gap_h"] > 3:
        minor.append(f"silence of {r['largest_gap_h']:.1f} h inside the visit")
    if r["first_point_offset_h"] > 1:
        minor.append(f"nearest point to arrival_ts is {r['first_point_offset_h']:.1f} h away")
    if pd.notna(r["post_share_stationary"]) and r["post_share_stationary"] > 0.7:
        minor.append("ship still stationary in a zone 3 h after departure_ts")
    verdict = "error" if major else "roughly_correct" if minor else "correct"
    return verdict, "; ".join(major + minor)


# ---------------------------------------------------------------------------
# 4. Image
# ---------------------------------------------------------------------------
STATE_STYLE = {"anchor": ("#e8a33d", "slow in anchorage (waiting)"), "berth": ("#3a9a5b", "slow in port zone (berth)"),
               "move": ("#2f6fdf", "moving"), "slow_outside": ("#c2185b", "slow outside all zones")}
ZONE_FILL = {"anchorage": "#e8a33d", "port": "#3a9a5b", "berth": "#3a9a5b"}


def draw(v, p: pd.DataFrame, zones: pd.DataFrame, r: dict, verdict: str, out: Path) -> None:
    fig = plt.figure(figsize=(14, 6.2))
    ax = fig.add_axes([0.04, 0.08, 0.40, 0.80])
    ax2 = fig.add_axes([0.52, 0.34, 0.45, 0.54])
    ax3 = fig.add_axes([0.52, 0.08, 0.45, 0.08], sharex=ax2)
    lat0 = p.lat.mean()
    pad = 0.04
    x0, x1, y0, y1 = p.lon.min() - pad, p.lon.max() + pad, p.lat.min() - pad, p.lat.max() + pad
    for z in zones[zones.port_area == v.port_area].itertuples():
        g = wkt.loads(z.geometry_wkt)
        gx0, gy0, gx1, gy1 = g.bounds
        if gx1 < x0 or gx0 > x1 or gy1 < y0 or gy0 > y1:
            continue
        hl = z.zone_id in (v.anchorage_zone_id, v.berth_zone_id)
        for poly in (g.geoms if hasattr(g, "geoms") else [g]):
            xs, ys = poly.exterior.xy
            ax.fill(xs, ys, color=ZONE_FILL.get(z.zone_type, "#888"), alpha=0.28 if hl else 0.10, lw=0)
            ax.plot(xs, ys, color=ZONE_FILL.get(z.zone_type, "#888"), lw=1.8 if hl else 0.7)
        c = g.representative_point()
        if x0 <= c.x <= x1 and y0 <= c.y <= y1:
            ax.text(c.x, c.y, z.zone_id.replace(f"{v.port_area}-", ""), fontsize=6, color="#555555", ha="center")
    ax.plot(p.lon, p.lat, color="#999999", lw=0.6, zorder=2)
    for st, (c, lab) in STATE_STYLE.items():
        q = p[p.state == st]
        ax.scatter(q.lon, q.lat, s=7, color=c, zorder=3, label=lab)
    def near(t):
        return p.iloc[(p.event_ts - t).abs().argmin()]
    for t, mk, lab in [(v.arrival_ts, "^", "arrival_ts"), (v.berth_ts, "s", "berth_ts"), (v.departure_ts, "X", "departure_ts")]:
        pt = near(t)
        ax.scatter([pt.lon], [pt.lat], marker=mk, s=90, color="black", zorder=5, label=lab)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    ax.set_aspect(1 / np.cos(np.radians(lat0)))
    ax.set_xlabel("longitude"); ax.set_ylabel("latitude")
    ax.legend(fontsize=7, loc="best", framealpha=0.9)
    # timeline: speed
    for st, (c, _) in STATE_STYLE.items():
        q = p[p.state == st]
        ax2.scatter(q.event_ts, q.sog, s=6, color=c, zorder=3)
    ax2.axhline(STOP_SOG, color="#444444", lw=0.8, ls=":")
    ax2.axvspan(v.arrival_ts, v.berth_ts, color="#e8a33d", alpha=0.15, lw=0)
    ax2.axvspan(v.berth_ts, v.departure_ts, color="#3a9a5b", alpha=0.15, lw=0)
    for t in (v.arrival_ts, v.berth_ts, v.departure_ts):
        ax2.axvline(t, color="black", lw=1)
    ax2.set_ylabel("speed over ground (kn)")
    ax2.set_ylim(-0.5, max(8, min(p.sog.quantile(0.99), 25)))
    plt.setp(ax2.get_xticklabels(), visible=False)
    # timeline: zone strip
    zc = p.zone_type.map(ZONE_FILL).fillna("#ffffff")
    ax3.scatter(p.event_ts, np.zeros(len(p)), c=zc, marker="|", s=250, linewidths=1.5)
    for t in (v.arrival_ts, v.berth_ts, v.departure_ts):
        ax3.axvline(t, color="black", lw=1)
    ax3.set_yticks([]); ax3.set_ylabel("zone", rotation=0, labelpad=18, fontsize=8)
    ax3.set_xlabel("time (UTC); shaded: orange = wait [arrival, berth], green = berth [berth, departure]")
    ax3.tick_params(axis="x", labelsize=8)
    for a in (ax2, ax3):
        a.grid(False)
    title = (f"{v.visit_id}   {v.port_area}   {v.vessel_type}   {v.vessel_name}   length {v.length:.0f} m\n"
             f"wait {v.wait_hours:.1f} h, berth {v.berth_hours:.1f} h, has_gaps={v.has_gaps} (max gap {v.max_gap_hours:.1f} h), "
             f"anchor stops {v.n_anchor_stops}, berth stops {v.n_berth_stops}   |   automatic verdict: {verdict}")
    fig.suptitle(title, fontsize=9.5, y=0.985)
    fig.savefig(out, dpi=85)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 5. Run
# ---------------------------------------------------------------------------
def main() -> None:
    sel = select_visits()
    if "--no-fetch" not in sys.argv:
        fetch(sel)
    zones = pd.read_parquet(DATA_DIR / "dim_zone.parquet")
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for v in sel.itertuples():
        p = load_points(v.visit_id)
        r = check_visit(v, p)
        verdict, issues = auto_verdict(v, r)
        img = IMG_DIR / f"{v.visit_id}.png"
        draw(v, p, zones, r, verdict, img)
        rows.append({**v._asdict(), **r, "auto_verdict": verdict, "auto_issues": issues, "image": f"figures/manual_check/{img.name}"})
    res = pd.DataFrame(rows).drop(columns=["Index"])
    for c in ["arrival_ts", "berth_ts", "departure_ts"]:
        res[c] = res[c].dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    save_table(res.round(3), "manual_check_auto_checks.csv")
    pd.set_option("display.width", 250, "display.max_columns", 60, "display.max_colwidth", 120)
    print(res[["visit_id", "stratum", "wait_hours", "berth_hours", "n_points_visit", "wait_share_anchor_state", "berth_share_berth_state",
               "pre_slow_outside_h", "prev_visit_gap_h", "next_visit_gap_h", "largest_gap_h", "auto_verdict", "auto_issues"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
