"""Before and after the reliability check: old table vs rebuilt table, and what happened to the 30 reviewed visits.

Inputs
  data/fct_port_visit_before_review.parquet   the table before the fixes (35,332 visits)
  data/fct_port_visit.parquet                 the rebuilt table (33,962 visits)
  tables/visit_id_changes.csv                 Role B's map old visit_id -> new visit_id (and removed visits)
  tables/manual_check_results.csv             verdicts of the 30 reviewed visits (made on the OLD table)
  tables/errors_for_role_B.csv                the 14 problems sent to Role B, with Role B's answer in role_B_status

Outputs
  tables/before_after_comparison.csv          port x year: visits, removed, share that waited, median wait of those (old vs new)
  tables/before_after_steps.csv               the same in two steps: old -> old without vessels < 50 m -> new
  tables/before_after_reviewed_visits.csv     the 30 reviewed visits mapped to the new table
  tables/before_after_role_B_status.csv       the 14 problems: Role B's answer checked against the rebuilt table
  section "before_after" in results_Q2_Q3.md

Population of every comparison: non-partial visits (is_partial excluded, as everywhere in the analysis), variant (a).
"""
import re

import numpy as np
import pandas as pd

from common import BEFORE_REVIEW_PATH, DATA_DIR, PORTS, TABLE_DIR, YEARS, load_visits, load_visits_before_review, save_table, write_section

old = load_visits_before_review()
new = load_visits()
raw_old = pd.read_parquet(BEFORE_REVIEW_PATH)  # raw counts incl. is_partial; old / new above are the non-partial analysis populations
raw_new = pd.read_parquet(DATA_DIR / "fct_port_visit.parquet")
chg = pd.read_csv(TABLE_DIR / "visit_id_changes.csv")

removed_ids = set(chg.loc[chg.change.str.startswith("removed"), "old_visit_id"])
idchg = chg[chg.change.str.startswith("id changed")].set_index("old_visit_id")
n_idchg, n_removed = len(idchg), len(removed_ids)
n_new_regrouped = int(chg.change.str.startswith("regrouped: new").sum())
n_old_regrouped = int(chg.change.str.startswith("regrouped: old").sum())
# the totals must close: 35,332 - 1,384 removed - 45 old unmatched + 59 new unmatched = 33,962
assert len(raw_old) - n_removed - n_old_regrouped + n_new_regrouped == len(raw_new), "visit_id_changes.csv does not reconcile the two tables"
assert removed_ids <= set(raw_old.visit_id)
print(f"old {len(raw_old):,} -> new {len(raw_new):,}: removed (vessel < 50 m) {n_removed:,}, id changed {n_idchg:,}, "
      f"regrouped old {n_old_regrouped} / new {n_new_regrouped}")


def stats(d: pd.DataFrame) -> dict:
    w = d[d["waited"]]["wait_hours"]
    return dict(visits=len(d), waited=len(w), share_waited=len(w) / len(d) if len(d) else np.nan,
                median_wait_waited_h=w.median() if len(w) else np.nan, share_gt24h_of_all=(d["wait_hours"] > 24).mean() if len(d) else np.nan)


def pick(d, port, year):
    d = d[d["year"] == year]
    return d if port == "ALL" else d[d["port_area"] == port]


# ---------------------------------------------------------------- 1. old vs new, per port and year
old_ge50 = old[~old.visit_id.isin(removed_ids)]
rows, steps = [], []
for port in PORTS + ["ALL"]:
    for year in YEARS:
        o, n_, o50 = pick(old, port, year), pick(new, port, year), pick(old_ge50, port, year)
        so, sn, s50 = stats(o), stats(n_), stats(o50)
        rows.append(dict(port=port, year=year, visits_old=so["visits"], visits_new=sn["visits"], removed_under_50m=so["visits"] - s50["visits"],
                         share_waited_old=so["share_waited"], share_waited_new=sn["share_waited"],
                         median_wait_waited_old=so["median_wait_waited_h"], median_wait_waited_new=sn["median_wait_waited_h"],
                         share_gt24h_of_all_old=so["share_gt24h_of_all"], share_gt24h_of_all_new=sn["share_gt24h_of_all"]))
        for label, s in [("old table", so), ("old table without vessels < 50 m", s50), ("new table", sn)]:
            steps.append(dict(port=port, year=year, table=label, **s))
comp = pd.DataFrame(rows)
steps = pd.DataFrame(steps)
save_table(comp.round(4), "before_after_comparison.csv")
save_table(steps.round(4), "before_after_steps.csv")
print(comp.round(3).to_string(index=False))

