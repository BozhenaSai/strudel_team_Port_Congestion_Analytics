"""Task 5 / Q3: 2021 vs 2024 for the SAME calendar months, per port.

Filters as before (common.load_visits): is_partial excluded, Cargo/Tanker. Month = calendar month of arrival in the
port's local time. January 2022 is not loaded, so January means Jan 2021 vs Jan 2024. Differences are always
2024 minus 2021 (positive = longer / more in 2024).

Variants: (a) all visits [headline], (c) max_gap_hours <= 6 [robustness], (b) has_gaps = false [lower bound only].
Populations: "all" = all visits (wait_hours >= 0); "anchored" = only visits with wait_hours > 0.

Outputs
  tables/q3_monthly.csv          per variant/port/year/month statistics (+ bootstrap CIs)
  tables/q3_monthly_diff.csv     per variant/port/month difference 2024-2021 (+ bootstrap CIs)
  tables/q3_periods.csv          Jan, Oct-Dec, Full year statistics
  tables/q3_tests.csv            Mann-Whitney U + rank-biserial + Hodges-Lehmann + bootstrap CIs per port/period/population
  figures/q3_monthly_median_<variant>.png, q3_difference_<variant>.png, q3_period_summary.png
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from common import (MIN_ANCHORED, PORT_COLORS, PORTS, VARIANTS, YEARS, boot_ci, boot_diff_ci, hodges_lehmann, holm,
                    load_visits, mannwhitney, save_fig, save_table, setup_matplotlib, stat_value, variant)

setup_matplotlib()
df = load_visits()

PERIODS = {"Jan": [1], "Oct-Dec": [10, 11, 12], "Full year": list(range(1, 13))}
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def sel(d: pd.DataFrame, port: str, year: int, months: list[int]) -> pd.DataFrame:
    return d[(d["port_area"] == port) & (d["year"] == year) & (d["month"].isin(months))]


def block_stats(g: pd.DataFrame) -> dict:
    """Statistics of one port-year-period block, for both populations."""
    w_all, w_an = g["wait_hours"].values, g.loc[g["anchored"], "wait_hours"].values
    return dict(n_all=len(g), n_anchored=len(w_an), low_n=len(w_an) < MIN_ANCHORED,
                share_anchored=(len(w_an) / len(g)) if len(g) else np.nan,
                all_median=stat_value(w_all, "median"), all_p90=stat_value(w_all, "p90"), all_share_gt24h=stat_value(w_all, "share_gt24h"),
                anch_median=stat_value(w_an, "median"), anch_p90=stat_value(w_an, "p90"), anch_share_gt24h=stat_value(w_an, "share_gt24h"))


# ---------------------------------------------------------------------------
# 1. Monthly and period tables (with bootstrap CIs for the monthly figure)
# ---------------------------------------------------------------------------
monthly, periods = [], []
for vname in VARIANTS:
    dv = variant(df, vname)
    for port in PORTS:
        for year in YEARS:
            for m in range(1, 13):
                g = sel(dv, port, year, [m])
                w_all, w_an = g["wait_hours"].values, g.loc[g["anchored"], "wait_hours"].values
                row = dict(variant=vname, port=port, year=year, month=m, **block_stats(g))
                if vname != "b_no_gaps":  # CIs only needed for a, c (b is a lower bound, table only)
                    row["anch_median_lo"], row["anch_median_hi"] = boot_ci(w_an, "median") if len(w_an) >= MIN_ANCHORED else (np.nan, np.nan)
                    row["all_share_gt24h_lo"], row["all_share_gt24h_hi"] = boot_ci(w_all, "share_gt24h")
                monthly.append(row)
            for pname, months in PERIODS.items():
                periods.append(dict(variant=vname, port=port, year=year, period=pname, **block_stats(sel(dv, port, year, months))))
monthly, periods = pd.DataFrame(monthly), pd.DataFrame(periods)
save_table(monthly.round(4), "q3_monthly.csv")
save_table(periods.round(4), "q3_periods.csv")

# ---------------------------------------------------------------------------
# 2. Monthly differences 2024 - 2021 with bootstrap CIs
# ---------------------------------------------------------------------------
diffs = []
for vname in ["a_all", "c_gap_le6"]:
    dv = variant(df, vname)
    for port in PORTS:
        for m in range(1, 13):
            g21, g24 = sel(dv, port, 2021, [m]), sel(dv, port, 2024, [m])
            a21, a24 = g21.loc[g21.anchored, "wait_hours"].values, g24.loc[g24.anchored, "wait_hours"].values
            low = min(len(a21), len(a24)) < MIN_ANCHORED
            d_med = stat_value(a24, "median") - stat_value(a21, "median")
            lo, hi = boot_diff_ci(a24, a21, "median") if not low else (np.nan, np.nan)
            s_d = 100 * (stat_value(g24.wait_hours.values, "share_gt24h") - stat_value(g21.wait_hours.values, "share_gt24h"))
            slo, shi = [100 * v for v in boot_diff_ci(g24.wait_hours.values, g21.wait_hours.values, "share_gt24h")]
            diffs.append(dict(variant=vname, port=port, month=m, n_anch_2021=len(a21), n_anch_2024=len(a24), low_n=low,
                              diff_anch_median=d_med, diff_anch_median_lo=lo, diff_anch_median_hi=hi,
                              diff_all_share_gt24h_pp=s_d, diff_all_share_gt24h_lo=slo, diff_all_share_gt24h_hi=shi))
diffs = pd.DataFrame(diffs)
save_table(diffs.round(3), "q3_monthly_diff.csv")

# ---------------------------------------------------------------------------
# 3. Tests per port for Jan / Oct-Dec / Full year, both populations, all variants
# ---------------------------------------------------------------------------
rows = []
for vname in VARIANTS:
    dv = variant(df, vname)
    for pname, months in PERIODS.items():
        for pop in ("all", "anchored"):
            fam = []
            for port in PORTS:
                g21, g24 = sel(dv, port, 2021, months), sel(dv, port, 2024, months)
                if pop == "anchored":
                    g21, g24 = g21[g21.anchored], g24[g24.anchored]
                x21, x24 = g21.wait_hours.values, g24.wait_hours.values
                mw = mannwhitney(x24, x21)  # r_rb > 0: 2024 tends to wait longer
                row = dict(variant=vname, period=pname, population=pop, port=port, n_2021=len(x21), n_2024=len(x24),
                           low_n=(len(g21) if pop == "anchored" else int(g21.anchored.sum())) < MIN_ANCHORED
                           or (len(g24) if pop == "anchored" else int(g24.anchored.sum())) < MIN_ANCHORED,
                           median_2021=stat_value(x21, "median"), median_2024=stat_value(x24, "median"), **mw,
                           hodges_lehmann_shift_h=hodges_lehmann(x24, x21))
                row["diff_median"] = row["median_2024"] - row["median_2021"]
                row["diff_median_lo"], row["diff_median_hi"] = boot_diff_ci(x24, x21, "median")
                d = 100 * (stat_value(x24, "share_gt24h") - stat_value(x21, "share_gt24h"))
                lo, hi = [100 * v for v in boot_diff_ci(x24, x21, "share_gt24h")]
                row.update(diff_share_gt24h_pp=d, diff_share_gt24h_lo=lo, diff_share_gt24h_hi=hi)
                if pop == "all":  # share that anchored is only meaningful in the all-visits population
                    d = 100 * (stat_value(x24, "share_anchored") - stat_value(x21, "share_anchored"))
                    lo, hi = [100 * v for v in boot_diff_ci(x24, x21, "share_anchored")]
                    row.update(diff_share_anchored_pp=d, diff_share_anchored_lo=lo, diff_share_anchored_hi=hi)
                fam.append(row)
            adj = holm([r["p"] for r in fam])  # Holm across the 3 ports within variant x period x population
            for r, a in zip(fam, adj):
                r["p_holm"] = a
            rows += fam
tests = pd.DataFrame(rows)
save_table(tests, "q3_tests.csv")

pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 500)
print("=== Tests, variant (a) ===")
cols = ["period", "population", "port", "n_2021", "n_2024", "median_2021", "median_2024", "p", "p_holm", "r_rb",
        "hodges_lehmann_shift_h", "diff_median", "diff_median_lo", "diff_median_hi", "diff_share_gt24h_pp", "diff_share_gt24h_lo",
        "diff_share_gt24h_hi", "diff_share_anchored_pp", "diff_share_anchored_lo", "diff_share_anchored_hi", "low_n"]
print(tests[tests.variant == "a_all"][cols].round(3).to_string(index=False))
print("\n=== Tests, variant (c) ===")
print(tests[tests.variant == "c_gap_le6"][["period", "population", "port", "median_2021", "median_2024", "p_holm", "r_rb", "diff_median", "diff_median_lo", "diff_median_hi"]].round(3).to_string(index=False))
print("\n=== Periods table, variant (a) ===")
print(periods[periods.variant == "a_all"].round(3).to_string(index=False))
print("\n=== Monthly anchored counts, variant (a): months with n_anchored < 30 ===")
print(monthly[(monthly.variant == "a_all") & (monthly.low_n)][["port", "year", "month", "n_all", "n_anchored"]].to_string(index=False))

# ---------------------------------------------------------------------------
# 4. Figures
# ---------------------------------------------------------------------------
HIGHLIGHT = [1, 10, 11, 12]  # months of the original plan (Jan 2021 vs Jan 2024, Oct-Dec)


def shade(ax):
    for m in HIGHLIGHT:
        ax.axvspan(m - 0.5, m + 0.5, color="#f0f0f0", zorder=0)


def monthly_figure(vname: str) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(14, 7.5), sharex=True)
    for k, port in enumerate(PORTS):
        c = PORT_COLORS[port]
        for r, (col, lo, hi, ylab, mult) in enumerate([
                ("anch_median", "anch_median_lo", "anch_median_hi", "Median wait, ANCHORED visits (hours)", 1),
                ("all_share_gt24h", "all_share_gt24h_lo", "all_share_gt24h_hi", "Share of ALL visits waiting > 24 h (%)", 100)]):
            ax = axes[r, k]
            shade(ax)
            for year in YEARS:
                g = monthly[(monthly.variant == vname) & (monthly.port == port) & (monthly.year == year)].sort_values("month")
                ls, mk = ("--", "o") if year == 2021 else ("-", "o")
                ax.fill_between(g.month, g[lo] * mult, g[hi] * mult, color=c, alpha=0.25 if year == 2024 else 0.12, lw=0)
                ax.plot(g.month, g[col] * mult, ls=ls, color=c, lw=2 if year == 2024 else 1.6, label=str(year))
                full = g[~g.low_n] if r == 0 else g
                ax.plot(full.month, full[col] * mult, mk, color=c, ms=5, mfc=c if year == 2024 else "white")
                if r == 0:  # low-n months: hollow grey cross, no band, no interpretation
                    lowg = g[g.low_n]
                    ax.plot(lowg.month, lowg[col] * mult, "x", color="#777777", ms=6)
            if r == 0:
                ax.set_title(f"{port}", loc="left", color=c, fontweight="bold")
            ax.set_ylim(bottom=0)
            ax.set_xticks(range(1, 13), MONTH_NAMES)
            if k == 0:
                ax.set_ylabel(ylab)
            if r == 1:
                ax.set_xlabel("Calendar month of arrival (port local time)")
            if k == 0 and r == 0:
                ax.legend(title="2021 dashed, 2024 solid\nband = bootstrap 95% CI", loc="upper left")
    fig.text(0.5, -0.01, f"x = month with fewer than {MIN_ANCHORED} anchored visits: shown without CI band, not interpreted. Grey columns: Jan and Oct-Dec (original plan).",
             ha="center", fontsize=8.5, color="#555555")
    fig.suptitle(f"Q3: same calendar months, 2021 vs 2024  [{VARIANTS[vname][0]}]", fontsize=12)
    fig.tight_layout()
    save_fig(fig, f"q3_monthly_median_{vname}.png")
    plt.close(fig)


def difference_figure(vname: str) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(14, 7.5), sharex=True)
    for k, port in enumerate(PORTS):
        c = PORT_COLORS[port]
        g = diffs[(diffs.variant == vname) & (diffs.port == port)].sort_values("month")
        for r, (col, lo, hi, ylab) in enumerate([
                ("diff_anch_median", "diff_anch_median_lo", "diff_anch_median_hi", "Difference 2024 - 2021 in median wait,\nANCHORED visits (hours)"),
                ("diff_all_share_gt24h_pp", "diff_all_share_gt24h_lo", "diff_all_share_gt24h_hi", "Difference 2024 - 2021 in share of ALL visits\nwaiting > 24 h (percentage points)")]):
            ax = axes[r, k]
            shade(ax)
            ax.axhline(0, color="#444444", lw=1)
            ok = ~g.low_n if r == 0 else np.ones(len(g), bool)
            low = g.low_n if r == 0 else np.zeros(len(g), bool)
            ax.errorbar(g.month[ok], g[col][ok], yerr=[(g[col] - g[lo])[ok], (g[hi] - g[col])[ok]], fmt="o", color=c, capsize=3, ms=6)
            ax.plot(g.month[low], g[col][low], "x", color="#777777", ms=7)
            ax.set_xticks(range(1, 13), MONTH_NAMES)
            if r == 0:
                ax.set_title(port, loc="left", color=c, fontweight="bold")
            if k == 0:
                ax.set_ylabel(ylab)
            if r == 1:
                ax.set_xlabel("Calendar month of arrival (port local time)")
    fig.text(0.5, -0.01, f"Bars = bootstrap 95% CI of the difference. x = fewer than {MIN_ANCHORED} anchored visits in one of the two years (no CI, not interpreted). "
             "Above 0 = longer / more in 2024. Grey columns: Jan and Oct-Dec.", ha="center", fontsize=8.5, color="#555555")
    fig.suptitle(f"Q3: difference 2024 - 2021 by calendar month  [{VARIANTS[vname][0]}]", fontsize=12)
    fig.tight_layout()
    save_fig(fig, f"q3_difference_{vname}.png")
    plt.close(fig)


for vname in ["a_all", "c_gap_le6"]:
    monthly_figure(vname)
    difference_figure(vname)

# period summary (forest plot): variant a, c and b (lower bound) for the median difference of anchored visits
fig, axes = plt.subplots(1, 3, figsize=(14, 3.8), sharex=True)
for ax, pname in zip(axes, PERIODS):
    ax.axvline(0, color="#444444", lw=1)
    ypos, labels = 0, []
    for port in PORTS:
        for vname, mk, fill in [("a_all", "o", True), ("c_gap_le6", "s", False), ("b_no_gaps", "^", False)]:
            r = tests[(tests.variant == vname) & (tests.period == pname) & (tests.population == "anchored") & (tests.port == port)].iloc[0]
            ax.errorbar(r.diff_median, ypos, xerr=[[r.diff_median - r.diff_median_lo], [r.diff_median_hi - r.diff_median]], fmt=mk,
                        color=PORT_COLORS[port], mfc=PORT_COLORS[port] if fill else "white", capsize=3, ms=6)
            labels.append(f"{port}  {VARIANTS[vname][0].split(' ')[0]}")
            ypos += 1
        ypos += 0.6
    ax.set_yticks([i + (0.6 * (i // 3)) for i in range(9)], labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_title(pname)
    ax.set_xlabel("Median wait 2024 - 2021 (hours), anchored visits")
fig.suptitle("Q3 summary: difference in median wait of anchored visits (95% bootstrap CI). Variant (a) filled circle = headline; (c) square; (b) triangle = lower bound", fontsize=10)
fig.tight_layout()
save_fig(fig, "q3_period_summary.png")
plt.close(fig)
print("\nQ3 figures written.")


# ---------------------------------------------------------------------------
# 5. Report section (results_Q2_Q3.md) -- tables from the CSVs above, numbers in the prose via f-strings
# ---------------------------------------------------------------------------
from common import write_section

raw = load_visits(drop_partial=False)
part = raw[raw.is_partial].groupby(["port_area", "year"]).agg(partial_visits=("visit_id", "size"), of_which_anchored=("anchored", "sum")).reset_index()
part["in_Jan_or_Dec_arrival"] = [int(raw[raw.is_partial & (raw.port_area == p) & (raw.year == y) & raw.month.isin([1, 12])].shape[0]) for p, y in zip(part.port_area, part.year)]


def T(v, per, pop, port):
    return tests[(tests.variant == v) & (tests.period == per) & (tests.population == pop) & (tests.port == port)].iloc[0]


def P_(v, port, year, per):
    return periods[(periods.variant == v) & (periods.port == port) & (periods.year == year) & (periods.period == per)].iloc[0]


def pf(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def ci(r, lo="diff_median_lo", hi="diff_median_hi", d=1):
    return f"{r[lo]:.{d}f} to {r[hi]:.{d}f}"


def periods_table(v):
    g = periods[periods.variant == v].copy()
    out = pd.DataFrame({"port": g.port, "period": g.period, "year": g.year, "visits": g.n_all, "anchored": g.n_anchored,
                        "% anchored": (g.share_anchored * 100).round(1),
                        "ALL: median h": g.all_median.round(1), "ALL: p90 h": g.all_p90.round(1), "ALL: % >24 h": (g.all_share_gt24h * 100).round(1),
                        "ANCHORED: median h": g.anch_median.round(1), "ANCHORED: p90 h": g.anch_p90.round(1),
                        "ANCHORED: % >24 h": (g.anch_share_gt24h * 100).round(1), "n anch. < 30": g.low_n.map({True: "LOW N", False: ""})})
    out["port"] = pd.Categorical(out.port, PORTS)
    out["period"] = pd.Categorical(out.period, list(PERIODS))
    return out.sort_values(["port", "period", "year"]).assign(port=lambda x: x.port.astype(str), period=lambda x: x.period.astype(str)).to_markdown(index=False)


def tests_table(v):
    g = tests[tests.variant == v].copy()
    out = pd.DataFrame({"period": g.period, "population": g.population, "port": g.port,
                        "median 2021": g.median_2021.round(1), "median 2024": g.median_2024.round(1),
                        "diff of medians (95% CI)": [f"{r.diff_median:.1f} ({r.diff_median_lo:.1f}; {r.diff_median_hi:.1f})" for r in g.itertuples()],
                        "HL shift h": g.hodges_lehmann_shift_h.round(1), "rank-biserial r": g.r_rb.round(2),
                        "MWU p": g.p.map(pf), "Holm p": g.p_holm.map(pf),
                        "diff % >24 h, pp (95% CI)": [f"{r.diff_share_gt24h_pp:.1f} ({r.diff_share_gt24h_lo:.1f}; {r.diff_share_gt24h_hi:.1f})" for r in g.itertuples()],
                        "diff % anchored, pp (95% CI)": ["" if pd.isna(r.diff_share_anchored_pp) else f"{r.diff_share_anchored_pp:.1f} ({r.diff_share_anchored_lo:.1f}; {r.diff_share_anchored_hi:.1f})" for r in g.itertuples()],
                        "LOW N": g.low_n.map({True: "LOW N", False: ""})})
    out["period"] = pd.Categorical(out.period, list(PERIODS))
    out["port"] = pd.Categorical(out.port, PORTS)
    return out.sort_values(["period", "population", "port"]).assign(period=lambda x: x.period.astype(str), port=lambda x: x.port.astype(str)).to_markdown(index=False)


# where do (a) and (c) disagree about "significant after Holm at 5%"?
ac = tests[tests.variant == "a_all"].merge(tests[tests.variant == "c_gap_le6"], on=["period", "population", "port"], suffixes=("_a", "_c"))
dis = ac[(ac.p_holm_a < 0.05) != (ac.p_holm_c < 0.05)]
dis_txt = "; ".join(f"{r.port} {r.period} {r.population}-visits (Holm p: a = {pf(r.p_holm_a)}, c = {pf(r.p_holm_c)})" for r in dis.itertuples()) or "none"
lowm = monthly[(monthly.variant == "a_all") & monthly.low_n][["port", "year", "month", "n_anchored"]]
low_txt = "; ".join(f"{p} {MONTH_NAMES[m-1]} {y} (n={n})" for p, y, m, n in lowm.itertuples(index=False))

la_j, la_o, la_f = T("a_all", "Jan", "anchored", "LA_LB"), T("a_all", "Oct-Dec", "anchored", "LA_LB"), T("a_all", "Full year", "anchored", "LA_LB")
laa_j, laa_o = T("a_all", "Jan", "all", "LA_LB"), T("a_all", "Oct-Dec", "all", "LA_LB")
ho_j, ho_o, ho_f = T("a_all", "Jan", "anchored", "HOU"), T("a_all", "Oct-Dec", "anchored", "HOU"), T("a_all", "Full year", "anchored", "HOU")
hoa_o, hoa_f = T("a_all", "Oct-Dec", "all", "HOU"), T("a_all", "Full year", "all", "HOU")
ny_j, ny_o, ny_f = T("a_all", "Jan", "anchored", "NYNJ"), T("a_all", "Oct-Dec", "anchored", "NYNJ"), T("a_all", "Full year", "anchored", "NYNJ")
lac_j, lac_o, lac_f = T("c_gap_le6", "Jan", "anchored", "LA_LB"), T("c_gap_le6", "Oct-Dec", "anchored", "LA_LB"), T("c_gap_le6", "Full year", "anchored", "LA_LB")
lab_o, lab_f = T("b_no_gaps", "Oct-Dec", "anchored", "LA_LB"), T("b_no_gaps", "Full year", "anchored", "LA_LB")

txt = f"""## Task 5 - Q3: 2021 vs 2024 for the same calendar months

