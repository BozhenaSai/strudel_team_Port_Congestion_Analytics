"""Task 7 (short): draft_before vs draft_after, and berth_hours vs vessel length.

Population: ALL visits (waited or not) with the stated field(s) present; is_partial excluded, Cargo/Tanker.
berth_hours is the WINSORIZED value berth_hours_w (cap = 99th percentile, see common.py). Rank statistics (Spearman, medians) do not
depend on the cap; it matters only for means.
Draft status (my choice of threshold, stated in the report): draft_after - draft_before < -0.5 m = "draft decreased" (cargo discharged),
> +0.5 m = "draft increased" (cargo loaded), otherwise "no clear change".
Outputs: tables/q7_draft_*.csv, q7_berth_*.csv; figures/q7_draft_change.png, q7_berth_vs_length.png; section task7 in results_Q2_Q3.md
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import spearmanr, wilcoxon

from common import (MIN_WAITED, PORT_COLORS, PORTS, YEARS, boot_ci, load_visits, save_fig, save_table, setup_matplotlib, variant,
                    write_section)

setup_matplotlib()
df = load_visits()
THR = 0.5  # metres
LEN_BINS = [0, 150, 200, 250, 300, np.inf]
LEN_LABELS = ["<150 m", "150-199 m", "200-249 m", "250-299 m", ">=300 m"]  # same classes as Q2
pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 200)

# ---------------------------------------------------------------- draft
d = df.copy()
d["both"] = d.draft_before.notna() & d.draft_after.notna()
cov = d.groupby(["port_area", "year"]).agg(visits=("visit_id", "size"), with_both_drafts=("both", "sum")).reset_index()
cov["share_%"] = (cov.with_both_drafts / cov.visits * 100).round(1)
tot = d.groupby("year").agg(visits=("visit_id", "size"), with_both_drafts=("both", "sum")).reset_index()
tot["share_%"] = (tot.with_both_drafts / tot.visits * 100).round(1)
print(cov.to_string(index=False), "\n", tot.to_string(index=False))

D = d[d.both].copy()
D["delta"] = D.draft_after - D.draft_before
D["status"] = np.select([D.delta < -THR, D.delta > THR], ["decreased", "increased"], "no clear change")
D["status_1m"] = np.select([D.delta < -1.0, D.delta > 1.0], ["decreased", "increased"], "no clear change")
rows = []
for (port, vt), g in D.groupby(["port_area", "vessel_type"]):
    for year, gy in list(g.groupby("year")) + [("both years", g)]:
        w = wilcoxon(gy.delta) if len(gy) > 10 and (gy.delta != 0).any() else None
        rows.append(dict(port=port, vessel_type=vt, year=year, n_visits_with_both_drafts=len(gy), median_before=gy.draft_before.median(),
                         median_after=gy.draft_after.median(), median_delta_m=gy.delta.median(),
                         pct_decreased=(gy.status == "decreased").mean() * 100, pct_increased=(gy.status == "increased").mean() * 100,
                         pct_no_change=(gy.status == "no clear change").mean() * 100,
                         pct_decreased_1m=(gy.status_1m == "decreased").mean() * 100, pct_increased_1m=(gy.status_1m == "increased").mean() * 100,
                         wilcoxon_p=None if w is None else w.pvalue))
dr = pd.DataFrame(rows)
save_table(dr.round(4), "q7_draft_by_port_type.csv")
save_table(cov, "q7_draft_coverage.csv")
allp = D.groupby("status").size().div(len(D)).mul(100)
print(dr.round(2).to_string(index=False))
print("overall", len(D), allp.round(1).to_dict(), " exact zero delta:", (D.delta == 0).mean().round(3), " draft ranges:", D.draft_before.min(), D.draft_before.max())

# ---------------------------------------------------------------- berth vs length
B = variant(df, "a_all").dropna(subset=["length"]).copy()
B["length_class"] = pd.cut(B.length, LEN_BINS, right=False, labels=LEN_LABELS)
brow = []
for vname in ["a_all", "c_gap_le6"]:
    BV = variant(df, vname).dropna(subset=["length"])
    for scope, g in [("ALL", BV)] + [(p, BV[BV.port_area == p]) for p in PORTS] + [(f"ALL {t}", BV[BV.vessel_type == t]) for t in ["Cargo", "Tanker"]]:
        rho, p = spearmanr(g.length, g.berth_hours_w)
        brow.append(dict(variant=vname, scope=scope, n=len(g), spearman_rho=rho, p=p))
bs = pd.DataFrame(brow)
save_table(bs.round(4), "q7_berth_spearman.csv")
print(bs.round(3).to_string(index=False))

mrow = []
for scope in ["ALL"] + PORTS:
    g = B if scope == "ALL" else B[B.port_area == scope]
    for lc in LEN_LABELS:
        x = g[g.length_class == lc].berth_hours_w.values
        if len(x) >= MIN_WAITED:
            lo, hi = boot_ci(x, "median")
            mrow.append(dict(scope=scope, length_class=lc, n=len(x), median_berth_h=np.median(x), ci_lo=lo, ci_hi=hi,
                             median_berth_untrimmed=g[g.length_class == lc].berth_hours.median()))
bm = pd.DataFrame(mrow)
save_table(bm.round(3), "q7_berth_by_length.csv")
print(bm.round(1).to_string(index=False))

# berth hours by draft status (both drafts present)
bd = D.groupby(["status"]).agg(n=("visit_id", "size"), median_berth_h=("berth_hours_w", "median")).reset_index()
bd_port = D.groupby(["port_area", "status"]).agg(n=("visit_id", "size"), median_berth_h=("berth_hours_w", "median")).reset_index()
save_table(bd_port.round(2), "q7_berth_by_draft_status.csv")
print(bd.round(1).to_string(index=False)); print(bd_port.round(1).to_string(index=False))

# ---------------------------------------------------------------- figures
fig, axes = plt.subplots(2, 3, figsize=(14, 6.5), sharex=True)
bins = np.arange(-10, 10.01, 0.5)
for r, vt in enumerate(["Cargo", "Tanker"]):
    for k, port in enumerate(PORTS):
        ax = axes[r, k]
        c = PORT_COLORS[port]
        for year, kw in [(2021, dict(histtype="step", ls="--", lw=2, color=c)), (2024, dict(histtype="stepfilled", alpha=0.45, color=c, ec=c, lw=1.2))]:
            x = D[(D.port_area == port) & (D.vessel_type == vt) & (D.year == year)].delta.clip(-10, 10)
            ax.hist(x, bins=bins, weights=np.full(len(x), 100 / max(len(x), 1)), label=f"{year} (n={len(x)})", **kw)
        ax.axvline(0, color="#444444", lw=1)
        ax.axvspan(-THR, THR, color="#999999", alpha=0.15, lw=0)
        ax.set_title(f"{port} - {vt}", loc="left", color=c, fontweight="bold", fontsize=10)
        ax.legend(fontsize=8)
        if k == 0:
            ax.set_ylabel("Share of visits (%)")
        if r == 1:
            ax.set_xlabel("draft_after - draft_before (m; clipped at +-10 m)")
fig.suptitle(f"Draft change over the visit (visits with both drafts). Left of 0 = draft decreased (unloaded), right = increased (loaded); grey = +-{THR} m 'no clear change'", fontsize=11)
fig.tight_layout()
save_fig(fig, "q7_draft_change.png")
plt.close(fig)

fig, axes = plt.subplots(2, 3, figsize=(14, 7), sharex=True)
for k, port in enumerate(PORTS):
    c = PORT_COLORS[port]
    g = B[B.port_area == port]
    ax = axes[0, k]
    hb = ax.hexbin(g.length, g.berth_hours_w, gridsize=30, bins="log", cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list("p", ["#ffffff", c]), mincnt=1, extent=(50, 400, 0, g.berth_hours_w.max()))
    rho = bs[(bs.variant == "a_all") & (bs.scope == port)].spearman_rho.iloc[0]
    ax.set_title(f"{port}  (Spearman rho = {rho:.2f}, n = {len(g)})", loc="left", color=c, fontweight="bold", fontsize=10)
    if k == 0:
        ax.set_ylabel("Berth time, winsorized at p99 (hours)")
    ax.set_xlabel("Vessel length (m)")
    ax = axes[1, k]
    for vt, mk, ls in [("Cargo", "s", "-"), ("Tanker", "o", "--")]:
        xs, ms, los, his = [], [], [], []
        for i, lc in enumerate(LEN_LABELS):
            x = g[(g.length_class == lc) & (g.vessel_type == vt)].berth_hours_w.values
            if len(x) >= MIN_WAITED:
                lo, hi = boot_ci(x, "median")
                xs.append(i); ms.append(np.median(x)); los.append(lo); his.append(hi)
        ax.errorbar(xs, ms, yerr=[np.array(ms) - los, np.array(his) - ms], fmt=mk + ls, color=c, capsize=3, ms=6, mfc=c if vt == "Cargo" else "white", label=vt)
    ax.set_xticks(range(len(LEN_LABELS)), LEN_LABELS, fontsize=8)
    ax.set_ylim(bottom=0)
    ax.legend(title="vessel type")
    if k == 0:
        ax.set_ylabel("Median berth time (hours)\n(95% bootstrap CI; classes with n >= 30)")
    ax.set_xlabel("Length class")
fig.suptitle("Berth time vs vessel length (all visits, variant a). Top: density (log colour scale); bottom: median by length class and vessel type", fontsize=11)
fig.tight_layout()
save_fig(fig, "q7_berth_vs_length.png")
plt.close(fig)

# ---------------------------------------------------------------- report
def row(port, vt, year="both years"):
    return dr[(dr.port == port) & (dr.vessel_type == vt) & (dr.year.astype(str) == str(year))].iloc[0]


def sp(scope, v="a_all"):
    return bs[(bs.variant == v) & (bs.scope == scope)].iloc[0]


dr_md = dr[dr.year != "both years"].assign(**{c: dr[c].round(1) for c in ["median_before", "median_after", "median_delta_m", "pct_decreased", "pct_increased", "pct_no_change"]})
dr_md = dr_md[["port", "vessel_type", "year", "n_visits_with_both_drafts", "median_before", "median_after", "median_delta_m", "pct_decreased", "pct_increased", "pct_no_change"]]
dr_md.columns = ["port", "vessel type", "year", "visits with both drafts", "median draft before (m)", "median draft after (m)", "median change (m)", "% decreased (> 0.5 m)", "% increased (> 0.5 m)", "% no clear change"]
cov_md = cov.rename(columns={"port_area": "port", "with_both_drafts": "visits with both drafts", "share_%": "share of visits (%)"})
b_md = bm.assign(**{"median berth h (95% CI)": [f"{r.median_berth_h:.1f} ({r.ci_lo:.1f}-{r.ci_hi:.1f})" for r in bm.itertuples()]})[["scope", "length_class", "n", "median berth h (95% CI)"]]
b_md = b_md.pivot(index="length_class", columns="scope", values="median berth h (95% CI)").reindex(LEN_LABELS).fillna("(n < 30)")[["ALL"] + PORTS].reset_index()
bs_md = bs.pivot(index="scope", columns="variant", values="spearman_rho").round(2).reset_index().rename(columns={"a_all": "rho (a)", "c_gap_le6": "rho (c)"})
bs_md["n (a)"] = [int(sp(s_)["n"]) for s_ in bs_md.scope]

low = [(p, y) for p, y in zip(cov.port_area, cov.year)]
cmin = cov.loc[cov["share_%"].idxmin()]
cmax = cov.loc[cov["share_%"].idxmax()]
bd_md = bd_port.assign(median_berth_h=bd_port.median_berth_h.round(1)).rename(columns={"port_area": "port", "n": "visits", "median_berth_h": "median berth h (winsorized)"})

eq = D.groupby("year").apply(lambda x: (x.draft_before == x.draft_after).mean() * 100)
medb = D.groupby("year").draft_before.median()
big = df[(df.port_area == "LA_LB") & (df.length >= 300)]
txt = f"""## Task 7 - Draft and berth (short version)