# ---------------------------------------------------------------- 2. the 30 reviewed visits mapped to the new table
res = pd.read_csv(TABLE_DIR / "manual_check_results.csv")
newidx = raw_new.set_index("visit_id")
rows = []
for r in res.itertuples():
    if r.visit_id in removed_ids:
        status, nid = "removed (vessel under 50 m)", ""
    elif r.visit_id in idchg.index:
        status, nid = "id changed (arrival now starts at the wait at sea)", idchg.loc[r.visit_id, "new_visit_id"]
    else:
        status, nid = "same id", r.visit_id
    row = dict(old_visit_id=r.visit_id, port=r.port_area, review_verdict=r.final_verdict, review_issue=r.final_issue_type if isinstance(r.final_issue_type, str) else "",
               status=status, new_visit_id=nid, old_wait_h=r.wait_hours)
    if nid:
        assert nid in newidx.index, f"{nid} is not in the rebuilt table"
        n_ = newidx.loc[nid]
        row.update(new_wait_h=n_.wait_hours, waiting_area=n_.waiting_area, wait_anchorage_h=n_.wait_anchorage_hours, wait_outside_h=n_.wait_outside_hours,
                   hours_since_prev_visit=n_.hours_since_prev_visit)
    else:
        assert r.visit_id not in newidx.index
    rows.append(row)
rev = pd.DataFrame(rows)
save_table(rev.round(3), "before_after_reviewed_visits.csv")
assert len(rev) == 30
print(rev.status.value_counts().to_string())

# ---------------------------------------------------------------- 3. the 14 problems and Role B's answer
eb = pd.read_csv(TABLE_DIR / "errors_for_role_B.csv")
assert len(eb) == 14 and eb.role_B_status.notna().all()


def classify(text: str) -> str:
    if text.startswith("Fixed:"):
        return "resolved"
    if text.startswith("Documented, definition kept"):
        return "resolved by new columns (definition kept)"
    if text.startswith("Both parts addressed"):
        return "partly resolved (wait split into columns; possible split call only flagged)"
    if text.startswith("Kept as separate visits"):
        return "open (flagged, not merged)"
    raise ValueError(text[:40])


eb["outcome"] = eb.role_B_status.map(classify)
mp = rev.set_index("old_visit_id")
checks = []
for r in eb.itertuples():
    m = mp.loc[r.visit_id]
    t = r.role_B_status
    ok, note = True, ""
    if r.issue_type == "small_harbour_vessel":
        ok = m.status.startswith("removed")
        note = "not in rebuilt table" if ok else "STILL IN TABLE"
    elif r.issue_type == "missed_wait_outside_zones":
        claimed = float(re.search(r"-> ([0-9.]+) h \(", t).group(1))
        ok = abs(claimed - m.new_wait_h) < 0.06 and m.wait_outside_h > 0
        note = f"new wait {m.new_wait_h:.1f} h, of which {m.wait_outside_h:.1f} h at sea"
    elif r.issue_type == "wait_includes_transit":
        claimed = float(re.search(r"give the time actually stopped: ([0-9.]+) h at anchor", t).group(1))
        ok = abs(claimed - m.wait_anchorage_h) < 0.06
        note = f"{m.wait_anchorage_h:.1f} h at anchor of {m.new_wait_h:.1f} h wait, so {m.new_wait_h - m.wait_anchorage_h - m.wait_outside_h:.1f} h is the trip to the berth"
    elif r.issue_type == "wait_includes_non_waiting_time_and_split_call":
        a, o_, hp = (float(x) for x in re.search(r"([0-9.]+) h at anchor, ([0-9.]+) h at sea and [0-9.]+ h trip/shift; hours_since_prev_visit = ([0-9.]+) h", t).groups())
        ok = abs(a - m.wait_anchorage_h) < 0.06 and abs(o_ - m.wait_outside_h) < 0.06 and abs(hp - m.hours_since_prev_visit) < 0.06
        note = f"{m.wait_anchorage_h:.1f} h at anchor, {m.wait_outside_h:.1f} h at sea, hours_since_prev_visit {m.hours_since_prev_visit:.1f} h"
    elif r.issue_type == "neighbour_visit_regrouping":
        hp = float(re.search(r"hours_since_prev_visit = ([0-9.]+) h", t).group(1))
        if "the next visit of this ship has" in t:  # the flag sits on the NEXT visit of the same ship
            n_ = newidx.loc[m.new_visit_id]
            nx = raw_new[(raw_new.mmsi == n_.mmsi) & (raw_new.arrival_ts > n_.arrival_ts)].sort_values("arrival_ts").iloc[0]
            ok = abs(hp - nx.hours_since_prev_visit) < 0.06
            note = f"next visit of the ship has hours_since_prev_visit {nx.hours_since_prev_visit:.1f} h"
        else:
            ok = abs(hp - m.hours_since_prev_visit) < 0.06
            note = f"hours_since_prev_visit {m.hours_since_prev_visit:.1f} h"
    checks.append(dict(visit_id=r.visit_id, issue_type=r.issue_type, outcome=r.outcome, checked_against_table=bool(ok), table_says=note))