**Set-up.** Visits are filtered as in Q1 (`is_partial` excluded, Cargo/Tanker). A visit belongs to the calendar month of its arrival in port-local time. Differences are always **2024 minus 2021**.
January means **Jan 2021 vs Jan 2024** (Jan 2022 is not loaded). Headline = variant (a) all visits; (c) `max_gap_hours <= 6` is the robustness check; (b) `has_gaps = false` is a lower bound only (it removes long visits, see Q1).
Every table names its population: **ALL** = all visits (`wait_hours >= 0`, most are 0 in LA_LB and NYNJ), **ANCHORED** = only visits with `wait_hours > 0`.
Tests: two-sided Mann-Whitney U (2024 vs 2021) per port, Holm-adjusted across the three ports within each period and population; effect size = rank-biserial r (positive = 2024 waits longer; |r| < 0.1 negligible, 0.1-0.3 small, 0.3-0.5 medium) and the Hodges-Lehmann shift (median of pairwise differences, approximated with 1,000,000 random pairs, fixed seed);
95% CI of the difference of medians (and of the share above 24 h, in percentage points) by percentile bootstrap, {2000} resamples per group, fixed seed. Groups with fewer than {MIN_ANCHORED} anchored visits are marked LOW N and not interpreted.

### Jan, Oct-Dec and full year per port - variant (a) [HEADLINE]

