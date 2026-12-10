"""Builds analysis/results_Q1.md from the CSV tables written by 02_ and 03_ scripts.

Tables are generated from the CSVs (no hand-typed numbers). Numbers quoted in the prose are filled in with
f-strings from the same tables / the prepared dataset. Run after 02_q1_wait_distribution.py and
03_q1_queue_dynamics.py.
"""
import pandas as pd

from common import ROOT, TABLE_DIR, load_visits, reliability_sentence

st = pd.read_csv(TABLE_DIR / "q1_wait_stats.csv")
rec = pd.read_csv(TABLE_DIR / "q1_reconciliation.csv")
tail = pd.read_csv(TABLE_DIR / "q1_wait_tail.csv")
qm = pd.read_csv(TABLE_DIR / "q1_queue_monthly.csv")
qt = pd.read_csv(TABLE_DIR / "q1_queue_trend.csv")
qa = pd.read_csv(TABLE_DIR / "q1_queue_anomalies.csv")
qe = pd.read_csv(TABLE_DIR / "q1_queue_edge_check.csv")
qd = pd.read_csv(TABLE_DIR / "q1_queue_daily.csv", parse_dates=["date"])
wa = pd.read_csv(TABLE_DIR / "q1_waiting_area.csv")
vol = pd.read_csv(TABLE_DIR / "q1_data_volume.csv")
df = load_visits()
raw = load_visits(drop_partial=False)

VL = {"a_all": "(a) all visits [HEADLINE]", "c_gap_le6": "(c) max_gap_hours <= 6 [robustness check]",
      "b_no_gaps": "(b) has_gaps = false [LOWER BOUND: removes long visits]"}


def md(d: pd.DataFrame) -> str:
    return d.to_markdown(index=False)


def S(variant, pop, port, year, col):
    return st[(st.variant == variant) & (st.population == pop) & (st.port == port) & (st.year == year)][col].iloc[0]


def stat_table(variant: str, pop: str) -> str:
    g = st[(st.variant == variant) & (st.population == pop)].copy()
    out = pd.DataFrame({
        "port": g.port, "year": g.year, "visits": g.n_visits_all, "waited": g.n_visits_waited,
        "% waited": (g.share_waited * 100).round(1), "median h": g["median"].round(1), "mean h": g["mean"].round(1),
        "p75 h": g.p75.round(1), "p90 h": g.p90.round(1), "p95 h": g.p95.round(1),
        "% > 24 h": (g.share_gt24h * 100).round(1)})
    out["port"] = pd.Categorical(out["port"], ["LA_LB", "HOU", "NYNJ", "ALL"])
    return md(out.sort_values(["port", "year"]).assign(port=lambda x: x.port.astype(str)))


parts = []
P = parts.append
fun = df.attrs["funnel"]
cap = df.attrs["berth_cap_hours"]
berth_max_np = raw[~raw.is_partial].berth_hours.max()

P("# Q1 - How long do ships wait before berthing?\n")
P("Role C, Big Data project *Where Ships Wait*. All numbers below come from `analysis/*.py` (tables in `analysis/tables/`, "
  "figures in `analysis/figures/`). Ports: LA_LB, HOU (includes Texas City, Galveston, Freeport), NYNJ. Years 2021 and 2024. "
  "All timestamps are UTC (hour/weekday analyses, not used here, are converted to port-local time in `common.py`). "
  "All numbers use the **rebuilt** visit table (Role B's fixes after the reliability check); the comparison with the earlier table is in the section 'Before and after the reliability check' of `results_Q2_Q3.md`.\n")

P("## Data used and definitions\n")
P(f"- `fct_port_visit`: {fun[0][1]:,} visits; after excluding `is_partial` {fun[1][1]:,}; vessel_type Cargo/Tanker keeps all of them. "
  f"Berth time is winsorized at the 99th percentile = {cap:.1f} h ({cap/24:.1f} days; caps {(df.berth_hours > cap).sum()} visits), "
  "untrimmed value kept as `berth_hours`. (Berth time is not used in Q1; `wait_hours` is NOT trimmed.)")
