"""Task 3 / Q1: how long do ships wait before berthing?

Reads analysis/data/fct_port_visit.parquet (via common.load_visits), writes
  tables/q1_wait_stats.csv        long table: variant x population x port x year
  tables/q1_waiting_area.csv      visits that waited, split by waiting_area (anchorage / outside / both), per port and year
  tables/q1_reconciliation.csv    Role B's first numbers (old table) next to the same statistics on the new table (LA_LB)
  tables/q1_data_volume.csv       visits / waited visits per port, year, month and variant
  tables/q1_wait_tail.csv         tail of wait_hours (waited) and gap prevalence
  figures/q1_hist_waited_<variant>.png
  figures/q1_summary_variants.png
  figures/q1_waiting_area.png

Population wording used everywhere:
  "all"    = all visits (wait_hours >= 0; 0 = the ship went straight to the berth)
  "waited" = only visits with wait_hours > 0: the ship stopped (<= 1 kn for >= 1 h) at an anchorage, at sea outside every
             zone, or both, before berthing. NOT the same as anchorage_zone_id not null (that is NULL for waits at sea only).
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from common import (ALL_COLOR, PORT_COLORS, PORT_LABELS, PORTS, VARIANTS, YEARS, load_visits, load_visits_before_review,
                    population, save_fig, save_table, setup_matplotlib, variant)

setup_matplotlib()
df = load_visits()
raw = load_visits(drop_partial=False)  # only for the reconciliation with Role B
from common import BEFORE_REVIEW_PATH
old_raw = load_visits(BEFORE_REVIEW_PATH, drop_partial=False)  # the old table incl. is_partial = what Role B used first

GROUPS = PORTS + ["ALL"]  # ALL = the three ports pooled


def group(d: pd.DataFrame, port: str, year: int) -> pd.DataFrame:
    d = d[d["year"] == year]
    return d if port == "ALL" else d[d["port_area"] == port]


def wait_summary(d: pd.DataFrame) -> dict:
    """Summary of wait_hours of the visits in ``d`` (the caller decides the population)."""
    w = d["wait_hours"]
    if len(w) == 0:
        return dict(n=0)
    return dict(n=len(w), median=w.median(), mean=w.mean(), p75=w.quantile(.75), p90=w.quantile(.90),
                p95=w.quantile(.95), share_gt24h=(w > 24).mean())


# ---------------------------------------------------------------------------
# 1. Statistics table: variant x population x port x year
# ---------------------------------------------------------------------------
rows = []
for vname in VARIANTS:
    dv = variant(df, vname)
    for port in GROUPS:
        for year in YEARS:
            g = group(dv, port, year)
            n_all, n_anch = len(g), int(g["waited"].sum())
            for pop in ("all", "waited"):
                s = wait_summary(population(g, pop))
                rows.append(dict(variant=vname, population=pop, port=port, year=year, n_visits_all=n_all,
                                 n_visits_waited=n_anch, share_waited=n_anch / n_all if n_all else np.nan, **s))
stats = pd.DataFrame(rows)
stats = stats.rename(columns={"n": "n_in_population"})
save_table(stats.round(4), "q1_wait_stats.csv")

pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_rows", 500)
cols = ["port", "year", "n_visits_all", "n_visits_waited", "share_waited", "median", "mean", "p75", "p90",
        "p95", "share_gt24h"]
for vname in VARIANTS:
    for pop in ("waited", "all"):
        print(f"\n=== variant {VARIANTS[vname][0]} | population: {pop} visits | wait_hours ===")
        print(stats[(stats.variant == vname) & (stats.population == pop)][cols].round(3).to_string(index=False))

# ---------------------------------------------------------------------------
# 2. Reconciliation: Role B's first numbers (OLD table, LA_LB: median 70.8 h vs 43.7 h, share > 24 h 24% vs 15%) are reproduced
#    on the old table, and the same statistics are shown for the new (rebuilt) table
# ---------------------------------------------------------------------------
rec = []
old_df = load_visits(BEFORE_REVIEW_PATH)
for label, d in [("OLD table, incl. is_partial = what Role B reported first", old_raw),
                 ("OLD table, excluding is_partial", old_df),
                 ("NEW table, incl. is_partial", raw),
                 ("NEW table, excluding is_partial (variant a) = headline", df),
                 ("NEW table, excluding is_partial + has_gaps=false (variant b)", variant(df, "b_no_gaps"))]:
    for year in YEARS:
        g = group(d, "LA_LB", year)
        a = g[g["waited"]]
        rec.append(dict(dataset=label, year=year, n_all=len(g), n_waited=len(a),
                        median_wait_waited=a["wait_hours"].median(),
                        share_gt24h_of_ALL_visits=(g["wait_hours"] > 24).mean(),
                        share_gt24h_of_WAITED_visits=(a["wait_hours"] > 24).mean()))
rec = pd.DataFrame(rec)
save_table(rec.round(4), "q1_reconciliation.csv")
print("\n=== Reconciliation with Role B (LA_LB), old and new table ===")
print(rec.round(3).to_string(index=False))

# ---------------------------------------------------------------------------
# 2b. Where did the visits wait? waiting_area = anchorage / outside (at sea, outside every zone) / both  (new column)
#     Population: visits that waited (wait_hours > 0), variant (a). Shares are of the visits that waited and of ALL visits.
#     Median wait is wait_hours (incl. the trip to the berth); wait_stopped_hours = wait_anchorage_hours + wait_outside_hours
#     is the time actually stopped; the rest is the trip to the berth.
# ---------------------------------------------------------------------------
AREAS = ["anchorage", "outside", "both"]
arows = []
for port in PORTS + ["ALL"]:
    for year in YEARS:
        g = group(df, port, year)
        w = g[g["waited"]]
        for area in AREAS + ["all waited"]:
            x = w if area == "all waited" else w[w["waiting_area"] == area]
            arows.append(dict(port=port, year=year, waiting_area=area, n_visits_all=len(g), n_waited=len(w), n=len(x),
                              share_of_waited=len(x) / len(w) if len(w) else np.nan,
                              share_of_all_visits=len(x) / len(g) if len(g) else np.nan,
                              median_wait_h=x["wait_hours"].median() if len(x) else np.nan,
                              p90_wait_h=x["wait_hours"].quantile(.9) if len(x) else np.nan,
                              median_stopped_h=(x["wait_anchorage_hours"] + x["wait_outside_hours"]).median() if len(x) else np.nan))
areas = pd.DataFrame(arows)
save_table(areas.round(4), "q1_waiting_area.csv")
print("\n=== Waiting area of the visits that waited (variant a) ===")
print(areas.round(3).to_string(index=False))
assert set(df[df["waited"]]["waiting_area"].unique()) <= set(AREAS), df[df["waited"]]["waiting_area"].unique()
assert (df[~df["waited"]]["waiting_area"] == "none").all()

# ---------------------------------------------------------------------------
# 3. Data volume per port / year / month and tail of wait_hours
# ---------------------------------------------------------------------------
vol = []
for vname in VARIANTS:
    dv = variant(df, vname)
    g = dv.groupby(["port_area", "year", "month"]).agg(n_visits=("visit_id", "size"), n_waited=("waited", "sum"))
    vol.append(g.reset_index().assign(variant=vname))
vol = pd.concat(vol)
save_table(vol, "q1_data_volume.csv")
v = vol[vol.variant == "a_all"].groupby(["port_area", "year"]).agg(
    months=("month", "nunique"), min_visits_month=("n_visits", "min"), max_visits_month=("n_visits", "max"),
    min_waited_month=("n_waited", "min"), max_waited_month=("n_waited", "max"))
print("\n=== Monthly data volume (variant a) ===")
print(v.to_string())

tail = []
for port in GROUPS:
    for year in YEARS:
        g = group(df, port, year)
        a = g[g["waited"]]
        tail.append(dict(port=port, year=year, n_waited=len(a), p99_wait=a.wait_hours.quantile(.99),
                         max_wait=a.wait_hours.max(), share_waited_gt_7d=(a.wait_hours > 168).mean(),
                         share_waited_gt_14d=(a.wait_hours > 336).mean(),
                         has_gaps_share_waited=a.has_gaps.mean(), has_gaps_share_not_waited=g[~g.waited].has_gaps.mean(),
                         gap_gt6h_share_waited=(a.max_gap_hours > 6).mean()))
tail = pd.DataFrame(tail)
save_table(tail.round(4), "q1_wait_tail.csv")
print("\n=== Tail of wait_hours (waited visits, variant a) and gap prevalence ===")
print(tail.round(3).to_string(index=False))

# ---------------------------------------------------------------------------
# 4. Figures
# ---------------------------------------------------------------------------
XTICKS = [1, 3, 6, 12, 24, 48, 168, 720]
XLAB = ["1", "3", "6", "12", "24", "48", "7 d", "30 d"]


def hist_figure(vname: str) -> None:
    """One panel per port; 2021 = dashed outline, 2024 = solid fill. Population: visits that waited only."""
    dv = variant(df, vname)
    bins = np.logspace(0, np.log10(1000), 36)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2), sharex=True, sharey=True)
    for ax, port in zip(axes, PORTS):
        c = PORT_COLORS[port]
        for year, kw in [(2021, dict(histtype="step", lw=2, ls="--", color=c)),
                         (2024, dict(histtype="stepfilled", alpha=0.45, color=c, ec=c, lw=1.5))]:
            a = population(group(dv, port, year), "waited")["wait_hours"]
            w = np.full(len(a), 100 / max(len(a), 1))  # % of this port-year's visits that waited, per bin
            ax.hist(a, bins=bins, weights=w, label=f"{year}: n={len(a)}, median {a.median():.0f} h", **kw)
            ax.axvline(a.median(), color=c, lw=1.2, ls="--" if year == 2021 else "-", alpha=0.9)
        ax.axvline(24, color="#888888", lw=1, ls=":")
        ax.set_ylim(0, 15.5)  # headroom above the histograms for the legend (tallest bin is ~11 %)
        ax.text(24 * 1.06, 0.3, "24 h", color="#666666", fontsize=8, va="bottom")
        ax.set_xscale("log")
        ax.set_xticks(XTICKS, XLAB)
        ax.minorticks_off()
        ax.set_title({"LA_LB": "Los Angeles / Long Beach", "HOU": "Houston (+ Texas City, Galveston, Freeport)", "NYNJ": "New York / New Jersey"}[port], color="#191919", fontsize=10)
        ax.set_xlabel("Wait before berthing (hours; log scale, labels in h / days)")
        ax.legend(loc="upper left", title="vertical lines = medians", title_fontsize=8, alignment="left")
    axes[0].set_ylabel("Share of visits that waited, per bin (%)")
    fig.suptitle(f"Wait before berthing, visits that waited only: 2021 vs 2024  [{VARIANTS[vname][0]}]", fontsize=12, y=1.0)
    fig.tight_layout()
    save_fig(fig, f"q1_hist_waited_{vname}.png")
    plt.close(fig)


for vname in VARIANTS:
    hist_figure(vname)


def summary_figure() -> None:
    """How much do the conclusions change with the gap handling? Rows: metric, columns: variant."""
    metrics = [("waited", "median", "Median wait, visits that waited (hours)", 1.0),
               ("all", "share_gt24h", "Share of ALL visits waiting > 24 h (%)", 100.0)]
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharey="row")
    for r, (pop, col, title, mult) in enumerate(metrics):
        for k, vname in enumerate(VARIANTS):
            ax = axes[r, k]
            for i, port in enumerate(PORTS):
                for j, year in enumerate(YEARS):
                    val = stats[(stats.variant == vname) & (stats.population == pop) & (stats.port == port)
                                & (stats.year == year)][col].iloc[0] * mult
                    x = i + (j - 0.5) * 0.38
                    ax.bar(x, val, width=0.34, color=PORT_COLORS[port] if year == 2024 else "white",
                           edgecolor=PORT_COLORS[port], hatch="" if year == 2024 else "///", lw=1.5)
                    ax.text(x, val, f"{val:.0f}", ha="center", va="bottom", fontsize=8, color="#444444")
            ax.set_xticks(range(3), PORTS)
            ax.set_title(VARIANTS[vname][0] if r == 0 else "", fontsize=10)
            ax.grid(axis="x", visible=False)
            if k == 0:
                ax.set_ylabel(title)
    handles = [Patch(fc="white", ec="#666666", hatch="///", label="2021"), Patch(fc="#666666", ec="#666666", label="2024")]
    fig.legend(handles=handles, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("Q1 sensitivity to gap handling (colour = port; hatched = 2021, solid = 2024)", fontsize=12)
    fig.tight_layout()
    save_fig(fig, "q1_summary_variants.png")
    plt.close(fig)


summary_figure()


def waiting_area_figure() -> None:
    """Share of ALL visits by where they waited. Colour = port (anchorage solid, both = hatched, outside = light/outlined);
    hatched outline = 2021, solid = 2024 is NOT used here: years are separate groups on the x axis."""
    fig, ax = plt.subplots(figsize=(9, 4.4))
    x, ticks, labels = 0, [], []
    for port in PORTS:
        c = PORT_COLORS[port]
        for year in YEARS:
            g = areas[(areas.port == port) & (areas.year == year)].set_index("waiting_area")
            bottom = 0.0
            for area, kw in [("anchorage", dict(color=c)), ("both", dict(color=c, alpha=0.55, hatch="///", edgecolor="white")),
                             ("outside", dict(color="white", edgecolor=c, lw=1.8))]:
                v = g.loc[area, "share_of_all_visits"] * 100
                ax.bar(x, v, bottom=bottom, width=0.7, **kw)
                if v >= 3:
                    ax.text(x, bottom + v / 2, f"{v:.0f}", ha="center", va="center", fontsize=8,
                            color="white" if area == "anchorage" else "#222222")
                bottom += v
            ax.text(x, bottom + 0.8, f"{bottom:.0f}%", ha="center", va="bottom", fontsize=9, color="#222222")
            ticks.append(x)
            labels.append(f"{port}\n{year}")
            x += 1
        x += 0.5
    ax.set_xticks(ticks, labels)
    ax.set_ylabel("Share of all visits (%)")
    ax.grid(axis="x", visible=False)
    handles = [Patch(fc="#666666", label="waited at an anchorage only"), Patch(fc="#999999", hatch="///", ec="white", label="both (anchorage and at sea)"),
               Patch(fc="white", ec="#666666", lw=1.5, label="waited at sea outside the zones only")]
    ax.legend(handles=handles, loc="upper right")
    ax.set_title("Where visits waited (variant a, all visits; colour = port; total on top = share that waited)", fontsize=11)
    fig.tight_layout()
    save_fig(fig, "q1_waiting_area.png")
    plt.close(fig)


waiting_area_figure()
print("\nFigures written to analysis/figures/, tables to analysis/tables/")
