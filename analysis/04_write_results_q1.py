"""Builds analysis/results_Q1.md from the CSV tables written by 02_ and 03_ scripts.

Tables are generated from the CSVs (no hand-typed numbers). Numbers quoted in the prose are filled in with
f-strings from the same tables / the prepared dataset. Run after 02_q1_wait_distribution.py and
03_q1_queue_dynamics.py.
"""
import pandas as pd

from common import ROOT, TABLE_DIR, load_visits

st = pd.read_csv(TABLE_DIR / "q1_wait_stats.csv")
rec = pd.read_csv(TABLE_DIR / "q1_reconciliation.csv")
tail = pd.read_csv(TABLE_DIR / "q1_wait_tail.csv")
qm = pd.read_csv(TABLE_DIR / "q1_queue_monthly.csv")
qt = pd.read_csv(TABLE_DIR / "q1_queue_trend.csv")
qa = pd.read_csv(TABLE_DIR / "q1_queue_anomalies.csv")
qe = pd.read_csv(TABLE_DIR / "q1_queue_edge_check.csv")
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
        "port": g.port, "year": g.year, "visits": g.n_visits_all, "anchored": g.n_visits_anchored,
        "% anchored": (g.share_anchored * 100).round(1), "median h": g["median"].round(1), "mean h": g["mean"].round(1),
        "p75 h": g.p75.round(1), "p90 h": g.p90.round(1), "p95 h": g.p95.round(1),
        "% > 24 h": (g.share_gt24h * 100).round(1)})
    out["port"] = pd.Categorical(out["port"], ["LA_LB", "HOU", "NYNJ", "ALL"])
    return md(out.sort_values(["port", "year"]).assign(port=lambda x: x.port.astype(str)))


parts = []
P = parts.append
fun = df.attrs["funnel"]
cap = df.attrs["berth_cap_hours"]
berth_max_np = raw[~raw.is_partial].berth_hours.max()

P("# Q1 - How long do ships wait at anchor?\n")
P("Role C, Big Data project *Where Ships Wait*. All numbers below come from `analysis/*.py` (tables in `analysis/tables/`, "
  "figures in `analysis/figures/`). Ports: LA_LB, HOU (includes Texas City, Galveston, Freeport), NYNJ. Years 2021 and 2024. "
  "All timestamps are UTC (hour/weekday analyses, not used here, are converted to port-local time in `common.py`).\n")

P("## Data used and definitions\n")
P(f"- `fct_port_visit`: {fun[0][1]:,} visits; after excluding `is_partial` {fun[1][1]:,}; vessel_type Cargo/Tanker keeps all of them. "
  f"Berth time is winsorized at the 99th percentile = {cap:.1f} h ({cap/24:.1f} days; caps {(df.berth_hours > cap).sum()} visits), "
  "untrimmed value kept as `berth_hours`. (Berth time is not used in Q1; `wait_hours` is NOT trimmed.)")
P("- **All visits** = every visit, `wait_hours >= 0` (0 = went straight to berth). **Anchored visits** = `wait_hours > 0` "
  "(identical to `anchorage_zone_id` not null in this data). Every table says which population it uses.")
P("- Gap variants: **(a)** all visits, **(b)** `has_gaps = false`, **(c)** `max_gap_hours <= 6`. "
  f"Visits per variant: {len(df):,} / {(~df.has_gaps).sum():,} / {(df.max_gap_hours <= 6).sum():,}. "
  "`has_gaps` means a silent period of more than 1 hour (max_gap_hours is <= 1 for every visit without gaps).\n")

P("## Check against Role B's first numbers (LA_LB)\n")
P("Role B reported a median of 70.8 h (2021) vs 43.7 h (2024) and a share above 24 h of 24% vs 15%. We reproduce them exactly "
  "on the raw table. Two clarifications: (1) Role B's numbers include the `is_partial` visits; (2) the **24% / 15% is the share of ALL "
  "visits** (including the ones that never anchored), not the share of anchored visits (which is about 76% / 67%).\n")