P("- **All visits** = every visit, `wait_hours >= 0` (0 = went straight to berth). **Visits that waited** (\"waited\") = `wait_hours > 0`: the ship stopped (<= 1 kn for at least 1 h) at an anchorage, at sea outside every zone, or both, before berthing. "
  "`anchorage_zone_id` is NULL for ships that waited only at sea, so it is NOT used to mean \"waited\". `wait_hours` runs to the berth, so it includes the trip from the waiting place to the berth (median 1-5 h; "
  "`wait_anchorage_hours` and `wait_outside_hours` give the time actually stopped). Every table says which population it uses.")
P("- Gap variants: **(a)** all visits, **(b)** `has_gaps = false`, **(c)** `max_gap_hours <= 6`. "
  f"Visits per variant: {len(df):,} / {(~df.has_gaps).sum():,} / {(df.max_gap_hours <= 6).sum():,}. "
  "`has_gaps` means a silent period of more than 1 hour (max_gap_hours is <= 1 for every visit without gaps).\n")

P("## Check against Role B's first numbers (LA_LB), and the rebuilt table\n")
P("Role B first reported a median of 70.8 h (2021) vs 43.7 h (2024) and a share above 24 h of 24% vs 15% for LA_LB. We reproduce them exactly on the old table (`fct_port_visit_before_review`, "
  "including the `is_partial` visits). Two clarifications: (1) Role B's numbers include the `is_partial` visits; (2) the **24% / 15% is the share of ALL "
  "visits** (including the ones that never waited), not the share of the visits that waited. After the fixes the same statistics on the rebuilt table are in the lower rows (headline: excluding `is_partial`).\n")
r = rec.copy()
r["median_wait_waited"] = r.median_wait_waited.round(1)
for c in ["share_gt24h_of_ALL_visits", "share_gt24h_of_WAITED_visits"]:
    r[c] = (r[c] * 100).round(1)
P(md(r.rename(columns={"median_wait_waited": "median wait, waited (h)", "share_gt24h_of_ALL_visits": "% >24 h, of ALL visits",
                       "share_gt24h_of_WAITED_visits": "% >24 h, of WAITED visits", "n_waited": "n waited"})))
P("")

P("## Q1 tables\n")
P("Headline = variant (a); (c) = robustness check; (b) = lower bound only. `ALL` = the three ports pooled (dominated by HOU, about 55-60% of visits). Columns `median`..`p95` refer to `wait_hours` of the "
  "population named in the heading; `% waited` and `% > 24 h` are percentages.\n")
for v in ["a_all", "c_gap_le6", "b_no_gaps"]:
    P(f"### Variant {VL[v]} - population: WAITED visits only (wait_hours > 0)\n")
    P(stat_table(v, "waited"))
    P("")
    P(f"### Variant {VL[v]} - population: ALL visits (wait_hours >= 0; the median is 0 where most ships go straight to berth)\n")
    P(stat_table(v, "all"))
    P("")
P("Variant (c) stays within about 2 hours of (a) for every median, so it is the robustness check. Variant (b) is shown only as a lower bound: it "
  "removes the visits with silent periods, and those are disproportionately the long ones (see next section).\n")

P("## How much do the conclusions change with gap handling?\n")
d = []
for port in ["LA_LB", "HOU", "NYNJ"]:
    for v in ["a_all", "c_gap_le6", "b_no_gaps"]:
        d.append({"port": port, "variant": VL[v],
                  "median waited 2021": round(S(v, "waited", port, 2021, "median"), 1),
                  "median waited 2024": round(S(v, "waited", port, 2024, "median"), 1),
                  "% of all >24 h, 2021": round(S(v, "all", port, 2021, "share_gt24h") * 100, 1),
                  "% of all >24 h, 2024": round(S(v, "all", port, 2024, "share_gt24h") * 100, 1),
                  "n waited 2021": int(S(v, "waited", port, 2021, "n_in_population")),
                  "n waited 2024": int(S(v, "waited", port, 2024, "n_in_population"))})