**Population: ALL visits (waited or not)** that have the stated fields; is_partial excluded, Cargo/Tanker. Berth time = `berth_hours_w` (winsorized at the 99th percentile, {df.attrs['berth_cap_hours']:.0f} h); medians and Spearman correlations do not depend on the cap.

### Draft before vs after: how many visits have both?

Visits with both `draft_before` and `draft_after`: **{tot.loc[tot.year == 2021, 'with_both_drafts'].iloc[0]:,} of {tot.loc[tot.year == 2021, 'visits'].iloc[0]:,} in 2021 ({tot.loc[tot.year == 2021, 'share_%'].iloc[0]}%) and {tot.loc[tot.year == 2024, 'with_both_drafts'].iloc[0]:,} of {tot.loc[tot.year == 2024, 'visits'].iloc[0]:,} in 2024 ({tot.loc[tot.year == 2024, 'share_%'].iloc[0]}%)**
({len(D):,} in total). By port and year:

{cov_md.to_markdown(index=False)}

Coverage is lowest for {cmin.port_area} {int(cmin.year)} ({cmin['share_%']}%) and highest for {cmax.port_area} {int(cmax.year)} ({cmax['share_%']}%). The draft is a field entered by the crew in the AIS message, not measured, and is often not updated; the Role A notes say it is filled in only for part of the raw positions.
Visits without both drafts may differ systematically from those with both, so the results below describe the visits with both drafts, not all visits.