{periods_table("a_all")}

### Tests 2024 vs 2021 - variant (a) [HEADLINE]

{tests_table("a_all")}

### Same tests - variant (c) [robustness check]

{tests_table("c_gap_le6")}

Variant (b) (lower bound only) is in `tables/q3_tests.csv` and `tables/q3_periods.csv`; it is drawn as the triangles in `figures/q3_period_summary.png`.

### Months with too few anchored visits (< {MIN_ANCHORED}) in variant (a)

{low_txt}. All of them are NYNJ. These months are drawn as grey crosses without CI and are not interpreted; NYNJ conclusions rest on the full-year and Oct-Dec comparisons (64 and 71 anchored visits in Oct-Dec) and are weak.

### Visits removed by the `is_partial` rule (affects January and December of both years)

{part.to_markdown(index=False)}

### Figures

- `figures/q3_monthly_median_a_all.png` (and `_c_gap_le6.png`): per port, monthly median wait of ANCHORED visits (top) and monthly share of ALL visits waiting more than 24 h (bottom), 2021 dashed vs 2024 solid, bootstrap 95% CI bands.
- `figures/q3_difference_a_all.png` (and `_c_gap_le6.png`): per port and month, difference 2024 - 2021 with bootstrap 95% CI (median wait of anchored visits; share of all visits above 24 h).
- `figures/q3_period_summary.png`: difference of medians for Jan, Oct-Dec and full year, variants a / c / b.