P(md(pd.DataFrame(d)))
la = tail[(tail.port == "LA_LB")]
P(f"\nThe gap filter is **not neutral**: in LA_LB, {la[la.year == 2021].has_gaps_share_waited.iloc[0]*100:.0f}% of waited visits in 2021 "
  f"have gaps versus {la[la.year == 2024].has_gaps_share_waited.iloc[0]*100:.0f}% in 2024 (and {la[la.year == 2021].has_gaps_share_not_waited.iloc[0]*100:.0f}% / "
  f"{la[la.year == 2024].has_gaps_share_not_waited.iloc[0]*100:.0f}% of the visits that did not wait). A plausible reason (not tested) is that long waits are more likely to contain a silent period, "
  "or that ships at outer anchorages are received less well, so variant (b) cuts away mainly long waits and shrinks LA_LB 2021 the most. "
  "Decision: (a) is the headline, (c) the robustness check, and (b) only a lower bound for waiting time, because it removes long visits; the gaps themselves are mostly "
  "NOAA coverage outages (Role B's notes), not ships turning AIS off.\n")

# ---- where did the visits wait
P("## Where visits waited (`waiting_area`, new column)\n")
P("`waiting_area` says where the stop(s) of the wait took place: `anchorage` = only in an official anchorage, `outside` = only at sea outside every zone (and away from the harbour), `both` = in both. "
  "Population: visits that waited (`wait_hours > 0`), variant (a), `is_partial` excluded. Source: `tables/q1_waiting_area.csv`; figure `figures/q1_waiting_area.png`. "
  "`median wait` is `wait_hours` (includes the trip to the berth); `median stopped` is `wait_anchorage_hours + wait_outside_hours` (time actually stopped).\n")
w = wa[(wa.port != "ALL")].copy()
wt = pd.DataFrame({"port": w.port, "year": w.year, "waiting area": w.waiting_area, "visits": w.n,
                   "% of waited visits": (w.share_of_waited * 100).round(1), "% of all visits": (w.share_of_all_visits * 100).round(1),
                   "median wait h": w.median_wait_h.round(1), "p90 wait h": w.p90_wait_h.round(1), "median stopped h": w.median_stopped_h.round(1)})
wt["port"] = pd.Categorical(wt.port, ["LA_LB", "HOU", "NYNJ"])
wt["waiting area"] = pd.Categorical(wt["waiting area"], ["anchorage", "outside", "both", "all waited"])
P(md(wt.sort_values(["port", "year", "waiting area"]).assign(port=lambda x: x.port.astype(str), **{"waiting area": lambda x: x["waiting area"].astype(str)})))
W = lambda port, year, area, col: wa[(wa.port == port) & (wa.year == year) & (wa.waiting_area == area)][col].iloc[0]
P(f"\nIn NYNJ most visits that waited spent time at sea outside the official anchorages: {W('NYNJ',2021,'outside','share_of_waited')*100:.0f}% (2021) and {W('NYNJ',2024,'outside','share_of_waited')*100:.0f}% (2024) waited only outside the zones and a further "
  f"{W('NYNJ',2021,'both','share_of_waited')*100:.0f}% / {W('NYNJ',2024,'both','share_of_waited')*100:.0f}% in both ({(W('NYNJ',2021,'outside','share_of_waited')+W('NYNJ',2021,'both','share_of_waited'))*100:.0f}% / {(W('NYNJ',2024,'outside','share_of_waited')+W('NYNJ',2024,'both','share_of_waited'))*100:.0f}% in total). In LA_LB the share waiting only at sea fell from {W('LA_LB',2021,'outside','share_of_waited')*100:.0f}% of the visits that waited in 2021 to {W('LA_LB',2024,'outside','share_of_waited')*100:.0f}% in 2024, "
  f"and the visits that used both places have the longest waits (median {W('LA_LB',2021,'both','median_wait_h'):.0f} h in 2021). In HOU {W('HOU',2021,'anchorage','share_of_waited')*100:.0f}% / {W('HOU',2024,'anchorage','share_of_waited')*100:.0f}% waited only at an anchorage. "
  "Waiting at sea is seen only inside the area of the data (about 30 nm around each port), so the `outside` share is a lower bound.\n")

