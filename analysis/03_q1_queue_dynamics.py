"""Task 4: queue dynamics = number of ships simultaneously waiting before berthing, per day and port.

Definition
  A visit with wait_hours > 0 is "in the queue" during [arrival_ts, berth_ts). Since the fix after the reliability check,
  arrival_ts is the start of the first stop of the visit, which can be a stop at an anchorage or at sea outside every zone
  (waiting_area), so the queue counts both; the last part of the interval is the trip to the berth (median 1-5 h).
  The queue length at an instant t is the number of such intervals containing t. It is evaluated on an
  hourly grid; the daily value is the MEAN over the 24 hourly values of the local calendar day of the
  port (time-averaged queue); the daily MAX is stored as well.
  Population: visits that waited (wait_hours > 0), is_partial excluded (common.load_visits).

Outputs
  tables/q1_queue_daily.csv     port, year, variant, date, queue_mean, queue_max
  tables/q1_queue_monthly.csv   monthly means (+ first/second half summaries)
  tables/q1_queue_trend.csv     linear trend of the daily queue over each year
  tables/q1_queue_edge_check.csv effect of excluding is_partial on the first/last 14 days of each year
  tables/q1_queue_anomalies.csv  suspicious days: queue collapses / arrival bursts (likely data outages)
  figures/q1_queue_daily.png
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from common import PORT_COLORS, PORT_TZ, PORTS, VARIANTS, YEARS, load_visits, save_fig, save_table, setup_matplotlib, variant

setup_matplotlib()
df = load_visits()
raw = load_visits(drop_partial=False)


def queue_series(visits: pd.DataFrame, port: str, year: int) -> pd.DataFrame:
    """Hourly queue length for one port/year, aggregated to local calendar days."""
    tz = PORT_TZ[port]
    q = visits[(visits["port_area"] == port) & (visits["wait_hours"] > 0)]
    arr = np.sort(q["arrival_ts"].values.astype("datetime64[ns]"))
    ber = np.sort(q["berth_ts"].values.astype("datetime64[ns]"))
    grid = pd.date_range(f"{year}-01-01", f"{year}-12-31 23:00", freq="h", tz=tz)  # local hours of that year
    t = grid.tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
    # concurrent intervals at t = (#arrivals <= t) - (#berthings <= t)
    n = np.searchsorted(arr, t, side="right") - np.searchsorted(ber, t, side="right")
    s = pd.Series(n, index=grid.tz_localize(None))
    daily = s.groupby(s.index.floor("D")).agg(queue_mean="mean", queue_max="max")
    daily.index.name = "date"
    return daily.reset_index()


# --- 1. daily series for every port / year / variant -------------------------------------------------
frames = []
for vname in VARIANTS:
    dv = variant(df, vname)
    for port in PORTS:
        for year in YEARS:
            frames.append(queue_series(dv, port, year).assign(port=port, year=year, variant=vname))
daily = pd.concat(frames, ignore_index=True)
daily["month"] = daily["date"].dt.month
save_table(daily.assign(date=daily["date"].dt.date).round(3), "q1_queue_daily.csv")

# --- 2. monthly means and half-year comparison ------------------------------------------------------
monthly = daily.groupby(["variant", "port", "year", "month"]).agg(queue_mean=("queue_mean", "mean"),
                                                                    queue_max=("queue_max", "max")).reset_index()
save_table(monthly.round(3), "q1_queue_monthly.csv")
pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_rows", 500)
print("=== Mean number of ships waiting, by month (visits that waited; variant a) ===")
print(monthly[monthly.variant == "a_all"].pivot_table(index=["port", "year"], columns="month", values="queue_mean").round(1).to_string())
print("\n=== same, variant b (has_gaps = false) -- NOTE: undercounts the queue (it drops visits) ===")
print(monthly[monthly.variant == "b_no_gaps"].pivot_table(index=["port", "year"], columns="month", values="queue_mean").round(1).to_string())

# --- 3. trend over the year ---------------------------------------------------------------------------
trend = []
for (vname, port, year), g in daily.groupby(["variant", "port", "year"]):
    x = (g["date"] - g["date"].min()).dt.days.values
    slope, intercept = np.polyfit(x, g["queue_mean"].values, 1)
    h1, h2 = g[g.month <= 6]["queue_mean"].mean(), g[g.month > 6]["queue_mean"].mean()
    q1, q4 = g[g.month <= 3]["queue_mean"].mean(), g[g.month >= 10]["queue_mean"].mean()
    # simple spearman trend test on daily values (no distributional assumption; autocorrelation ignores => descriptive only)
    from scipy.stats import spearmanr
    rho, p = spearmanr(x, g["queue_mean"].values)
    trend.append(dict(variant=vname, port=port, year=year, mean_queue_year=g["queue_mean"].mean(),
                      slope_ships_per_30d=slope * 30, mean_H1=h1, mean_H2=h2, mean_Q1=q1, mean_Q4=q4,
                      max_daily_mean=g["queue_mean"].max(), date_of_max=g.loc[g["queue_mean"].idxmax(), "date"].date(),
                      spearman_rho=rho, spearman_p=p))
trend = pd.DataFrame(trend)
save_table(trend.round(4), "q1_queue_trend.csv")
print("\n=== Trend of the daily queue within each year (ships per 30 days = OLS slope; descriptive only) ===")
print(trend.round(3).to_string(index=False))

# --- 4. edge effect: queue near 1 Jan / 31 Dec with and without is_partial visits ------------------------
edge = []
for port in PORTS:
    for year in YEARS:
        a = queue_series(df, port, year)
        b = queue_series(raw, port, year)
        for lab, sl in [("first 14 days", slice(0, 14)), ("last 14 days", slice(-14, None))]:
            edge.append(dict(port=port, year=year, window=lab, mean_queue_excl_partial=a.iloc[sl].queue_mean.mean(),
                             mean_queue_incl_partial=b.iloc[sl].queue_mean.mean()))
edge = pd.DataFrame(edge)
save_table(edge.round(3), "q1_queue_edge_check.csv")
print("\n=== Edge check: excluding is_partial lowers the queue at the very start/end of each year ===")
print(edge.round(2).to_string(index=False))

# --- 4b. suspicious days (possible AIS/NOAA data outages) -------------------------------------------------
# Signature of an outage: the queue collapses for a day or more (visits are split / ships "disappear") and is
# followed by a burst of new arrivals that wait when the signals come back. Rule (descriptive, variant a):
#   collapse: daily mean queue < 25 % of the median of the surrounding +-14 days (median >= 3 ships)
#   burst   : arrivals of visits that waited that (UTC) day > 3x the median of the surrounding +-14 days (median >= 3)
anom = []
a_all = df[df["waited"]]
for port in PORTS:
    for year in YEARS:
        g = daily[(daily.variant == "a_all") & (daily.port == port) & (daily.year == year)].set_index("date")["queue_mean"]
        med = g.rolling(29, center=True, min_periods=15).median()
        for d_, v in g[(g < 0.25 * med) & (med >= 3)].items():
            anom.append(dict(port=port, year=year, date=d_.date(), kind="queue collapse", value=round(v, 2), surrounding_median=round(med[d_], 1)))
        arr = a_all[(a_all.port_area == port) & (a_all.year == year)].groupby(a_all["arrival_ts"].dt.floor("D").dt.tz_localize(None)).size()
        arr = arr.reindex(pd.date_range(f"{year}-01-01", f"{year}-12-31"), fill_value=0)
        med = arr.rolling(29, center=True, min_periods=15).median()
        for d_, v in arr[(arr > 3 * med) & (med >= 3)].items():
            anom.append(dict(port=port, year=year, date=d_.date(), kind="waiting-arrival burst", value=int(v), surrounding_median=round(med[d_], 1)))
anom = pd.DataFrame(anom).sort_values(["port", "date"])
save_table(anom, "q1_queue_anomalies.csv")
print("\n=== Suspicious days (queue collapse / arrival burst), variant a ===")
print(anom.to_string(index=False) if len(anom) else "none")

# --- 5. figure -----------------------------------------------------------------------------------------
fig, axes = plt.subplots(3, 2, figsize=(14, 9), sharey="row")
for r, port in enumerate(PORTS):
    c = PORT_COLORS[port]
    for k, year in enumerate(YEARS):
        ax = axes[r, k]
        a = daily[(daily.variant == "a_all") & (daily.port == port) & (daily.year == year)].set_index("date")
        b = daily[(daily.variant == "b_no_gaps") & (daily.port == port) & (daily.year == year)].set_index("date")
        ax.plot(a.index, a["queue_mean"], color=c, lw=0.8, alpha=0.45)
        ax.plot(a.index, a["queue_mean"].rolling(7, center=True, min_periods=4).mean(), color=c, lw=2.2)
        ax.plot(b.index, b["queue_mean"].rolling(7, center=True, min_periods=4).mean(), color="#444444", lw=1.5, ls="--")
        ax.set_title(f"{port} - {year}", loc="left", fontsize=10)
        ax.set_xlim(pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31"))
        ax.set_xticks(pd.date_range(f"{year}-01-01", periods=12, freq="MS"), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
        ax.set_ylim(bottom=0)
        if k == 0:
            ax.set_ylabel("Ships waiting\n(daily mean, count)")
        if r == 2:
            ax.set_xlabel("Month (local calendar day of the port)")
handles = [Line2D([], [], color="#666666", lw=0.8, alpha=0.6, label="daily mean, variant (a) all visits"),
           Line2D([], [], color="#666666", lw=2.2, label="7-day centred average, variant (a)"),
           Line2D([], [], color="#444444", lw=1.5, ls="--", label="7-day average, variant (b) has_gaps=false (undercounts)")]
fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.01))
fig.suptitle("Queue: number of ships simultaneously waiting before berthing (visits with wait_hours > 0; at anchor or at sea); colour = port", fontsize=11.5)
fig.tight_layout(rect=(0, 0.03, 1, 0.97))
save_fig(fig, "q1_queue_daily.png")
plt.close(fig)
print("\nFigure: analysis/figures/q1_queue_daily.png")