### Did the draft change during the visit?

Status uses my threshold of 0.5 m (sensitivity: the 1 m version is in `tables/q7_draft_by_port_type.csv`): draft decreased = ship probably unloaded, increased = ship probably loaded. Shown per year (the two years behave very differently, see below); pooled rows and Wilcoxon signed-rank p-values are in the CSV.

{dr_md.to_markdown(index=False)}

**Warning - the two years are not comparable for draft.** In 2021 {eq[2021]:.0f}% of the visits have exactly the same draft before and after, in 2024 only {eq[2024]:.0f}%, and the median `draft_before` is {medb[2021]:.1f} m in 2021 vs {medb[2024]:.1f} m in 2024. The share of visits with a clear draft change is several times higher in 2024 in every port and type.
Role B traced this to the raw NOAA data (`visits/ALGORITHM.md`, section 6, and `visits/REVIEW_FIXES.md`): in 2021 a ship reports one draft for a whole month in 75% of cases, in 2024 in only 24% of cases (median draft 11.8 m against 9.1 m), already in `bronze_ais`. Draft changes in 2021 are therefore under-reported, and **draft and draft change are not comparable between the two years**. This is a property of the source data, not a real difference in cargo operations, and it is not corrected here; the numbers for each year are descriptive only. These figures of Role B were not recomputed in this analysis.