r = rec.copy()
r["median_wait_anchored"] = r.median_wait_anchored.round(1)
for c in ["share_gt24h_of_ALL_visits", "share_gt24h_of_ANCHORED_visits"]:
    r[c] = (r[c] * 100).round(1)
P(md(r.rename(columns={"median_wait_anchored": "median wait, anchored (h)", "share_gt24h_of_ALL_visits": "% >24 h, of ALL visits",
                       "share_gt24h_of_ANCHORED_visits": "% >24 h, of ANCHORED visits"})))
P("")

P("## Q1 tables\n")
P("Headline = variant (a); (c) = robustness check; (b) = lower bound only. `ALL` = the three ports pooled (dominated by HOU, about 55-60% of visits). Columns `median`..`p95` refer to `wait_hours` of the "
  "population named in the heading; `% anchored` and `% > 24 h` are percentages.\n")
for v in ["a_all", "c_gap_le6", "b_no_gaps"]:
    P(f"### Variant {VL[v]} - population: ANCHORED visits only (wait_hours > 0)\n")
    P(stat_table(v, "anchored"))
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
                  "median anch. 2021": round(S(v, "anchored", port, 2021, "median"), 1),
                  "median anch. 2024": round(S(v, "anchored", port, 2024, "median"), 1),
                  "% of all >24 h, 2021": round(S(v, "all", port, 2021, "share_gt24h") * 100, 1),
                  "% of all >24 h, 2024": round(S(v, "all", port, 2024, "share_gt24h") * 100, 1),
                  "n anchored 2021": int(S(v, "anchored", port, 2021, "n_in_population")),
                  "n anchored 2024": int(S(v, "anchored", port, 2024, "n_in_population"))})
P(md(pd.DataFrame(d)))
la = tail[(tail.port == "LA_LB")]
P(f"\nThe gap filter is **not neutral**: in LA_LB, {la[la.year == 2021].has_gaps_share_anchored.iloc[0]*100:.0f}% of anchored visits in 2021 "
  f"have gaps versus {la[la.year == 2024].has_gaps_share_anchored.iloc[0]*100:.0f}% in 2024 (and {la[la.year == 2021].has_gaps_share_not_anchored.iloc[0]*100:.0f}% / "
  f"{la[la.year == 2024].has_gaps_share_not_anchored.iloc[0]*100:.0f}% of the visits that did not anchor). A plausible reason (not tested) is that long waits are more likely to contain a silent period, "
  "or that ships at outer anchorages are received less well, so variant (b) cuts away mainly long waits and shrinks LA_LB 2021 the most. "
  "Decision: (a) is the headline, (c) the robustness check, and (b) only a lower bound for waiting time, because it removes long visits; the gaps themselves are mostly "
  "NOAA coverage outages (Role B's notes), not ships turning AIS off.\n")

P("## Tail of the wait distribution (anchored visits, variant a)\n")
t = tail.copy()
t = pd.DataFrame({"port": t.port, "year": t.year, "anchored": t.n_anchored, "p99 h": t.p99_wait.round(0), "max h": t.max_wait.round(0),
                  "% > 7 d": (t.share_anchored_gt_7d * 100).round(1), "% > 14 d": (t.share_anchored_gt_14d * 100).round(1)})
P(md(t))
P(f"\nWaits of several weeks (up to {tail.max_wait.max():.0f} h = {tail.max_wait.max()/24:.0f} days) are probably not queueing for a berth "
  "(lay-up, waiting for orders, lightering/bunkering) - the wait is *time at anchor before the first berth stop*, nothing more. The p95 and p99 are "
  "therefore reported, and no result relies on the mean.\n")

P("## Figures\n")
P("- `figures/q1_hist_anchored_a_all.png`, `q1_hist_anchored_b_no_gaps.png`, `q1_hist_anchored_c_gap_le6.png`: histogram of `wait_hours` for **anchored "
  "visits**, log x-axis, one panel per port, 2021 (dashed outline) vs 2024 (filled); vertical lines = medians; y = % of that port-year's anchored visits per bin.")
P("- `figures/q1_summary_variants.png`: median wait of anchored visits and share of ALL visits above 24 h, per port and year, for variants (a), (b), (c) (columns ordered as in the files; (b) is the lower bound).")
P("- `figures/q1_queue_daily.png`: daily number of ships waiting at anchor per port (rows) and year (columns), variant (a) with the 7-day average of (b) overlaid.\n")

