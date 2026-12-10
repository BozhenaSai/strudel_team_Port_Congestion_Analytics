"""Task 6 / Q2: what is the waiting time of visits that waited associated with?

Population: WAITED visits only (wait_hours > 0), is_partial excluded, Cargo/Tanker, 2021 and 2024 pooled.
Factors: port, vessel type, length class, month, day of week, hour of arrival (hourly and 4-hour blocks).
Day of week, hour and month are the arrival in the PORT'S LOCAL time (common.py).
Scopes: ALL ports pooled, and each port separately (port is confounded with vessel type and length:
HOU is mostly tankers, LA_LB has many large cargo ships).
Variants: (a) all visits [headline], (c) max_gap_hours <= 6 [robustness].
Groups with fewer than 30 waited visits are dropped for that factor/scope (not tested, not drawn).

Tests: Kruskal-Wallis, effect size epsilon squared = H (n + 1) / (n^2 - 1); post-hoc pairwise Mann-Whitney U with Holm correction
inside each factor/scope; 95% percentile-bootstrap CIs for group medians (visit-level resampling).
NOTE: visits that are close in time are correlated, so all p-values and CIs here are optimistic (too small / narrow).

Outputs: tables/q2_kruskal.csv, q2_group_medians.csv, q2_posthoc.csv; figures/q2_*.png
"""
import itertools

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import kruskal

from common import (MIN_WAITED, PORT_COLORS, ALL_COLOR, PORTS, VARIANTS, boot_ci, holm, load_visits, mannwhitney, save_fig,
                    save_table, setup_matplotlib, variant)

setup_matplotlib()
df = load_visits()

