"""Second look at the 10 most doubtful visits: raw facts computed directly from the cached points (silver_ais_zoned) and
fct_port_visit, independently of the checks in 09_manual_check_review.py. Prints one block per visit.
Verdicts are not computed here; they are in tables/manual_check_second_review.csv."""
import sys
import numpy as np
import pandas as pd
from common import DATA_DIR, TABLE_DIR

IDS = [l.strip() for l in open(TABLE_DIR / "second_review_ids.txt") if l.strip()]
fct = pd.read_parquet(DATA_DIR / "fct_port_visit_before_review.parquet")  # the reviewed visits belong to the table before the fixes
for c in ["arrival_ts", "berth_ts", "departure_ts"]:
    fct[c] = pd.to_datetime(fct[c], utc=True)
dv = pd.read_parquet(DATA_DIR / "dim_vessel.parquet") if (DATA_DIR / "dim_vessel.parquet").exists() else None
H = lambda td: td.total_seconds() / 3600


def dwell(p, mask):
    """hours represented by the points in mask (each point counts until the next point, at most 30 min)"""
    dt = p.event_ts.shift(-1).sub(p.event_ts).dt.total_seconds().div(3600).clip(upper=0.5).fillna(0)
    return float(dt[mask].sum())


for vid in IDS:
    v = fct[fct.visit_id == vid].iloc[0]
    p = pd.read_parquet(DATA_DIR / "manual_check_points" / f"{vid}.parquet")
    p["event_ts"] = pd.to_datetime(p.event_ts, utc=True)
    p = p.sort_values("event_ts").reset_index(drop=True)
    slow = p.sog <= 1.0
    anch = p.zone_type.eq("anchorage")
    inzone_port = p.zone_type.isin(["port", "berth"])
    print("=" * 100)
    print(vid, v.vessel_type if "vessel_type" in v else "", "length", getattr(v, "length", None))
    print(" fct row:", {k: (str(v[k]) if k in v else None) for k in ["arrival_ts", "berth_ts", "departure_ts", "wait_hours", "berth_hours", "has_gaps", "max_gap_hours", "anchorage_zone_id", "berth_zone_id", "n_anchor_stops", "n_berth_stops", "is_partial"]})
    a, b, d = v.arrival_ts, v.berth_ts, v.departure_ts
    W = (p.event_ts >= a) & (p.event_ts < b)
    # (1) wait vs time slow inside an anchor zone
    wait_h = H(b - a)
    print(f" (1) wait_hours={wait_h:.1f}: slow in anchor zone {dwell(p, W & slow & anch):.1f} h | slow in port zone {dwell(p, W & slow & inzone_port):.1f} h | slow outside zones {dwell(p, W & slow & p.zone_id.isna()):.1f} h | moving(>1kn) {dwell(p, W & ~slow):.1f} h | points in wait {int(W.sum())}")
    pre = (p.event_ts >= a - pd.Timedelta(hours=12)) & (p.event_ts < a)
    print(f"     12 h BEFORE arrival: slow outside zones {dwell(p, pre & slow & p.zone_id.isna()):.1f} h, slow in anchor zone {dwell(p, pre & slow & anch):.1f} h, slow in port zone {dwell(p, pre & slow & inzone_port):.1f} h, moving {dwell(p, pre & ~slow):.1f} h")
    # (2) berth_ts and departure_ts vs speed drop / zone exit
    def around(t, lab):
        w = p[(p.event_ts >= t - pd.Timedelta(hours=1)) & (p.event_ts <= t + pd.Timedelta(hours=1))]
        near = p.iloc[(p.event_ts - t).abs().argsort()[:1]]
        print(f"     {lab}: nearest point {H((near.event_ts.iloc[0]-t)):+.2f} h, sog there {near.sog.iloc[0]:.1f} kn, zone {near.zone_id.iloc[0]}; +-1 h sog median {w.sog.median():.1f}, max {w.sog.max():.1f}, n={len(w)}")
    print(" (2)")
    around(b, "berth_ts    ")
    # first time ship is slow in a port zone, continuous to berth_ts
    sp = p[(p.event_ts <= b + pd.Timedelta(hours=1)) & slow & inzone_port]
    if len(sp):
        # first slow point of the final run of slow points in port zone before/after berth_ts
        run = p[(p.event_ts >= b - pd.Timedelta(hours=6)) & (p.event_ts <= b + pd.Timedelta(hours=3))]
        first_slow_port = run[(run.sog <= 1.0) & run.zone_type.isin(["port", "berth"])]
        if len(first_slow_port):
            print(f"     first slow point in a port zone in [berth-6h, berth+3h]: {H(first_slow_port.event_ts.iloc[0]-b):+.2f} h relative to berth_ts")
        else:
            print("     NO slow point in a port zone in [berth-6h, berth+3h]")
    else:
        print("     no slow point in a port zone up to berth_ts+1h")
    around(d, "departure_ts")
    last = p[(p.event_ts >= d - pd.Timedelta(hours=3)) & (p.event_ts <= d + pd.Timedelta(hours=3))]
    lp = last[(last.sog <= 1.0) & last.zone_type.isin(["port", "berth"])]
    if len(lp): print(f"     last slow point in a port zone in [dep-3h, dep+3h]: {H(lp.event_ts.iloc[-1]-d):+.2f} h relative to departure_ts")
    lz = last[last.zone_type.isin(["port", "berth"])]
    if len(lz): print(f"     last point in a port zone in [dep-3h, dep+3h]: {H(lz.event_ts.iloc[-1]-d):+.2f} h relative to departure_ts")
    B = (p.event_ts >= b) & (p.event_ts < d)
    print(f"     berth interval {H(d-b):.1f} h: slow in port zone {dwell(p, B & slow & inzone_port):.1f} h, slow in anchor zone {dwell(p, B & slow & anch):.1f} h, slow outside {dwell(p, B & slow & p.zone_id.isna()):.1f} h, moving {dwell(p, B & ~slow):.1f} h")
    post = (p.event_ts >= d) & (p.event_ts < d + pd.Timedelta(hours=12))
    print(f"     12 h AFTER departure: slow in anchor zone {dwell(p, post & slow & anch):.1f} h, slow in port zone {dwell(p, post & slow & inzone_port):.1f} h, slow outside {dwell(p, post & slow & p.zone_id.isna()):.1f} h, moving {dwell(p, post & ~slow):.1f} h")
    # (4) neighbouring visits of the same vessel (all, incl. partial)
    same = fct[(fct.mmsi == v.mmsi) & (fct.visit_id != vid)].sort_values("arrival_ts")
    prev = same[same.departure_ts <= a].tail(1)
    nxt = same[same.arrival_ts >= d].head(1)
    for lab, r in [("previous", prev), ("next", nxt)]:
        if len(r):
            r = r.iloc[0]
            gap = H(a - r.departure_ts) if lab == "previous" else H(r.arrival_ts - d)
            print(f" (4) {lab} visit {r.visit_id} ({r.port_area}), gap {gap:.1f} h, its wait {r.wait_hours:.1f} h, berth {r.berth_hours:.1f} h, anchored={pd.notna(r.anchorage_zone_id)}")
        else:
            print(f" (4) no {lab} visit of this vessel in the table")
    # position summary: largest displacement between consecutive points inside visit
    ins = p[(p.event_ts >= a) & (p.event_ts <= d)]
    if len(ins) > 1:
        print(f" (3) points in visit {len(ins)}, largest silence {ins.event_ts.diff().max().total_seconds()/3600:.1f} h, lat range {ins.lat.min():.3f}..{ins.lat.max():.3f}, lon range {ins.lon.min():.3f}..{ins.lon.max():.3f}")
    # dim_vessel history
    if dv is not None:
        m = dv[dv.mmsi == v.mmsi]
        if len(m):
            print(" (3) dim_vessel rows:", m[[c for c in ["vessel_name", "vessel_type", "length", "width", "imo", "valid_from", "valid_to"] if c in m.columns]].drop_duplicates().head(4).to_dict("records"))
