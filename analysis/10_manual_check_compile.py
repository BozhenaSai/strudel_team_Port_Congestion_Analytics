"""Compile the reliability check of visits into result tables and a section of results_Q2_Q3.md.

Inputs : tables/manual_check_auto_checks.csv     (09_manual_check_review.py: automatic checks, automatic verdict)
         tables/manual_check_initial_review.csv  (verdict and note per visit after looking at each map, 30 visits)
         tables/manual_check_second_review.csv   (second look at the 10 most doubtful visits with explicit thresholds,
                                                  facts from 11_second_review_facts.py)
Outputs: tables/manual_check_results.csv, manual_check_summary.csv, errors_for_role_B.csv (only if it does not exist yet: Role B has
         added role_B_status to it, so it is never overwritten), q1_small_vessel_sensitivity.csv (OLD table, superseded);
         section "visit_review" in results_Q2_Q3.md

The reviewed visits belong to the table BEFORE the reliability fixes (fct_port_visit_before_review); everything here is computed on that
table (common.load_visits_before_review). What happened to them in the rebuilt table is in 13_before_after.py.

Final verdict = verdict of the second look where it exists (10 visits), otherwise the initial verdict.
"""
import numpy as np
import pandas as pd

from common import DATA_DIR, TABLE_DIR, load_visits_before_review, reliability_sentence, save_table, write_section
from importlib import import_module

rv = import_module("09_manual_check_review")  # load_points() and the state definition

# the 10 most doubtful visits (all initial errors, then the least certain ones) got a second look
RECHECK = [l.strip() for l in open(TABLE_DIR / "second_review_ids.txt") if l.strip()]
ACTION = {
    "missed_wait_outside_zones": "Ship is stationary at sea outside every zone before berthing, so wait_hours = 0 / too small. Check whether dim_zone covers the real waiting areas (NYNJ offshore of the harbour entrance); consider counting slow stops outside zones as waiting.",
    "small_harbour_vessel": "Length < 50 m 'Cargo/Tanker' (harbour craft, bunker barges) creates fake visits. Decide on a minimum length or exclude them in fct_port_visit.",
    "wait_includes_non_waiting_time_and_split_call": "wait_hours mixes an anchor stop, a trip and a berth shift; the previous visit ended < 2 h earlier. Consider a column with the time actually stationary in the anchorage and a rule for berth shifts via an anchorage.",
    "wait_includes_non_waiting_time": "wait_hours contains a trip/berth shift. Consider a column with the time actually stationary in the anchorage.",
    "wait_includes_transit": "wait_hours = berth_ts - arrival_ts includes the transit from the anchorage to the berth (2-6 h in the sampled HOU visits). Consider an extra column anchor_hours (time slow in the anchorage) and say so in ALGORITHM.md.",
    "neighbour_visit_regrouping": "Anchor stop right after a berth stop starts a new visit (rule in ALGORITHM.md section 3); here the neighbouring visit of the same ship is < 6 h away. Check whether such pairs should be one call.",
}
LABELS = ["correct", "roughly_correct", "error"]


def anchor_hours(row) -> float:
    if row.wait_hours <= 0:
        return np.nan
    p = rv.load_points(row.visit_id)
    a, b = pd.Timestamp(row.arrival_ts.replace(" UTC", ""), tz="UTC"), pd.Timestamp(row.berth_ts.replace(" UTC", ""), tz="UTC")
    p["dt_h"] = p.event_ts.shift(-1).sub(p.event_ts).dt.total_seconds().div(3600).clip(upper=0.5)
    w = p[(p.event_ts >= a) & (p.event_ts < b) & (p.state == "anchor")]
    return float(w.dt_h.sum())


auto = pd.read_csv(TABLE_DIR / "manual_check_auto_checks.csv")
initial = pd.read_csv(TABLE_DIR / "manual_check_initial_review.csv").fillna({"issue_type": ""}).rename(
    columns={"verdict": "initial_verdict", "issue_type": "initial_issue_type", "note": "initial_note"})
second = pd.read_csv(TABLE_DIR / "manual_check_second_review.csv").fillna("")
assert set(initial.visit_id) == set(auto.visit_id), "every visit needs an initial verdict"
assert set(second.visit_id) == set(RECHECK) <= set(auto.visit_id)