LEN_BINS = [0, 150, 200, 250, 300, np.inf]
LEN_LABELS = ["<150 m", "150-199 m", "200-249 m", "250-299 m", ">=300 m"]
DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BLOCKS = ["00-03", "04-07", "08-11", "12-15", "16-19", "20-23"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# factor -> (column, ordered group labels, display labels)
FACTORS = {
    "port": ("port_area", PORTS, PORTS),
    "vessel_type": ("vessel_type", ["Cargo", "Tanker"], ["Cargo", "Tanker"]),
    "length_class": ("length_class", LEN_LABELS, LEN_LABELS),
    "month": ("month", list(range(1, 13)), MONTHS),
    "day_of_week": ("dow_local", list(range(7)), DOW),
    "hour": ("hour_local", list(range(24)), [f"{h:02d}" for h in range(24)]),
    "hour_block": ("hour_block", BLOCKS, BLOCKS),
}
SCOPES = ["ALL"] + PORTS


def prep(d: pd.DataFrame) -> pd.DataFrame:
    a = d[d["waited"]].copy()
    a["length_class"] = pd.cut(a["length"], LEN_BINS, right=False, labels=LEN_LABELS)  # missing length -> NaN (dropped for this factor only)
    a["hour_block"] = pd.Categorical([BLOCKS[h // 4] for h in a["hour_local"]], BLOCKS)
    return a


def eps_label(e: float) -> str:
    return "negligible" if e < 0.01 else "weak" if e < 0.08 else "moderate" if e < 0.26 else "relatively strong"  # Rea & Parker (1992) rules of thumb


kw_rows, med_rows, ph_rows = [], [], []
for vname in ["a_all", "c_gap_le6"]:
    A = prep(variant(df, vname))
    for scope in SCOPES:
        S = A if scope == "ALL" else A[A.port_area == scope]
        for fname, (col, order, _) in FACTORS.items():
            if fname == "port" and scope != "ALL":
                continue
            S2 = S.dropna(subset=[col])
            groups = {g: S2.loc[S2[col] == g, "wait_hours"].values for g in order}
            keep = {g: v for g, v in groups.items() if len(v) >= MIN_WAITED}
            dropped = [g for g in order if g not in keep]
            if len(keep) < 2:
                continue
            H, p = kruskal(*keep.values())
            n = sum(len(v) for v in keep.values())
            eps = H * (n + 1) / (n ** 2 - 1)
            kw_rows.append(dict(variant=vname, scope=scope, factor=fname, n=n, k_groups=len(keep), dropped_groups=";".join(map(str, dropped)),
                                H=H, p=p, eps2=eps, effect=eps_label(eps)))
            for g, v in keep.items():
                lo, hi = boot_ci(v, "median")
                med_rows.append(dict(variant=vname, scope=scope, factor=fname, group=g, n=len(v), median=np.median(v), ci_lo=lo, ci_hi=hi))
            pairs = []
            for g1, g2 in itertools.combinations(keep, 2):
                mw = mannwhitney(keep[g1], keep[g2])  # r_rb > 0: g1 tends to wait longer than g2
                pairs.append(dict(variant=vname, scope=scope, factor=fname, g1=g1, g2=g2, n1=len(keep[g1]), n2=len(keep[g2]),
                                  median1=np.median(keep[g1]), median2=np.median(keep[g2]), p=mw["p"], r_rb=mw["r_rb"]))
            for r, a in zip(pairs, holm([r["p"] for r in pairs])):
                r["p_holm"] = a
            ph_rows += pairs

kw = pd.DataFrame(kw_rows)
kw["p_holm_all_tests"] = np.nan  # Holm across all Kruskal-Wallis tests within a variant (factor x scope family)
for v in kw.variant.unique():
    m = kw.variant == v
    kw.loc[m, "p_holm_all_tests"] = holm(kw.loc[m, "p"].values)
med, ph = pd.DataFrame(med_rows), pd.DataFrame(ph_rows)
save_table(kw, "q2_kruskal.csv")
save_table(med, "q2_group_medians.csv")
save_table(ph, "q2_posthoc.csv")

pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 500)
print("=== Kruskal-Wallis, WAITED visits, variant (a) vs (c) ===")
w = kw.pivot_table(index=["scope", "factor"], columns="variant", values=["eps2", "p_holm_all_tests", "k_groups", "n"]).round(4)
print(w.to_string())
print("\ndropped groups (n<30):")
print(kw[(kw.variant == "a_all") & (kw.dropped_groups != "")][["scope", "factor", "dropped_groups"]].to_string(index=False))

# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def factor_figure(fname: str, xlabel: str, fig_name: str, wide: bool = False) -> None:
    col, order, labels = FACTORS[fname]
    fig, axes = plt.subplots(1, 4, figsize=(18 if wide else 16, 4.2))
    for ax, scope in zip(axes, SCOPES):
        c = ALL_COLOR if scope == "ALL" else PORT_COLORS[scope]
        g = med[(med.variant == "a_all") & (med.scope == scope) & (med.factor == fname)]
        g = g.set_index("group").reindex(order)  # omitted groups (n < 30) become NaN -> the line is broken there
        x = np.arange(len(order))
        ax.errorbar(x, g["median"].values, yerr=[(g["median"] - g.ci_lo).values, (g.ci_hi - g["median"]).values], fmt="o-", color=c, capsize=2.5, ms=5, lw=1.2)
        k = kw[(kw.variant == "a_all") & (kw.scope == scope) & (kw.factor == fname)]
        sub = f"KW eps2 = {k.eps2.iloc[0]:.3f} ({k.effect.iloc[0]})" if len(k) else ""
        ax.set_title(f"{'All ports' if scope == 'ALL' else scope}\n{sub}", loc="left", color=c if scope != "ALL" else "#333333", fontsize=9.5, fontweight="bold")
        ax.set_xticks(range(len(order)), labels, rotation=90 if len(order) > 12 else 0, fontsize=8)
        ax.set_xlabel(xlabel)
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("Median wait, visits that waited (hours)")
    fig.suptitle(f"Q2: wait before berthing by {xlabel.lower()} (points = median, bars = bootstrap 95% CI; groups with < {MIN_WAITED} visits omitted)  [variant (a)]", fontsize=11, y=1.04)
    fig.tight_layout()
    save_fig(fig, fig_name)
    plt.close(fig)


factor_figure("vessel_type", "Vessel type", "q2_vessel_type.png")
factor_figure("length_class", "Length class", "q2_length_class.png")
factor_figure("month", "Calendar month of arrival (port local time; 2021 and 2024 pooled)", "q2_month.png")
factor_figure("day_of_week", "Day of week of arrival (port local time)", "q2_day_of_week.png")
factor_figure("hour", "Hour of arrival (port local time)", "q2_hour.png", wide=True)

# port panel (single axis)
fig, ax = plt.subplots(figsize=(5.5, 4))
g = med[(med.variant == "a_all") & (med.scope == "ALL") & (med.factor == "port")]
for i, port in enumerate(PORTS):
    r = g[g.group == port].iloc[0]
    ax.errorbar(i, r["median"], yerr=[[r["median"] - r.ci_lo], [r.ci_hi - r["median"]]], fmt="o", color=PORT_COLORS[port], capsize=4, ms=8)
    ax.text(i, r.ci_hi + 2, f"n={int(r.n)}", ha="center", fontsize=8)
ax.set_xticks(range(3), PORTS)
ax.set_xlim(-0.6, 2.6)
ax.set_ylim(0, None)
ax.set_ylabel("Median wait, visits that waited (hours)")
ax.set_title("Q2: wait before berthing by port [variant (a)]\n(points = median, bars = bootstrap 95% CI)", fontsize=10)
save_fig(fig, "q2_port.png")
plt.close(fig)

# effect sizes
fig, ax = plt.subplots(figsize=(9, 5.2))
order_f = ["port", "vessel_type", "length_class", "month", "day_of_week", "hour", "hour_block"]
lab = {"port": "Port", "vessel_type": "Vessel type", "length_class": "Length class", "month": "Month", "day_of_week": "Day of week", "hour": "Hour (24)", "hour_block": "Hour (4-h blocks)"}
ypos = 0
yt, yl = [], []
for f in order_f:
    for scope in SCOPES:
        for vname, hatch, alpha in [("a_all", "", 1.0), ("c_gap_le6", "///", 0.55)]:
            r = kw[(kw.variant == vname) & (kw.scope == scope) & (kw.factor == f)]
            if not len(r):
                continue
            c = ALL_COLOR if scope == "ALL" else PORT_COLORS[scope]
            ax.barh(ypos, r.eps2.iloc[0], color=c, alpha=alpha, hatch=hatch, edgecolor="white" if not hatch else c, height=0.8)
            ypos += 1
    yt.append(ypos - 3.5 if f != "port" else ypos - 1)
    yl.append(lab[f])
    ypos += 1
for x_, t in [(0.01, "negligible | weak"), (0.08, "weak | moderate"), (0.26, "moderate | strong")]:
    ax.axvline(x_, color="#aaaaaa", lw=0.8, ls=":")
ax.set_yticks(yt, yl)
ax.invert_yaxis()
ax.set_xlabel("Epsilon squared (Kruskal-Wallis effect size; dotted lines = 0.01 / 0.08 / 0.26)")
ax.set_title("Q2: strength of association with wait before berthing (visits that waited)\ncolour = scope (grey = all ports); solid = variant (a), hatched = variant (c)", fontsize=10)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=ALL_COLOR, label="All ports")] + [Patch(color=PORT_COLORS[p], label=p) for p in PORTS], loc="lower right")
save_fig(fig, "q2_effect_sizes.png")
plt.close(fig)
print("\nQ2 figures written.")