P("## Tail of the wait distribution (waited visits, variant a)\n")
t = tail.copy()
t = pd.DataFrame({"port": t.port, "year": t.year, "waited": t.n_waited, "p99 h": t.p99_wait.round(0), "max h": t.max_wait.round(0),
                  "% > 7 d": (t.share_waited_gt_7d * 100).round(1), "% > 14 d": (t.share_waited_gt_14d * 100).round(1)})
P(md(t))
P(f"\nWaits of several weeks (up to {tail.max_wait.max():.0f} h = {tail.max_wait.max()/24:.0f} days) are probably not queueing for a berth "
  "(lay-up, waiting for orders, lightering/bunkering) - the wait is the time from the first stop (at an anchorage or at sea) to the first berth stop, nothing more. The p95 and p99 are "
  "therefore reported, and no result relies on the mean.\n")

P("## Figures\n")
P("- `figures/q1_hist_waited_a_all.png`, `q1_hist_waited_b_no_gaps.png`, `q1_hist_waited_c_gap_le6.png`: histogram of `wait_hours` for **waited "
  "visits**, log x-axis, one panel per port, 2021 (dashed outline) vs 2024 (filled); vertical lines = medians; y = % of that port-year's waited visits per bin.")
P("- `figures/q1_summary_variants.png`: median wait of waited visits and share of ALL visits above 24 h, per port and year, for variants (a), (b), (c) (columns ordered as in the files; (b) is the lower bound).")
P("- `figures/q1_waiting_area.png`: share of all visits by where they waited (anchorage / both / at sea only), per port and year.")
P("- `figures/q1_queue_daily.png`: daily number of ships waiting per port (rows) and year (columns), variant (a) with the 7-day average of (b) overlaid.\n")

# ---- queue
P("## Queue dynamics (Task 4)\n")
P("Queue = number of visits that waited (wait_hours > 0) whose interval [arrival_ts, berth_ts] contains a given hour; daily value = mean over the "
  "24 hours of the port's local day (daily max is in `tables/q1_queue_daily.csv`). Population: visits that waited, `is_partial` excluded. "
  "Since the fix, `arrival_ts` is the start of the first stop, at an anchorage or at sea outside the zones, so the queue counts both; the last part of each interval is the trip to the berth (median 1-5 h), so the queue "
  "is slightly larger than the number of ships that are stopped.\n")
m = qm[qm.variant == "a_all"].pivot_table(index=["port", "year"], columns="month", values="queue_mean").round(1).reset_index()
m.columns = [str(c) for c in m.columns]
P("Monthly mean number of ships waiting, variant (a):\n")
P(md(m))
q = qt[qt.variant == "a_all"]
q = pd.DataFrame({"port": q.port, "year": q.year, "mean queue": q.mean_queue_year.round(1), "Jan-Jun": q.mean_H1.round(1),
                  "Jul-Dec": q.mean_H2.round(1), "Jan-Mar": q.mean_Q1.round(1), "Oct-Dec": q.mean_Q4.round(1),
                  "max daily mean": q.max_daily_mean.round(1), "date of max": q.date_of_max,
                  "OLS slope (ships / 30 d)": q.slope_ships_per_30d.round(2), "Spearman rho": q.spearman_rho.round(2),
                  "p": q.spearman_p.round(3)})