Overall, {allp.get('decreased', 0):.1f}% of the {len(D):,} visits show a draft decrease, {allp.get('increased', 0):.1f}% an increase and {allp.get('no clear change', 0):.1f}% no clear change; {(D.delta == 0).mean() * 100:.1f}% have exactly the same draft before and after.

### Berth time vs vessel length (all visits with a known length, variant a)

Spearman correlation between length and winsorized berth time (variant a headline, c robustness):

{bs_md.to_markdown(index=False)}

Median berth time (hours, bootstrap 95% CI) by length class (same classes as Q2):

{b_md.to_markdown(index=False)}

Median berth time by draft status (visits with both drafts, winsorized):

{bd_md.to_markdown(index=False)}

Figures: `figures/q7_draft_change.png` (histogram of the draft change by port, vessel type and year), `figures/q7_berth_vs_length.png` (density of berth time vs length per port; median by length class and vessel type).

### Answer (plain language; associations only)

1. **Draft is available for about {len(D) / len(d) * 100:.0f}% of the visits** ({tot.loc[tot.year == 2021, 'share_%'].iloc[0]}% in 2021, {tot.loc[tot.year == 2024, 'share_%'].iloc[0]}% in 2024), so any loaded/unloaded analysis covers only that part and the 2021 sample is somewhat smaller.
2. **The draft change is not usable across years** (see the warning: {eq[2021]:.0f}% unchanged in 2021 vs {eq[2024]:.0f}% in 2024). Within 2024 the pattern is {'consistent' if row('LA_LB','Cargo','2024').pct_decreased > row('LA_LB','Cargo','2024').pct_increased else 'not consistent'} with ships unloading in LA_LB (cargo: {row('LA_LB','Cargo','2024').pct_decreased:.0f}% decreased vs {row('LA_LB','Cargo','2024').pct_increased:.0f}% increased) and loading in HOU (tankers: {row('HOU','Tanker','2024').pct_increased:.0f}% increased vs {row('HOU','Tanker','2024').pct_decreased:.0f}% decreased); this is an interpretation, not a verified cargo status. In 2021 most visits show no change at all.
3. **Longer ships spend longer at berth**: Spearman rho {sp('ALL').spearman_rho:.2f} for all ports, {sp('LA_LB').spearman_rho:.2f} in LA_LB, {sp('HOU').spearman_rho:.2f} in HOU, {sp('NYNJ').spearman_rho:.2f} in NYNJ (variant c: {sp('ALL', 'c_gap_le6').spearman_rho:.2f} overall). The association is {'weak' if abs(sp('ALL').spearman_rho) < 0.3 else 'moderate'} and port-dependent (see the medians by length class); it does not tell which of size, ship type or cargo operation is behind it. **Surprising value to check:** in LA_LB ships of 300 m or more (n = {len(big):,}; {(big.vessel_type == 'Cargo').mean() * 100:.0f}% cargo) have a median berth time of {big.berth_hours.median():.0f} h ({big.berth_hours.median() / 24:.1f} days) and {(big.n_berth_stops == 1).mean() * 100:.0f}% of them have a single berth stop, so it is not caused by several stops; it was not examined in the reliability check of 30 visits (is the berth zone catching ships that are still working elsewhere, or really long stays?).

### Limitations (Task 7)

- Draft is not comparable between 2021 and 2024 (source data, see the warning above); any difference between the years in draft or draft change is not evidence about cargo operations.
- Draft is crew-entered, often not updated and missing for part of the visits; "loaded / unloaded" is inferred from a change of at least 0.5 m and is not a verified cargo status. Which direction counts as loading depends on whether the port is an import or export port for that cargo.
- `berth_hours` is the total time of the berth stops (visits/ALGORITHM.md; shifting between berths is not counted), so lay-ups and repairs are included; winsorizing at the 99th percentile limits but does not remove their influence on means.
- Container ships and bulk carriers cannot be separated; HOU includes Texas City, Galveston and Freeport; length is AIS-reported (missing for {df.length.isna().mean() * 100:.1f}% of visits).
- Correlations and group medians are marginal associations; visits are not independent (same vessel returns, same weeks), so intervals are optimistic.
"""
write_section("task7_draft_berth", txt)
print("section task7 written")