st = pd.DataFrame(checks)
assert st.checked_against_table.all(), st[~st.checked_against_table]
save_table(st, "before_after_role_B_status.csv")
print(st.to_string(index=False))
by_issue = eb.groupby(["issue_type", "outcome"]).size().rename("problems").reset_index()
n_resolved = int(eb.outcome.isin(["resolved", "resolved by new columns (definition kept)"]).sum())
n_partly = int(eb.outcome.str.startswith("partly").sum())
n_open = int(eb.outcome.str.startswith("open").sum())
assert n_resolved + n_partly + n_open == 14

# ---------------------------------------------------------------- 4. report section
f1 = lambda x: f"{x:.1f}"
pct = lambda x: f"{x * 100:.0f}%"
tbl = pd.DataFrame({"port": comp.port, "year": comp.year,
                    "visits old / new": [f"{a:,} / {b:,}" for a, b in zip(comp.visits_old, comp.visits_new)],
                    "removed (under 50 m)": comp.removed_under_50m,
                    "share that waited, old -> new": [f"{pct(a)} -> {pct(b)}" for a, b in zip(comp.share_waited_old, comp.share_waited_new)],
                    "median wait of those, old -> new (h)": [f"{f1(a)} -> {f1(b)}" for a, b in zip(comp.median_wait_waited_old, comp.median_wait_waited_new)],
                    "% of all visits > 24 h, old -> new": [f"{a * 100:.1f} -> {b * 100:.1f}" for a, b in zip(comp.share_gt24h_of_all_old, comp.share_gt24h_of_all_new)]})
tbl["port"] = pd.Categorical(tbl.port, PORTS + ["ALL"])
tbl = tbl.sort_values(["port", "year"]).assign(port=lambda x: x.port.astype(str))

C = lambda port, year: comp[(comp.port == port) & (comp.year == year)].iloc[0]
S = lambda port, year, t: steps[(steps.port == port) & (steps.year == year) & (steps.table == t)].iloc[0]
rev_tbl = rev[["old_visit_id", "review_verdict", "review_issue", "status", "new_visit_id", "old_wait_h", "new_wait_h", "waiting_area"]].copy()
rev_tbl["old_wait_h"] = rev_tbl.old_wait_h.round(1)
rev_tbl["new_wait_h"] = rev_tbl.new_wait_h.round(1)
rev_changed = rev_tbl[rev_tbl.status != "same id"].astype(object).fillna("")
same = rev[rev.status == "same id"]
same_waitdiff = int((same.old_wait_h - same.new_wait_h).abs().gt(0.06).sum())
verdict_new = rev.groupby("status").size().to_dict()
n_removed_nonpartial = int(len(old) - len(old_ge50))