res = auto.merge(initial, on="visit_id").merge(second, on="visit_id", how="left")
res["wait_anchor_state_h"] = [anchor_hours(r) for r in res.itertuples()]
res["wait_not_stationary_h"] = res.wait_hours - res.wait_anchor_state_h
for c in ["recheck_verdict", "recheck_issue_type", "check1_wait_vs_anchor", "check2_berth_departure", "check3_real_call", "check4_split_call", "recheck_note"]:
    res[c] = res[c].fillna("")
res["recheck_agrees"] = np.where(res.recheck_verdict == "", "", np.where(res.recheck_verdict == res.initial_verdict, "yes", "no"))
res["final_verdict"] = np.where(res.recheck_verdict != "", res.recheck_verdict, res.initial_verdict)
res["final_issue_type"] = np.where(res.recheck_verdict != "", res.recheck_issue_type, res.initial_issue_type)
cols = ["visit_id", "port_area", "year", "vessel_type", "vessel_name", "length", "arrival_ts", "berth_ts", "departure_ts", "wait_hours", "berth_hours",
        "has_gaps", "max_gap_hours", "anchorage_zone_id", "stratum", "n_points_visit", "wait_anchor_state_h", "wait_not_stationary_h",
        "wait_share_anchor_state", "berth_share_berth_state", "pre_slow_outside_h", "largest_gap_h", "prev_visit_gap_h", "next_visit_gap_h",
        "auto_verdict", "auto_issues", "initial_verdict", "initial_issue_type", "initial_note",
        "recheck_verdict", "recheck_issue_type", "check1_wait_vs_anchor", "check2_berth_departure", "check3_real_call", "check4_split_call", "recheck_note",
        "recheck_agrees", "final_verdict", "final_issue_type", "image"]
out = res[cols].sort_values(["port_area", "arrival_ts"])
save_table(out.round(3), "manual_check_results.csv")


# ---------------------------------------------------------------- summary
def summarize(d: pd.DataFrame, col: str) -> dict:
    n = len(d)
    return {"n": n, **{v: int((d[col] == v).sum()) for v in LABELS},
            "pct_correct": round((d[col] == "correct").mean() * 100, 1) if n else np.nan,
            "pct_correct_or_roughly": round(d[col].isin(["correct", "roughly_correct"]).mean() * 100, 1) if n else np.nan,
            "pct_error": round((d[col] == "error").mean() * 100, 1) if n else np.nan}


rows = []
for scope, d in [("ALL", out)] + [(p, out[out.port_area == p]) for p in ["LA_LB", "HOU", "NYNJ"]]:
    r2 = d[d.recheck_verdict != ""]
    for basis, dd, col in [("initial verdict (all visits)", d, "initial_verdict"),
                           ("initial verdict (visits with a second look)", r2, "initial_verdict"),
                           ("second look (stricter rule)", r2, "recheck_verdict"),
                           ("final verdict (second look where available)", d, "final_verdict")]:
        rows.append({"scope": scope, "basis": basis, **summarize(dd, col)})
summ = pd.DataFrame(rows)
save_table(summ, "manual_check_summary.csv")

# ---------------------------------------------------------------- errors for Role B
eb = out[(out.final_verdict == "error") | ((out.final_verdict == "roughly_correct") & out.final_issue_type.isin(ACTION))].copy()
eb["severity"] = np.where(eb.final_verdict == "error", "error", "minor (roughly_correct)")


def _f(x, unit="h"):
    return "n/a" if pd.isna(x) else f"{x:.1f} {unit}"


eb["evidence"] = [f"wait {_f(r.wait_hours)}, slow in anchor zone {_f(r.wait_anchor_state_h)}, slow outside zones in the 12 h before arrival {_f(r.pre_slow_outside_h)}, "
                  f"previous/next visit of the vessel {_f(r.prev_visit_gap_h)} / {_f(r.next_visit_gap_h)} away, length {_f(r.length, 'm')}" for r in eb.itertuples()]
eb["suggested_check"] = eb.final_issue_type.map(ACTION).fillna("")
eb["what_is_wrong"] = np.where(eb.recheck_note != "", eb.recheck_note, eb.initial_note)
eb["check_status"] = np.where(eb.recheck_verdict == "", "initial verdict only",
                              np.where(eb.recheck_agrees == "yes", "initial and second look agree", "initial and second look differ"))
eb["role_B_status"] = ""
eb = eb.sort_values(["severity", "final_issue_type", "port_area"])[["visit_id", "port_area", "severity", "final_issue_type", "what_is_wrong", "evidence",
                                                                  "suggested_check", "check_status", "image", "role_B_status"]].rename(
    columns={"final_issue_type": "issue_type", "image": "map_image"})