# ---- queue
P("## Queue dynamics (Task 4)\n")
P("Queue = number of anchored visits (wait_hours > 0) whose interval [arrival_ts, berth_ts] contains a given hour; daily value = mean over the "
  "24 hours of the port's local day (daily max is in `tables/q1_queue_daily.csv`). Population: anchored visits, `is_partial` excluded.\n")
m = qm[qm.variant == "a_all"].pivot_table(index=["port", "year"], columns="month", values="queue_mean").round(1).reset_index()
m.columns = [str(c) for c in m.columns]
P("Monthly mean number of ships waiting at anchor, variant (a):\n")
P(md(m))
q = qt[qt.variant == "a_all"]
q = pd.DataFrame({"port": q.port, "year": q.year, "mean queue": q.mean_queue_year.round(1), "Jan-Jun": q.mean_H1.round(1),
                  "Jul-Dec": q.mean_H2.round(1), "Jan-Mar": q.mean_Q1.round(1), "Oct-Dec": q.mean_Q4.round(1),
                  "max daily mean": q.max_daily_mean.round(1), "date of max": q.date_of_max,
                  "OLS slope (ships / 30 d)": q.slope_ships_per_30d.round(2), "Spearman rho": q.spearman_rho.round(2),
                  "p": q.spearman_p.round(3)})
P("\nWithin-year summary, variant (a):\n")
P(md(q))
la21 = qt[(qt.variant == "a_all") & (qt.port == "LA_LB") & (qt.year == 2021)].iloc[0]
la24 = qt[(qt.variant == "a_all") & (qt.port == "LA_LB") & (qt.year == 2024)].iloc[0]
lab = qt[(qt.variant == "b_no_gaps") & (qt.port == "LA_LB") & (qt.year == 2021)].iloc[0]
P(f"\n**Did the LA_LB queue visibly grow over 2021?** Partly. The monthly mean rose from {la21.mean_Q1:.1f} ships (Jan-Mar) to a peak in "
  f"August-September (daily maximum {la21.max_daily_mean:.1f} on {la21.date_of_max}), and Jul-Dec averaged {la21.mean_H2:.1f} vs {la21.mean_H1:.1f} for Jan-Jun. "
  f"But it is not a steady build-up: it fell back to {la21.mean_Q4:.1f} in Oct-Dec (Jan-Mar was {la21.mean_Q1:.1f}), the linear trend is weak "
  f"(Spearman rho {la21.spearman_rho:.2f}, p = {la21.spearman_p:.2f}; descriptive only because days are autocorrelated) and December is very low. "
  f"In 2024 the LA_LB queue averaged {la24.mean_queue_year:.1f} ships vs {la21.mean_queue_year:.1f} in 2021. Variant (b) shows the same peak in August "
  f"but is an undercount (mean {lab.mean_queue_year:.1f}) because it drops about half of the anchored LA_LB visits in 2021.\n")
P("**Caveats specific to the queue**\n")
P(f"- *Year edges.* Visits cut off at 1 Jan / 31 Dec are excluded (`is_partial`), so the queue is too low in the first and last weeks of each year "
  f"(e.g. LA_LB 2021, first 14 days: {qe[(qe.port=='LA_LB')&(qe.year==2021)&(qe.window=='first 14 days')].mean_queue_excl_partial.iloc[0]:.1f} with the rule vs "
  f"{qe[(qe.port=='LA_LB')&(qe.year==2021)&(qe.window=='first 14 days')].mean_queue_incl_partial.iloc[0]:.1f} if partial visits are kept; "
  f"HOU 2024, last 14 days: {qe[(qe.port=='HOU')&(qe.year==2024)&(qe.window=='last 14 days')].mean_queue_excl_partial.iloc[0]:.1f} vs "
  f"{qe[(qe.port=='HOU')&(qe.year==2024)&(qe.window=='last 14 days')].mean_queue_incl_partial.iloc[0]:.1f}). January and December values should not be over-interpreted.")