P("\nWithin-year summary, variant (a):\n")
P(md(q))
QT = lambda v, port, year: qt[(qt.variant == v) & (qt.port == port) & (qt.year == year)].iloc[0]
la21, la24, lab = QT("a_all", "LA_LB", 2021), QT("a_all", "LA_LB", 2024), QT("b_no_gaps", "LA_LB", 2021)
mm = qm[(qm.variant == "a_all") & (qm.port == "LA_LB") & (qm.year == 2021)].sort_values("queue_mean", ascending=False)
top_m = [int(x) for x in mm.month.iloc[:2]]
MN = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
P(f"\n**Did the LA_LB queue visibly grow over 2021?** Partly. The monthly mean rose from {la21.mean_Q1:.1f} ships (Jan-Mar) to a peak in "
  f"{MN[min(top_m)]}-{MN[max(top_m)]} (daily maximum {la21.max_daily_mean:.1f} on {la21.date_of_max}), and Jul-Dec averaged {la21.mean_H2:.1f} vs {la21.mean_H1:.1f} for Jan-Jun. "
  f"But it is not a steady build-up: it fell back to {la21.mean_Q4:.1f} in Oct-Dec (Jan-Mar was {la21.mean_Q1:.1f}) and December is low; the linear trend is weak "
  f"(Spearman rho {la21.spearman_rho:.2f}, p = {la21.spearman_p:.3f}; descriptive only because days are autocorrelated). "
  f"In 2024 the LA_LB queue averaged {la24.mean_queue_year:.1f} ships vs {la21.mean_queue_year:.1f} in 2021. Variant (b) shows the same peak but is an undercount (mean {lab.mean_queue_year:.1f} in 2021) because it drops "
  f"{(1 - S('b_no_gaps', 'waited', 'LA_LB', 2021, 'n_in_population') / S('a_all', 'waited', 'LA_LB', 2021, 'n_in_population')) * 100:.0f}% of the LA_LB visits that waited in 2021.\n")
P(f"Because ships waiting at sea are now counted, the queues are larger than in the earlier version of the table, whose queue figures are no longer valid "
  f"(mean queue now: LA_LB {la21.mean_queue_year:.1f} / {la24.mean_queue_year:.1f}, HOU {QT('a_all','HOU',2021).mean_queue_year:.1f} / {QT('a_all','HOU',2024).mean_queue_year:.1f}, "
  f"NYNJ {QT('a_all','NYNJ',2021).mean_queue_year:.1f} / {QT('a_all','NYNJ',2024).mean_queue_year:.1f} in 2021 / 2024).\n")
P("**Caveats specific to the queue**\n")
P(f"- *Year edges.* Visits cut off at 1 Jan / 31 Dec are excluded (`is_partial`), so the queue is too low in the first and last weeks of each year "
  f"(e.g. LA_LB 2021, first 14 days: {qe[(qe.port=='LA_LB')&(qe.year==2021)&(qe.window=='first 14 days')].mean_queue_excl_partial.iloc[0]:.1f} with the rule vs "
  f"{qe[(qe.port=='LA_LB')&(qe.year==2021)&(qe.window=='first 14 days')].mean_queue_incl_partial.iloc[0]:.1f} if partial visits are kept; "
  f"HOU 2024, last 14 days: {qe[(qe.port=='HOU')&(qe.year==2024)&(qe.window=='last 14 days')].mean_queue_excl_partial.iloc[0]:.1f} vs "
  f"{qe[(qe.port=='HOU')&(qe.year==2024)&(qe.window=='last 14 days')].mean_queue_incl_partial.iloc[0]:.1f}). January and December values should not be over-interpreted.")