if (TABLE_DIR / "errors_for_role_B.csv").exists():
    print("errors_for_role_B.csv exists (it holds Role B's answers in role_B_status): not overwritten")
else:
    save_table(eb, "errors_for_role_B.csv")

# ---------------------------------------------------------------- extra evidence: small vessels (length < 50 m)
d = load_visits_before_review()  # OLD table: this sensitivity is superseded, the rebuilt table has no vessels under 50 m
d["small"] = d.length < 50
srows = []
for port in ["LA_LB", "HOU", "NYNJ", "ALL"]:
    for year in [2021, 2024]:
        g = d[(d.year == year) & ((d.port_area == port) | (port == "ALL"))]
        for lab, h in [("all visits (variant a)", g), ("excluding length < 50 m", g[~g.small])]:
            a = h[h.anchored]
            srows.append(dict(port=port, year=year, set=lab, visits=len(h), anchored=len(a), share_anchored_pct=round(len(a) / len(h) * 100, 1),
                              median_wait_anchored_h=round(a.wait_hours.median(), 1), share_gt24h_of_all_pct=round((h.wait_hours > 24).mean() * 100, 1)))
sv = pd.DataFrame(srows)
save_table(sv, "q1_small_vessel_sensitivity.csv")
small_share = d.groupby("port_area").small.mean().mul(100).round(1)
small_n = int(d.small.sum())

# ---------------------------------------------------------------- report section
n = len(out)
RS = reliability_sentence()  # reads manual_check_summary.csv, written above
n2 = int((out.recheck_verdict != "").sum())
fin = summ[(summ.scope == "ALL") & summ.basis.str.startswith("final")].iloc[0]
all_md = summ[summ.scope == "ALL"][["basis", "n", "correct", "roughly_correct", "error", "pct_correct", "pct_error"]].to_markdown(index=False)
port_md = summ[summ.basis.str.startswith("final")][["scope", "n", "correct", "roughly_correct", "error", "pct_correct", "pct_error"]].to_markdown(index=False)
by_type = out[out.final_verdict.isin(["error", "roughly_correct"]) & (out.final_issue_type != "")].groupby(["final_issue_type", "final_verdict"]).size().unstack(fill_value=0)
by_type_md = by_type.reset_index().rename(columns={"final_issue_type": "issue type"}).to_markdown(index=False)
anch = out[out.wait_hours > 0]
hou_t = anch[anch.port_area == "HOU"].wait_not_stationary_h
ex = anch[anch.visit_id == "HOU-219153000-202104030827"].iloc[0]
miss = out[out.final_issue_type == "missed_wait_outside_zones"]
sv_nynj = sv[(sv.port == "NYNJ") & (sv.set == "excluding length < 50 m")].set_index("year")
sv_nynj_all = sv[(sv.port == "NYNJ") & (sv.set == "all visits (variant a)")].set_index("year")
miss_ports = ", ".join(f"{k} {v}" for k, v in miss.port_area.value_counts().items())