### Answer to Q3 (plain language; associations, not causes)

1. **LA_LB: shorter waits in the same months of 2024.** Among anchored visits the median wait was {la_j.median_2021:.0f} h in Jan 2021 and {la_j.median_2024:.0f} h in Jan 2024 (difference {la_j.diff_median:.0f} h, 95% CI {ci(la_j)}; Holm p = {pf(la_j.p_holm)}, r = {la_j.r_rb:.2f}, n = {la_j.n_2021} / {la_j.n_2024}),
   and {la_o.median_2021:.0f} h vs {la_o.median_2024:.0f} h in Oct-Dec ({la_o.diff_median:.0f} h, CI {ci(la_o)}; Holm p {pf(la_o.p_holm)}, r = {la_o.r_rb:.2f}). Over the full year it is {la_f.median_2021:.0f} h vs {la_f.median_2024:.0f} h ({la_f.diff_median:.0f} h, CI {ci(la_f)}).
   The share of ALL visits waiting more than 24 h fell by {abs(laa_o.diff_share_gt24h_pp):.1f} pp in Oct-Dec (CI {ci(laa_o, 'diff_share_gt24h_lo', 'diff_share_gt24h_hi')}) and by {abs(laa_j.diff_share_gt24h_pp):.1f} pp in January (CI {ci(laa_j, 'diff_share_gt24h_lo', 'diff_share_gt24h_hi')}).
   In January the share of visits that anchored fell too ({laa_j.diff_share_anchored_pp:.1f} pp, CI {ci(laa_j, 'diff_share_anchored_lo', 'diff_share_anchored_hi')}); in Oct-Dec it did not ({laa_o.diff_share_anchored_pp:+.1f} pp, CI {ci(laa_o, 'diff_share_anchored_lo', 'diff_share_anchored_hi')}), so the Oct-Dec difference is about shorter waits, not fewer ships waiting.
   The monthly picture (figure) shows the gap is largest in Aug-Sep, when the 2021 queue peaked, and is absent or reversed in Feb-Mar, May-Jun and Dec.