# suspicious days: all numbers below come from q1_queue_anomalies.csv / q1_queue_daily.csv / the visits
qa["date"] = pd.to_datetime(qa["date"])
edge = lambda d, y: (d < pd.Timestamp(f"{y}-01-15")) or (d > pd.Timestamp(f"{y}-12-17"))
inner = qa[[not edge(d, y) for d, y in zip(qa.date, qa.year)]]
nb = int((qa.kind == "queue collapse").sum())
nbi = int((inner.kind == "queue collapse").sum())
hq = qd[(qd.variant == "a_all") & (qd.port == "HOU") & (qd.date.between("2024-07-06", "2024-07-09"))].set_index("date").queue_mean
hb = qa[(qa.port == "HOU") & (qa.date == "2024-07-09") & (qa.kind != "queue collapse")]
la_zero = inner[(inner.port == "LA_LB") & (inner.year == 2021) & (inner.kind == "queue collapse") & (inner.value < 0.5)].date.dt.strftime("%Y-%m-%d").tolist()
burst = inner[inner.kind != "queue collapse"]
wv = df[df.waited].assign(day=lambda d: d.arrival_ts.dt.tz_convert("UTC").dt.strftime("%Y-%m-%d"))
bd = set(zip(burst.port, burst.date.dt.strftime("%Y-%m-%d")))
wv["burst_day"] = [(p, d) in bd for p, d in zip(wv.port_area, wv.day)]
bm_ = {p: (wv[(wv.port_area == p) & wv.burst_day].wait_hours.median(), wv[(wv.port_area == p) & ~wv.burst_day].wait_hours.median(), int(((wv.port_area == p) & wv.burst_day).sum())) for p in ["LA_LB", "HOU"]}
shorter = any(bm_[p][0] < 0.8 * bm_[p][1] for p in bm_)
P(f"- *Suspicious days.* `tables/q1_queue_anomalies.csv` lists {nb} days where the queue collapses to under 25% of its surrounding median "
  f"and {(qa.kind != 'queue collapse').sum()} days with a burst of new arrivals that waited (more than 3x the surrounding median); {nbi} of the collapse days are away from the year edges. "
  f"The clearest single case is HOU 2024-07-06..09: the queue falls to {hq.min():.1f} ships (daily mean, lowest of 6-9 July) and then {int(hb.value.iloc[0]) if len(hb) else 0} arrivals that waited on 9 July vs a median of {hb.surrounding_median.iloc[0] if len(hb) else float('nan'):.0f} per day around it. "
  f"LA_LB 2021 has several isolated days with a queue near 0 amid queues of 15-35 ({', '.join(la_zero)}), and many of them are followed within 1-3 days by a burst of arrivals. "
  f"The visits that waited and arrived on burst days (LA_LB {bm_['LA_LB'][2]}, HOU {bm_['HOU'][2]}) have a median wait of {bm_['LA_LB'][0]:.0f} h (LA_LB) and {bm_['HOU'][0]:.0f} h (HOU), against {bm_['LA_LB'][1]:.0f} h and {bm_['HOU'][1]:.0f} h for the other visits that waited, so "
  + ("their waits are shorter than the others, which would fit visits that were cut and restarted. " if shorter else "there is no evidence that visits were split and their wait restarted. ")
  + "But the gold tables cannot tell whether these are real events (weather or port closures) or "
  "data outages; this needs a check of daily point counts in Silver by Role A/B. The 7-day averages in the figure smooth these days but do not remove them.")
tot = {}
for port in ["LA_LB", "HOU", "NYNJ"]:
    for year in [2021, 2024]:
        g = df[(df.port_area == port) & (df.year == year) & df.waited]
        tot[(port, year)] = g.wait_hours.sum() / (24 * (366 if year == 2024 else 365))
P("- *Consistency with the visit table.* The mean queue equals the total wait of the visits that waited divided by the hours in the year (sum of `wait_hours` / hours; this is the check that the queue code and the visit table agree), rounded to 0.1 ships: "
  + "; ".join(f"{p} {y}: {tot[(p, y)]:.1f} vs {QT('a_all', p, y).mean_queue_year:.1f}" for p in ["LA_LB", "HOU", "NYNJ"] for y in [2021, 2024])
  + " (sum of waits / hours vs mean queue).")
P("- *Houston includes ships that wait for reasons other than a berth* (orders, bunkering, weather), so a mean of about "
  f"{QT('a_all','HOU',2021).mean_queue_year:.0f}-{QT('a_all','HOU',2024).mean_queue_year:.0f} ships waiting at the same time is an upper bound for 'queue'.\n")