txt = f"""## Reliability check of visits

{RS}

The review was made on the table as it was before the fixes (`fct_port_visit_before_review`); what happened to these visits in the rebuilt table is in the section 'Before and after the reliability check' below.

**Method.** For each visit the ship's points (`silver_ais_zoned`) and the zones (`dim_zone`) were read with SELECT statements, and a map plus a speed/zone timeline was drawn (`figures/manual_check/<visit_id>.png`). Automatic checks (code in `analysis/09_manual_check_review.py`): share of the waiting interval slow (<= 1 kn) in an anchorage zone and of the berth interval slow in a port zone; hours slow outside all zones in the 12 h before arrival; largest silence inside the visit; distance in time to the previous and next visit of the same vessel (< 6 h = major, < 24 h = minor); nearest point to arrival_ts.
**Verdicts.** `error` = reconstruction clearly wrong or not a real call (e.g. a ship stationary outside the zones for hours while wait_hours = 0; a harbour craft); `roughly_correct` = times consistent with the track but with a limitation (silence, transit counted as waiting, ambiguous neighbouring visit); `correct` = times consistent with the track, no issue.
The {n2} most doubtful visits (all initial errors and the least certain others) were checked a second time with the facts recomputed from the points (`analysis/11_second_review_facts.py`) and explicit thresholds: `error` = length < 50 m, or less than 60% of `wait_hours` slow in an anchor zone, or >= 6 h stationary outside every zone in the 12 h before arrival; `roughly_correct` = 60-90% of the wait slow in an anchor zone, 2-6 h stationary outside the zones, a neighbouring visit < 6 h away, or length missing. The final verdict uses the second look where it exists.

**Sample.** {n} visits from `tables/manual_check_sample.csv` (stratified random sample of 45, 15 per port, fixed seed; is_partial excluded). Because the first 30 rows of that file contain only HOU and LA_LB, 10 per port were taken from the 45 by cycling over the strata (anchored / not x has_gaps / no gaps) and then by earliest arrival, so rare strata are over-represented ({int((out.wait_hours > 0).sum())} of {n} visits anchored).
**This is not a random sample of all visits: percentages describe these {n} visits only and are not an error rate of the table.**

### Result

{all_md}

Final verdict by port ({n} visits):

{port_md}

Files: `tables/manual_check_results.csv` (one row per visit), `tables/manual_check_summary.csv`, `tables/errors_for_role_B.csv` (list for Role B).

### Main problems found (visits per type, final verdict)

{by_type_md}

Findings on the table version that was reviewed; Role B's fixes for them are in the section 'Before and after the reliability check'.

1. **Waiting outside the zones was not counted (NYNJ, also HOU).** In {len(miss)} sampled visits ({miss_ports}) the ship was stationary at sea, outside every zone, for about 3-8 h before berthing, while `wait_hours` was 0. The two largest cases are NYNJ visits with 7.6 and 7.8 h, 27-33 km from the nearest anchorage zone. This fitted the low share of NYNJ visits that waited at an anchorage in that version ({sv_nynj_all.loc[2021, 'share_anchored_pct']}% / {sv_nynj_all.loc[2024, 'share_anchored_pct']}% in 2021 / 2024). The reason the ships stopped (waiting for a berth, a pilot or weather) is not visible in the data.
2. **Small harbour craft produced fake visits.** Three NYNJ visits are by 25-29 m vessels typed Tanker. In that version {small_n:,} non-partial visits ({small_share['LA_LB']}% in LA_LB, {small_share['HOU']}% in HOU, {small_share['NYNJ']}% in NYNJ) were by vessels shorter than 50 m; excluding them changed the NYNJ median wait of the visits that waited from {sv_nynj_all.loc[2021, 'median_wait_anchored_h']} to {sv_nynj.loc[2021, 'median_wait_anchored_h']} h (2021) and from {sv_nynj_all.loc[2024, 'median_wait_anchored_h']} to {sv_nynj.loc[2024, 'median_wait_anchored_h']} h (2024) (`tables/q1_small_vessel_sensitivity.csv`, old table, superseded: these vessels are no longer in the data).
3. **`wait_hours` includes the transit from the waiting place to the berth.** In the {len(anch)} sampled visits that waited at an anchorage, the time slow in the anchorage was on average {anch.wait_anchor_state_h.sum() / anch.wait_hours.sum() * 100:.0f}% of `wait_hours`; in the sampled HOU visits the difference is {hou_t.min():.1f}-{hou_t.max():.1f} h per visit. Negligible for waits of days, but large for short waits (e.g. {ex.wait_hours:.1f} h reported vs {ex.wait_anchor_state_h:.1f} h slow at anchor).
4. **Berth, anchor, berth sequences (possible split calls).** Several visits start with an anchor stop less than 6 h after a berth stop of the same ship (rule: anchor after berth = new visit), and one visit is followed by an anchor stop 5.8 h after leaving its berth. Whether these are one call or two is not decidable from the points.
5. **Other:** silences inside long waits (has_gaps) did not change the times in the sampled visits; one visit is a 24-day stay at a berth (lay-up/repair type, outlier for berth_hours).

### Limitations of the check

- {n} visits, not a random sample of the table (rare strata over-represented), so no error rate for the table can be derived; per-port groups have only 10 visits and the second look covers {n2}.
- The verdict thresholds (60%, 90%, 2 h, 6 h, 50 m, 6 h neighbour gap) are conservative choices and were not validated.
- The check uses the same zones and speed threshold as the visit algorithm, so it can show inconsistencies and missed waits but cannot validate waiting time against official records (there are none).
- Only the track inside the visit window plus 12 h before and after was examined.
"""
write_section("visit_review", txt)
pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_colwidth", 70)
print(summ.to_string(index=False))
print(by_type)