# ---------------------------------------------------------------------------
# Report section (results_Q2_Q3.md)
# ---------------------------------------------------------------------------
from common import write_section

A_ = prep(variant(df, "a_all"))


def M(scope, factor, group, v="a_all"):
    return med[(med.variant == v) & (med.scope == scope) & (med.factor == factor) & (med.group == group)].iloc[0]


def K(scope, factor, v="a_all"):
    return kw[(kw.variant == v) & (kw.scope == scope) & (kw.factor == factor)].iloc[0]


def strongest(scope, factor, v="a_all"):
    d = ph[(ph.variant == v) & (ph.scope == scope) & (ph.factor == factor) & (ph.p_holm < 0.05)]
    return d.loc[d.r_rb.abs().idxmax()] if len(d) else None


def fm(r):
    return f"{r['median']:.1f} ({r.ci_lo:.1f}-{r.ci_hi:.1f})"


def pf(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def gm_table(factor, v="a_all"):
    """group medians with CI, scopes as columns"""
    _, order, labels = FACTORS[factor]
    rows = []
    for g, lab_ in zip(order, labels):
        row = {"group": lab_}
        for sc in SCOPES:
            r = med[(med.variant == v) & (med.scope == sc) & (med.factor == factor) & (med.group == g)]
            row[("All ports" if sc == "ALL" else sc)] = f"{fm(r.iloc[0])}, n={int(r.n.iloc[0])}" if len(r) else "(n < 30)"
        rows.append(row)
    return pd.DataFrame(rows).to_markdown(index=False)


kt = kw[kw.variant == "a_all"].merge(kw[kw.variant == "c_gap_le6"], on=["scope", "factor"], suffixes=("_a", "_c"))
kt["order"] = kt.factor.map({f: i for i, f in enumerate(FACTORS)})
kt["scope_o"] = kt.scope.map({s: i for i, s in enumerate(SCOPES)})
kt = kt.sort_values(["order", "scope_o"])
kw_md = pd.DataFrame({"factor": kt.factor, "scope": kt.scope, "groups tested": kt.k_groups_a, "n visits (a)": kt.n_a, "H (a)": kt.H_a.round(1),
                      "Holm p (a)": kt.p_holm_all_tests_a.map(pf), "epsilon^2 (a)": kt.eps2_a.round(4), "effect (a)": kt.effect_a,
                      "Holm p (c)": kt.p_holm_all_tests_c.map(pf), "epsilon^2 (c)": kt.eps2_c.round(4), "effect (c)": kt.effect_c}).to_markdown(index=False)

chg = kt[((kt.p_holm_all_tests_a < 0.05) != (kt.p_holm_all_tests_c < 0.05)) | (kt.effect_a != kt.effect_c)]
chg_txt = "; ".join(f"{r.scope} {r.factor} (a: eps2 {r.eps2_a:.4f} {r.effect_a}, Holm p {pf(r.p_holm_all_tests_a)}; c: eps2 {r.eps2_c:.4f} {r.effect_c}, Holm p {pf(r.p_holm_all_tests_c)})" for r in chg.itertuples()) or "none"

# post-hoc summary (variant a)
ps = []
for sc in SCOPES:
    for f in FACTORS:
        d = ph[(ph.variant == "a_all") & (ph.scope == sc) & (ph.factor == f)]
        if not len(d):
            continue
        s_ = strongest(sc, f)
        ps.append({"scope": sc, "factor": f, "pairs": len(d), "significant (Holm < 0.05)": int((d.p_holm < 0.05).sum()),
                   "largest significant contrast": "-" if s_ is None else f"{s_.g1} ({s_.median1:.1f} h) vs {s_.g2} ({s_.median2:.1f} h), r = {s_.r_rb:.2f}"})
ps_md = pd.DataFrame(ps).to_markdown(index=False)

an = A_.groupby("port_area").agg(n=("visit_id", "size"), cargo_share=("vessel_type", lambda s: (s == "Cargo").mean()), median_length=("length", "median"))
lenv = A_[A_.port_area == "LA_LB"].groupby("vessel_type").length.median()
lens = strongest("LA_LB", "length_class")
pt_all = strongest("ALL", "port")
hb = strongest("ALL", "hour_block")

txt = f"""## Task 6 - Q2: what is waiting time associated with?

**Population: visits that waited only** (`wait_hours > 0`; {len(A_):,} visits in variant a, {len(prep(variant(df, 'c_gap_le6'))):,} in variant c), is_partial excluded, Cargo/Tanker, 2021 and 2024 pooled. Month, day of week and hour are those of `arrival_ts` in the **port's local time** (for a visit that waited, the start of waiting: at an anchorage or at sea).
Scopes: all ports pooled, and each port alone (port is confounded with vessel type and length: the share of Cargo among waited visits is {an.loc['LA_LB','cargo_share']*100:.0f}% in LA_LB, {an.loc['HOU','cargo_share']*100:.0f}% in HOU and {an.loc['NYNJ','cargo_share']*100:.0f}% in NYNJ).
**Length classes** (AIS `length`, missing for {int(A_.length.isna().sum())} waited visits, which are dropped for that factor only): <150, 150-199, 200-249, 250-299, >=300 m. Chosen from the data: the length distribution of waited visits (median {A_.length.median():.0f} m, quartiles {A_.length.quantile(.25):.0f} / {A_.length.quantile(.75):.0f} m) is bimodal with a sharp peak at about 175-190 m and a second mode at about 225-240 m (12.5 m histogram bins), a trough between them and a thin tail above 300 m ({(A_.length >= 300).sum()} visits);
round 50 m edges keep the 175-200 m peak in one class, keep every class above 500 visits in the pooled data, and approximate common ship-size classes (not an exact mapping: AIS length is only a proxy for ship class).
**Tests.** Kruskal-Wallis per factor and scope; effect size epsilon squared = H (n + 1) / (n^2 - 1) (rules of thumb: < 0.01 negligible, < 0.08 weak, < 0.26 moderate, above relatively strong); the Holm p-value in the table is Holm-adjusted across all {len(kw[kw.variant == 'a_all'])} Kruskal-Wallis tests of the variant; post-hoc = pairwise Mann-Whitney U with Holm correction within each factor and scope (rank-biserial r reported); group medians have 95% percentile-bootstrap CIs ({2000} resamples, fixed seed).
Groups with fewer than {MIN_WAITED} visits are left out of that factor and scope.
**All p-values and CIs treat visits as independent. Visits that are close in time are correlated (the same weather, queue or vessel), so they are too small / too narrow ("optimistic"). With {len(A_):,} visits almost any difference is "significant", so the effect sizes matter more than the p-values.**

### Kruskal-Wallis and effect sizes - WAITED visits, variant (a) headline and (c) robustness

{kw_md}

### Group medians (hours, 95% bootstrap CI) - WAITED visits, variant (a)

**Port** (all ports pooled)

{gm_table('port').replace('| group ', '| port ')}

**Vessel type**

{gm_table('vessel_type')}

**Length class**

{gm_table('length_class')}

**Hour of arrival, 4-hour blocks (port local time)**

{gm_table('hour_block')}

**Day of week of arrival (port local time)**

{gm_table('day_of_week')}

**Month of arrival (port local time; 2021 and 2024 pooled)**

{gm_table('month')}

(The hourly table, 24 groups, is in `tables/q2_group_medians.csv`.)

### Post-hoc pairwise comparisons - variant (a)

{ps_md}

(All pairs are in `tables/q2_posthoc.csv`.)

### Do the conclusions change in variant (c)?

Rows where the significance (Holm p < 0.05) or the effect-size class differs between (a) and (c): {chg_txt}. In every other row both variants agree; see the table for the numbers.

### Figures

`figures/q2_port.png`, `q2_vessel_type.png`, `q2_length_class.png`, `q2_month.png`, `q2_day_of_week.png`, `q2_hour.png` (median with bootstrap 95% CI per group; panels = all ports and each port; the title of each panel shows the Kruskal-Wallis effect size), and `q2_effect_sizes.png` (epsilon squared of every factor and scope, variants a and c).

### Answer to Q2 (plain language; associations, not causes)

1. **Port is the factor most strongly associated with how long the ships that waited wait**: median {M('ALL','port','LA_LB')['median']:.0f} h in LA_LB, {M('ALL','port','HOU')['median']:.0f} h in HOU and {M('ALL','port','NYNJ')['median']:.0f} h in NYNJ (epsilon squared {K('ALL','port').eps2:.3f}, {K('ALL','port').effect}; LA_LB vs NYNJ r = {pt_all.r_rb:.2f}).
2. **Bigger ships wait longer, most clearly in LA_LB.** In LA_LB the median rises from {M('LA_LB','length_class','<150 m')['median']:.0f} h for ships under 150 m to {M('LA_LB','length_class','>=300 m')['median']:.0f} h for ships of 300 m or more (epsilon squared {K('LA_LB','length_class').eps2:.2f}, {K('LA_LB','length_class').effect}; largest contrast r = {abs(lens.r_rb):.2f}).
   In HOU the same direction is {K('HOU','length_class').effect} ({M('HOU','length_class','<150 m')['median']:.0f} -> {M('HOU','length_class','>=300 m')['median']:.0f} h, epsilon squared {K('HOU','length_class').eps2:.3f}); in NYNJ the length classes do not differ ({M('NYNJ','length_class','<150 m')['median']:.0f} h under 150 m vs {M('NYNJ','length_class','>=300 m')['median']:.0f} h at 300 m or more, epsilon squared {K('NYNJ','length_class').eps2:.3f}; no pair significant after Holm). The visit table cannot say why (for example berth or channel restrictions for large ships, or ship type).
3. **Cargo vs Tanker is not associated with the wait when all ports are pooled** (medians {M('ALL','vessel_type','Cargo')['median']:.1f} vs {M('ALL','vessel_type','Tanker')['median']:.1f} h, epsilon squared {K('ALL','vessel_type').eps2:.4f}, negligible). In LA_LB cargo ships wait longer ({M('LA_LB','vessel_type','Cargo')['median']:.0f} vs {M('LA_LB','vessel_type','Tanker')['median']:.0f} h, epsilon squared {K('LA_LB','vessel_type').eps2:.3f}, weak), but LA_LB cargo ships are also larger (median length {lenv['Cargo']:.0f} m vs {lenv['Tanker']:.0f} m for tankers), so type and size are mixed up and were not separated here.
4. **Month: a weak association, mostly in LA_LB** (epsilon squared {K('LA_LB','month').eps2:.3f}; median {M('LA_LB','month',8)['median']:.0f} h for August vs {M('LA_LB','month',12)['median']:.0f} h for December), which is consistent with the August 2021 queue peak seen in Q1 (years are pooled here, so month and year are mixed; see Q3 for same-month comparisons). In HOU and when all ports are pooled the month effect is negligible ({K('HOU','month').eps2:.3f} and {K('ALL','month').eps2:.3f}).
5. **Day of week is not associated with the wait** (epsilon squared <= {kw[(kw.variant == 'a_all') & (kw.factor == 'day_of_week')].eps2.max():.3f} in every scope; no pair significant after Holm).
6. **Hour of arrival: negligible to weak.** Pooled epsilon squared is {K('ALL','hour').eps2:.3f} (24 groups) / {K('ALL','hour_block').eps2:.3f} (4-hour blocks). Ships arriving at 16-19 h local time waited a little longer than those arriving at 08-11 h ({M('ALL','hour_block','16-19')['median']:.1f} vs {M('ALL','hour_block','08-11')['median']:.1f} h; r = {abs(hb.r_rb):.2f}), a small difference. LA_LB and NYNJ hourly estimates are very noisy.
7. **Robustness:** the epsilon-squared values of variants (a) and (c) differ by at most {(kt.eps2_a - kt.eps2_c).abs().max():.3f} in any of the {len(kt)} factor/scope rows, and the rows whose significance or effect class changes are: {chg_txt}.

### Limitations (Q2)

- Associations only: factors are analysed one at a time (marginally), not jointly; port, vessel type, length and year are related to each other. Only the within-port scopes partly separate them. No adjustment, no causal claims.
- The p-values and bootstrap intervals are optimistic because the visits are autocorrelated (see above); "significant" mostly means "n is large". Judge by effect size and by the group medians.
- Waiting time is estimated from GPS; there are no official timestamps. Container ships and bulk carriers cannot be separated; length is only a proxy for ship class; HOU includes Texas City, Galveston and Freeport.
- Only visits that waited are analysed: the share of ships that waited at all (the other half of "does a ship wait") is not modelled here. `wait_hours` includes the trip from the waiting place to the berth (median 1-5 h).
- Hour and weekday are of the *start of the wait* (arrival_ts) in local time, not of the berthing; daylight-saving shifts are handled by the time-zone conversion.
- NYNJ has the fewest visits that waited ({int(an.loc['NYNJ','n']):,}); its hourly and length estimates are noisy.
"""
write_section("task6_q2", txt)
print("section task6_q2 written")