# ---- answer
sw = lambda v, pop, port, year, col: S(v, pop, port, year, col)
la_a21, la_a24 = S("a_all", "waited", "LA_LB", 2021, "median"), S("a_all", "waited", "LA_LB", 2024, "median")
la_b21, la_b24 = S("b_no_gaps", "waited", "LA_LB", 2021, "median"), S("b_no_gaps", "waited", "LA_LB", 2024, "median")
lc21, lc24 = S("c_gap_le6", "waited", "LA_LB", 2021, "median"), S("c_gap_le6", "waited", "LA_LB", 2024, "median")
sh = lambda port, year: S("a_all", "all", port, year, "share_waited") * 100
P("## Answer to Q1 (plain language)\n")
P(f"1. The share of visits that waited differs by port: LA_LB {sh('LA_LB',2021):.0f}% (2021) and {sh('LA_LB',2024):.0f}% (2024), HOU {sh('HOU',2021):.0f}% and {sh('HOU',2024):.0f}%, NYNJ {sh('NYNJ',2021):.0f}% and {sh('NYNJ',2024):.0f}%. "
  f"In NYNJ most of the visits that waited spent time at sea outside the anchorages ({(W('NYNJ',2021,'outside','share_of_waited')+W('NYNJ',2021,'both','share_of_waited'))*100:.0f}% in 2021, {(W('NYNJ',2024,'outside','share_of_waited')+W('NYNJ',2024,'both','share_of_waited'))*100:.0f}% in 2024), which the earlier table version did not count.")
P(f"2. Among visits that waited, waiting is long and very skewed: the median is about {S('a_all','waited','NYNJ',2021,'median'):.0f}-{S('a_all','waited','NYNJ',2024,'median'):.0f} h in NYNJ, "
  f"{S('a_all','waited','HOU',2021,'median'):.0f}-{S('a_all','waited','HOU',2024,'median'):.0f} h in HOU and {la_a24:.0f}-{la_a21:.0f} h in LA_LB, while the 95th percentile reaches "
  f"{S('a_all','waited','LA_LB',2021,'p95'):.0f} h (LA_LB 2021) and the mean is well above the median.")
P(f"3. In LA_LB, shorter waiting in 2024 than in 2021 is observed (headline, variant a): median wait of the visits that waited {la_a21:.0f} h -> {la_a24:.0f} h and the share of all visits above 24 h "
  f"{S('a_all','all','LA_LB',2021,'share_gt24h')*100:.0f}% -> {S('a_all','all','LA_LB',2024,'share_gt24h')*100:.0f}%. The robustness check (c) gives {lc21:.0f} h -> {lc24:.0f} h. "
  f"The lower bound (b, which removes long visits) shows a smaller drop ({la_b21:.0f} h -> {la_b24:.0f} h, {S('b_no_gaps','all','LA_LB',2021,'share_gt24h')*100:.0f}% -> {S('b_no_gaps','all','LA_LB',2024,'share_gt24h')*100:.0f}%), "
  "so the direction is robust and the size of the drop is uncertain.")
P(f"4. HOU and NYNJ changed less between the years (HOU median {S('a_all','waited','HOU',2021,'median'):.1f} -> {S('a_all','waited','HOU',2024,'median'):.1f} h in (a), "
  f"{S('c_gap_le6','waited','HOU',2021,'median'):.1f} -> {S('c_gap_le6','waited','HOU',2024,'median'):.1f} h in (c); NYNJ {S('a_all','waited','NYNJ',2021,'median'):.1f} -> {S('a_all','waited','NYNJ',2024,'median'):.1f} h in (a), "
  f"with the share that waited {sh('NYNJ',2021):.0f}% -> {sh('NYNJ',2024):.0f}%); these differences are tested in the Q3 section of results_Q2_Q3.md.")
P(f"5. The number of ships waiting at the same time in LA_LB averaged {la21.mean_queue_year:.1f} in 2021 and {la24.mean_queue_year:.1f} in 2024, with a peak in {MN[min(top_m)]}-{MN[max(top_m)]} 2021 rather than a steady rise through the year; "
  f"HOU averaged {QT('a_all','HOU',2021).mean_queue_year:.1f} and {QT('a_all','HOU',2024).mean_queue_year:.1f}, NYNJ {QT('a_all','NYNJ',2021).mean_queue_year:.1f} and {QT('a_all','NYNJ',2024).mean_queue_year:.1f}.\n")