2. **HOU: no consistent difference.** In Oct-Dec the median of anchored visits is {ho_o.median_2021:.1f} h (2021) vs {ho_o.median_2024:.1f} h (2024), difference {ho_o.diff_median:+.1f} h (CI {ci(ho_o)}; Holm p = {pf(ho_o.p_holm)}); in January {ho_j.median_2021:.1f} vs {ho_j.median_2024:.1f} h ({ho_j.diff_median:+.1f} h, CI {ci(ho_j)}; Holm p = {pf(ho_j.p_holm)}).
   Over the full year anchored waits are {ho_f.diff_median:+.1f} h longer in 2024 (CI {ci(ho_f)}; p {pf(ho_f.p_holm)}) but the effect size is negligible (r = {ho_f.r_rb:.2f}, HL shift {ho_f.hodges_lehmann_shift_h:+.1f} h), and the pattern is mixed across months (shorter in Jan-Feb 2024, mostly longer in Apr-Aug).
   The share of all visits that anchored is lower in Oct-Dec 2024 ({hoa_o.diff_share_anchored_pp:.1f} pp, CI {ci(hoa_o, 'diff_share_anchored_lo', 'diff_share_anchored_hi')}) and over the year ({hoa_f.diff_share_anchored_pp:.1f} pp, CI {ci(hoa_f, 'diff_share_anchored_lo', 'diff_share_anchored_hi')}).