# stage table for the text: share waited per step, LA_LB 2021 and NYNJ 2021 as examples
txt = f"""## Before and after the reliability check

The reliability check of 30 visits (section 'Reliability check of visits') led Role B to fix how waiting is counted and to remove vessels under 50 m, and to rebuild `fct_port_visit`. Everything in this analysis (Q1-Q3, the figures, the slides) uses the **rebuilt** table ({len(raw_new):,} visits). The table before the fixes is `fct_port_visit_before_review` ({len(raw_old):,} visits); it is used here only for the comparison and to reproduce the review sample.

**What changed in the table.** (1) Waiting at sea outside every zone now counts as a wait (a stop of at least 1 h at <= 1 kn outside all zones and away from the harbour); `arrival_ts` then starts at that wait, so {n_idchg:,} visit_ids changed. (2) Vessels shorter than 50 m were removed ({n_removed:,} visits, {n_removed_nonpartial:,} of them non-partial). (3) {n_old_regrouped} old and {n_new_regrouped} new visits have no match by berth time (regrouped by the new rules; net +{n_new_regrouped - n_old_regrouped}). (4) New columns: `wait_anchorage_hours`, `wait_outside_hours`, `n_outside_stops`, `waiting_area` (none / anchorage / outside / both) and `hours_since_prev_visit`. `wait_hours` keeps its meaning (to the berth), so it still includes the trip from the waiting place to the berth.

**Old vs new table, non-partial visits (population: all visits per port and year; "waited" = `wait_hours > 0`).** Source: `tables/before_after_comparison.csv`.

{tbl.to_markdown(index=False)}

Largest changes: share that waited LA_LB 2021 {pct(C('LA_LB', 2021).share_waited_old)} -> {pct(C('LA_LB', 2021).share_waited_new)} and NYNJ 2021 {pct(C('NYNJ', 2021).share_waited_old)} -> {pct(C('NYNJ', 2021).share_waited_new)}; median wait of those that waited LA_LB 2021 {f1(C('LA_LB', 2021).median_wait_waited_old)} -> {f1(C('LA_LB', 2021).median_wait_waited_new)} h and NYNJ 2021 {f1(C('NYNJ', 2021).median_wait_waited_old)} -> {f1(C('NYNJ', 2021).median_wait_waited_new)} h. HOU barely changes (share that waited {pct(C('HOU', 2021).share_waited_old)} -> {pct(C('HOU', 2021).share_waited_new)} in 2021). Removing vessels under 50 m alone moves the share that waited in NYNJ 2021 from {pct(S('NYNJ', 2021, 'old table').share_waited)} to {pct(S('NYNJ', 2021, 'old table without vessels < 50 m').share_waited)} (`tables/before_after_steps.csv`); the rest of the change comes from counting waits at sea. The LA_LB difference between the years is therefore larger than first measured: median wait {f1(C('LA_LB', 2021).median_wait_waited_old)} -> {f1(C('LA_LB', 2024).median_wait_waited_old)} h in the old table, {f1(C('LA_LB', 2021).median_wait_waited_new)} -> {f1(C('LA_LB', 2024).median_wait_waited_new)} h in the new one. The previous small-vessel sensitivity (`q1_small_vessel_sensitivity.csv`, old table) is superseded: those vessels are no longer in the data.

**The 30 reviewed visits in the rebuilt table.** Their visit_ids were mapped through `visit_id_changes.csv` (`tables/before_after_reviewed_visits.csv`): {verdict_new.get('same id', 0)} have the same id, {verdict_new.get('id changed (arrival now starts at the wait at sea)', 0)} got a new id (all four had a wait at sea that was counted as 0 and are now waits of {', '.join(f'{x:.1f}' for x in rev[rev.status.str.startswith('id changed')].new_wait_h)} h) and {verdict_new.get('removed (vessel under 50 m)', 0)} were removed (vessels of 25-29 m). Of the {len(same)} visits with an unchanged id, {'none has' if same_waitdiff == 0 else str(same_waitdiff) + ' have'} a different `wait_hours`.

{rev_changed.to_markdown(index=False)}

**The 14 problems sent to Role B** (`tables/errors_for_role_B.csv`, answers in `role_B_status`; each answer was compared with the rebuilt table, `tables/before_after_role_B_status.csv`): **{n_resolved} resolved, {n_partly} partly resolved, {n_open} left open.**

{by_issue.to_markdown(index=False)}

- Resolved: all 4 waits at sea outside the zones are now counted, the 3 harbour craft are no longer visits, and for the 3 visits whose `wait_hours` included the trip to the berth Role B kept the definition (`wait_hours` runs to the berth) and added `wait_anchorage_hours` and `wait_outside_hours`, so the time actually stopped can be separated from the trip.
- Partly resolved: the visit that mixed an anchor stop, a stop at sea and a berth shift (NYNJ-249329000-202101130501) is now split into its parts, but the possible split call is only flagged (`hours_since_prev_visit` = 1.8 h).
- Open: the 3 visits with a neighbouring visit of the same ship a few hours away are kept as separate visits and only flagged (`hours_since_prev_visit` of 1.9 h, 4.2 h and 5.8 h). Whether such pairs are one call or two cannot be decided from the points, so **split calls are not merged** and a wait that follows a berth shift is still counted as a wait of its own visit.
- Not part of the 14 and unchanged: draft. In the raw NOAA data a ship reports one draft per month in 75% of cases in 2021 against 24% in 2024 (Role B), so draft and draft change are **not comparable between the years**; this cannot be fixed in the visit table. The other review findings (silences inside visits, a lay-up stay, sparse points before arrival) were limitations of the data, not errors to fix.
"""
write_section("before_after", txt)
print("section before_after written")