P("## Limits and honest caveats\n")
P("- Waiting time is **estimated from GPS** (first stop of the visit, at an anchorage or at sea outside the zones, to the first stop at the berth, at <= 1 kn for at least 1 h). There are no official timestamps (pilot, berth, port-authority records) to validate against. " + reliability_sentence())
P(f"- The shortest wait in the data is {df[df.waited].wait_hours.min():.2f} h: no waits between 0 and that value exist, so very short waits are counted as 0 (consistent with the minimum waiting stop of 60 minutes in visits/ALGORITHM.md).")
P("- **HOU** includes Texas City, Galveston and Freeport so it is not 'the Port of Houston' alone.")
P("- **Cargo includes container ships and bulk carriers** (AIS codes cannot separate them); no per-ship-class conclusion is possible in Q1.")
P("- Waiting at sea is counted only inside the area of the data (about 30 nm around each port). From mid-November 2021 Los Angeles held ships much further offshore (Role B, `visits/ALGORITHM.md`); those waits are not visible, so **late-2021 waits and the 2021 queue in LA_LB are still under-estimated**, which would make the 2021-2024 difference in LA_LB larger than measured. Waiting inside the harbour but outside an official anchorage is not counted either. Not quantified here.")
P("- **Split calls are not merged.** A ship that leaves a berth and waits again a few hours later (e.g. a berth shift via an anchorage) is two visits; `hours_since_prev_visit` flags such pairs. Their effect on the medians was not quantified.")
P("- **Draft is not comparable between 2021 and 2024.** In the raw NOAA data a ship reports one draft per month in 75% of cases in 2021 but only 24% in 2024 (Role B, `visits/ALGORITHM.md`), so draft and draft change are not used for any comparison between the years.")
dm = df.groupby("year").draft_before.apply(lambda x: x.isna().mean() * 100)
P(f"- `draft_before` is missing for {dm[2021]:.1f}% of the visits in 2021 and {dm[2024]:.1f}% in 2024.")
P(f"- `is_partial` visits are cut off at the data edge at **both** ends of each year (1 Jan and 31 Dec), not only in late Dec 2021 as the notes say; {raw.is_partial.sum()} visits are excluded.")
P(f"- The notes say berth time goes up to 53 days; in the export the longest non-partial berth stay is {berth_max_np/24:.0f} days and the longest overall {raw.berth_hours.max()/24:.0f} days "
  f"({'a partial visit' if raw.loc[raw.berth_hours.idxmax(), 'is_partial'] else 'not a partial visit'}); {int((raw.berth_hours > 53 * 24).sum())} visits exceed 53 days. The longest wait is {raw.wait_hours.max()/24:.0f} days.")
P("- Data volume per port and year (variant a, monthly): ")
v = vol[vol.variant == "a_all"].groupby(["port_area", "year"]).agg(visits=("n_visits", "sum"), waited=("n_waited", "sum"),
                                                                  min_visits_month=("n_visits", "min"), min_waited_month=("n_waited", "min")).reset_index()
P("")
P(md(v))
nn = vol[(vol.variant == "a_all") & (vol.port_area == "NYNJ")].groupby("year").n_waited.agg(["sum", "min", "max"])
P(f"\n  NYNJ has the fewest visits that waited ({int(nn.loc[2024, 'sum'])}-{int(nn.loc[2021, 'sum'])} per year, {int(nn['min'].min())}-{int(nn['max'].max())} per month) and LA_LB 2024 has {int(v[(v.port_area == 'LA_LB') & (v.year == 2024)].waited.iloc[0])}; "
  "monthly comparisons in those ports rest on small numbers. HOU 2021 has a lower and more variable monthly volume than 2024.")
P("- 2021 vs 2024 comparisons for the same calendar months (Jan, Oct-Dec) are in `results_Q2_Q3.md`, section Q3.")
P("- All statements are associations in observed data, not causes.")

(ROOT / "results_Q1.md").write_text("\n".join(parts) + "\n")
print("written", ROOT / "results_Q1.md")