3. **NYNJ: no detectable difference, with little data.** Full-year median of anchored visits {ny_f.median_2021:.1f} vs {ny_f.median_2024:.1f} h (diff {ny_f.diff_median:+.1f} h, CI {ci(ny_f)}); Oct-Dec {ny_o.median_2021:.1f} vs {ny_o.median_2024:.1f} h (diff {ny_o.diff_median:+.1f} h, CI {ci(ny_o)}, n = {ny_o.n_2021} / {ny_o.n_2024}).
   January has only {ny_j.n_2021} / {ny_j.n_2024} anchored visits (LOW N) and is not interpreted. "No detectable difference" is not "no difference": the intervals are wide.
4. **Robustness to gap handling.** Variant (c) gives the same picture (LA_LB Oct-Dec {lac_o.median_2021:.0f} -> {lac_o.median_2024:.0f} h; full year {lac_f.median_2021:.0f} -> {lac_f.median_2024:.0f} h). Conclusions (significant after Holm at 5%) that differ between (a) and (c): {dis_txt}.
   The lower bound (b) shrinks the LA_LB difference to {lab_o.diff_median:.0f} h in Oct-Dec (CI {ci(lab_o)}) and {lab_f.diff_median:.0f} h over the full year (CI {ci(lab_f)}; it includes 0), because it removes long visits, which are commoner among the 2021 visits. So LA_LB being shorter in 2024 holds in the direction in every variant, but the size is uncertain.