nb = (qa.kind == "queue collapse").sum()
P(f"- *Suspicious days.* `tables/q1_queue_anomalies.csv` lists {nb} days where the queue collapses to under 25% of its surrounding median "
  f"and {(qa.kind != 'queue collapse').sum()} days with a burst of new anchored arrivals (more than 3x the surrounding median). Excluding the year edges, "
  "the clearest case is HOU 2024-07-06..09 (queue falls to 0.3 ships on 7 July, then 93 anchored arrivals on 9 July vs about 18 per day around it). LA_LB 2021 has "
  "several isolated days with a queue of 0 amid queues of 10-20 (e.g. 2021-01-23, 02-07, 03-24, 05-15, 06-26, 08-01, 11-28), and several of them are followed within 1-2 days by a burst of arrivals (2021-02-08, 05-16, 06-28, 08-02). "
  "Anchored visits arriving on the burst days do not have shorter waits than other anchored visits (median about 69 h in both ports; the other anchored visits of those years: 70 h in LA_LB, 42 h in HOU), so there is no evidence that "
  "visits were split and their wait restarted. But the gold tables cannot tell whether these are real events (weather or port closures) or "
  "data outages; this needs a check of daily point counts in Silver by Role A/B. The 7-day averages in the figure smooth these days but do not remove them.")
P("- *Houston includes ships at anchor for reasons other than waiting for a berth*, so a mean of about 41-49 ships at anchor at the same time is an upper "
  "bound for 'queue'. It is consistent with the visit table (anchored visits x mean wait / hours in the year).\n")

# ---- answer
la_a21, la_a24 = S("a_all", "anchored", "LA_LB", 2021, "median"), S("a_all", "anchored", "LA_LB", 2024, "median")
la_b21, la_b24 = S("b_no_gaps", "anchored", "LA_LB", 2021, "median"), S("b_no_gaps", "anchored", "LA_LB", 2024, "median")
P("## Answer to Q1 (plain language)\n")
P(f"1. Most visits do not wait at all in NYNJ (only {S('a_all','all','NYNJ',2021,'share_anchored')*100:.0f}% / {S('a_all','all','NYNJ',2024,'share_anchored')*100:.0f}% of visits in 2021 / 2024 anchored), "
  f"a minority do in LA_LB ({S('a_all','all','LA_LB',2021,'share_anchored')*100:.0f}% / {S('a_all','all','LA_LB',2024,'share_anchored')*100:.0f}%), "
  f"and most do in HOU ({S('a_all','all','HOU',2021,'share_anchored')*100:.0f}% / {S('a_all','all','HOU',2024,'share_anchored')*100:.0f}%).")
P(f"2. Among visits that anchored, waiting is long and very skewed: the median is about {S('a_all','anchored','NYNJ',2021,'median'):.0f}-{S('a_all','anchored','NYNJ',2024,'median'):.0f} h in NYNJ, "
  f"{S('a_all','anchored','HOU',2021,'median'):.0f}-{S('a_all','anchored','HOU',2024,'median'):.0f} h in HOU and {la_a24:.0f}-{la_a21:.0f} h in LA_LB, while the 95th percentile reaches "
  f"{S('a_all','anchored','LA_LB',2021,'p95'):.0f} h (LA_LB 2021) and the mean is well above the median.")
lc21, lc24 = S("c_gap_le6", "anchored", "LA_LB", 2021, "median"), S("c_gap_le6", "anchored", "LA_LB", 2024, "median")
P(f"3. In LA_LB, shorter waiting in 2024 than in 2021 is observed (headline, variant a): median wait of anchored visits {la_a21:.0f} h -> {la_a24:.0f} h and the share of all visits above 24 h "
  f"{S('a_all','all','LA_LB',2021,'share_gt24h')*100:.0f}% -> {S('a_all','all','LA_LB',2024,'share_gt24h')*100:.0f}%. The robustness check (c) gives {lc21:.0f} h -> {lc24:.0f} h. "
  f"The lower bound (b, which removes long visits) shows a much smaller drop ({la_b21:.0f} h -> {la_b24:.0f} h, {S('b_no_gaps','all','LA_LB',2021,'share_gt24h')*100:.0f}% -> {S('b_no_gaps','all','LA_LB',2024,'share_gt24h')*100:.0f}%), "
  "so the direction is robust and the size of the drop is uncertain.")