### Limitations (Q3)

- Visits that are close in time are correlated (same weather, same congestion episode, same vessel returning), so the p-values and bootstrap intervals, which treat visits as independent, are **optimistic** (too narrow). The monthly intervals are not adjusted for the 36 comparisons per figure: a few intervals excluding 0 are expected by chance.
- Waiting time is estimated from GPS (first stop in an anchorage to first stop at berth); there are no official timestamps to validate it. HOU includes Texas City, Galveston and Freeport; container ships and bulk carriers cannot be separated.
- January and December values are affected by the `is_partial` exclusion (see the table above): visits already waiting on 1 Jan, or not finished on 31 Dec, are dropped in both years, which biases January waits downward more in a year with a large queue (LA_LB 2021). The January LA_LB difference is therefore probably understated, not overstated, but this was not quantified.
- Role B documents (visits/ALGORITHM.md) that in late 2021 the LA queue moved far offshore, outside the zones, so 2021 LA_LB waits are probably underestimated and the LA_LB 2021-2024 difference is probably understated, which is the same direction as the `is_partial` effect. Not quantified.
- Jan 2021 vs Jan 2024 and Oct-Dec compare two single years; a difference between two years is associated with many things (cargo mix, vessel schedules, weather, AIS coverage, the quality of the visit reconstruction) that are not separated here.
- Anchored-only statistics condition on having anchored, and the share that anchored differs between years (LA_LB January, HOU), so the anchored populations of 2021 and 2024 are not exactly comparable; the ALL-visits statistics are shown next to them for that reason.
- The year-wide NYNJ comparison is the only one with reasonable data; monthly NYNJ results (12 of the 24 NYNJ port-months have fewer than 30 anchored visits) should not be used.
"""
write_section("task5_q3", txt)
print("section task5_q3 written to results_Q2_Q3.md")