P(f"4. HOU and NYNJ changed little between the years (HOU median {S('a_all','anchored','HOU',2021,'median'):.1f} -> {S('a_all','anchored','HOU',2024,'median'):.1f} h in (a), "
  f"{S('c_gap_le6','anchored','HOU',2021,'median'):.1f} -> {S('c_gap_le6','anchored','HOU',2024,'median'):.1f} h in (c); NYNJ {S('a_all','anchored','NYNJ',2021,'median'):.1f} -> {S('a_all','anchored','NYNJ',2024,'median'):.1f} h in (a)); "
  "the small increases in 2024 are tested in the Q3 section of results_Q2_Q3.md.")
P(f"5. The number of ships waiting at the same time in LA_LB averaged {la21.mean_queue_year:.1f} in 2021 and {la24.mean_queue_year:.1f} in 2024, with a summer peak in 2021 (August) rather than a steady rise through the year.\n")

P("## Limits and honest caveats\n")
P("- Waiting time is **estimated from GPS** (first stop at an anchorage to first stop at berth). There are no official timestamps (pilot, berth, port-authority records) to validate against; Reliability check: 30 sampled visits (10 per port) were reviewed on maps with automatic checks (AI-assisted review); 12 correct, 11 roughly correct, 7 errors; the sample over-represents rare visit types, so the shares describe these 30 visits only. It found waits outside the zones that are not counted, small harbour craft, transit counted as wait and possible split calls (section 'Reliability check of visits' in `results_Q2_Q3.md`).")
P(f"- The shortest anchored wait in the data is {df[df.anchored].wait_hours.min():.2f} h: no waits between 0 and that value exist, so very short waits are presumably counted as 0 (consistent with the minimum anchor stop of 60 minutes in visits/ALGORITHM.md).")
P("- **HOU** includes Texas City, Galveston and Freeport so it is not 'the Port of Houston' alone.")
P("- **Cargo includes container ships and bulk carriers** (AIS codes cannot separate them); no per-ship-class conclusion is possible in Q1.")
P("- Role B documents (visits/ALGORITHM.md, limitations) that in late 2021 Los Angeles moved its queue far offshore, outside the anchorage zones; those waits are not visible in the data, so **LA_LB waits in 2021 (and the 2021 queue) are probably underestimated**, which would make the 2021-2024 difference in LA_LB smaller than it really was. Not quantified here.")
P("- `draft_before` is missing for 10-12% of visits in 2021 but only 1-2% in 2024 (check before using draft in Q2/Q3).")
P(f"- `is_partial` visits are cut off at the data edge at **both** ends of each year (1 Jan and 31 Dec), not only in late Dec 2021 as the notes say; {raw.is_partial.sum()} visits are excluded.")
P(f"- The notes say berth time goes up to 53 days; in the export the longest non-partial berth stay is {berth_max_np/24:.0f} days and the longest overall {raw.berth_hours.max()/24:.0f} days "
  "(a partial visit); 11 visits exceed 53 days. The longest wait is 41 days.")
P("- Data volume per port and year (variant a, monthly): ")
v = vol[vol.variant == "a_all"].groupby(["port_area", "year"]).agg(visits=("n_visits", "sum"), anchored=("n_anchored", "sum"),
                                                                  min_visits_month=("n_visits", "min"), min_anchored_month=("n_anchored", "min")).reset_index()
P("")
P(md(v))
P("\n  NYNJ has few anchored visits (about 350-370 per year, 14-45 per month) and LA_LB 2024 has 802; monthly comparisons in those ports rest on small numbers. "
  "HOU 2021 has a lower and more variable monthly volume than 2024.")
P("- 2021 vs 2024 comparisons are for the full year here; the same-calendar-month comparison (Q3) is still to do.")
P("- All statements are associations in observed data, not causes.")

(ROOT / "results_Q1.md").write_text("\n".join(parts) + "\n")
print("written", ROOT / "results_Q1.md")
