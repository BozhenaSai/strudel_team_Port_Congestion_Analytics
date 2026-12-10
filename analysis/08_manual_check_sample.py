"""Task 8: stratified random sample of 45 visits for the review (15 per port).

Population: the OLD table (before the reliability fixes, common.load_visits_before_review): is_partial excluded, Cargo/Tanker, 2021 and 2024 pooled.
Strata inside each port: anchored (wait_hours > 0) x has_gaps. The 15 visits of a port are allocated to the four cells roughly in
proportion to the cell's share of the port's visits (largest-remainder rounding), with at least 1 visit in every non-empty cell so that
each type (anchored / not, with / without gaps) is represented. Fixed seed (common.SEED). Sampling is without replacement.

Output: tables/manual_check_sample.csv, tables/manual_check_strata.csv (allocation, for the write-up only)
"""
import numpy as np
import pandas as pd

from common import SEED, load_visits_before_review, save_table, write_section

N_PER_PORT = 15
# The sample was drawn from, and reviewed against, the table BEFORE the reliability fixes (fct_port_visit_before_review).
# Re-running with the same seed on that table reproduces the same 45 visits. (The rebuilt table has other visit_ids.)
df = load_visits_before_review()
rng = np.random.default_rng(SEED)

alloc_rows, parts = [], []
for port in ["LA_LB", "HOU", "NYNJ"]:
    g = df[df.port_area == port]
    cells = g.groupby(["anchored", "has_gaps"]).size().rename("n_cell").reset_index()
    cells["share"] = cells.n_cell / cells.n_cell.sum()
    exact = cells.share * N_PER_PORT
    k = np.maximum(1, np.floor(exact)).astype(int)
    while k.sum() > N_PER_PORT:  # too many because of the minimum of 1: take from the cell with the most visits
        k[(k - exact).idxmax()] -= 1
    while k.sum() < N_PER_PORT:  # largest remainder
        k[(exact - k).idxmax()] += 1
    cells["k"] = k
    for r in cells.itertuples():
        sub = g[(g.anchored == r.anchored) & (g.has_gaps == r.has_gaps)]
        pick = sub.iloc[rng.choice(len(sub), size=r.k, replace=False)]
        parts.append(pick.assign(stratum=f"{'anchored' if r.anchored else 'not anchored'} / {'has_gaps' if r.has_gaps else 'no gaps'}"))
        alloc_rows.append(dict(port=port, stratum=parts[-1].stratum.iloc[0], visits_in_stratum=r.n_cell, share_of_port_pct=round(r.share * 100, 1), sampled=r.k))
S = pd.concat(parts)
alloc = pd.DataFrame(alloc_rows)
save_table(alloc, "manual_check_strata.csv")

out = S.sort_values(["port_area", "arrival_ts"])[["visit_id", "port_area", "arrival_ts", "berth_ts", "departure_ts", "wait_hours", "berth_hours", "has_gaps", "anchorage_zone_id"]].copy()
for c in ["arrival_ts", "berth_ts", "departure_ts"]:
    out[c] = out[c].dt.strftime("%Y-%m-%d %H:%M:%S UTC")
out["verdict"] = ""  # to fill in: correct / roughly_correct / error
out["notes"] = ""
save_table(out, "manual_check_sample.csv")
assert len(out) == 45 and out.visit_id.is_unique and (out.groupby("port_area").size() == N_PER_PORT).all()

print(alloc.to_string(index=False))
print(out.groupby("port_area").agg(n=("visit_id", "size"), anchored=("anchorage_zone_id", lambda s: s.notna().sum()), has_gaps=("has_gaps", "sum")))
print("years:", S.year.value_counts().to_dict(), " wait_hours of anchored sampled: ", S[S.anchored].wait_hours.round(1).describe()[["min", "50%", "max"]].to_dict())

txt = f"""## Task 8 - Sample of visits for the reliability check (drawn from the table before the fixes)

**What.** `tables/manual_check_sample.csv`: 45 visits, 15 per port (LA_LB, HOU, NYNJ), drawn at random without replacement with fixed seed {SEED} from the table as it was before the reliability fixes ({len(df):,} visits, `fct_port_visit_before_review`: is_partial excluded, Cargo/Tanker, 2021 and 2024 pooled).
Columns: visit_id, port_area, arrival_ts, berth_ts, departure_ts (UTC), wait_hours, berth_hours, has_gaps, anchorage_zone_id. The visits are examined in section 'Reliability check of visits' below.

**Stratification.** Inside each port the 15 visits are spread over anchored / not anchored x has_gaps / no gaps roughly in proportion to their share in that port (largest-remainder rounding), with at least one visit in every non-empty cell so that every type is covered.
Because NYNJ visits rarely anchor, the proportional allocation gives that port few anchored visits; they are over-represented relative to the pure proportional number only by the "at least one per cell" rule.

{alloc.to_markdown(index=False)}

**Limitations.** 45 visits only (15 per port): the resulting error rate will have a wide confidence interval, and the estimate per stratum is not meaningful (1-7 visits per cell).
The check can only judge the track against the zones as drawn (zones were derived from the data); it cannot validate waiting time against official records.
The random sample may not contain the cases flagged in this analysis as suspicious. If time allows, a small extra targeted sample would be useful: HOU anchored visits arriving on 2024-07-09, LA_LB anchored visits on the burst days listed in `tables/q1_queue_anomalies.csv`, and LA_LB ships of 300 m or more with berth times above 100 h (see Task 7).
"""
write_section("task8_review_sample", txt)
print("section task8 written")
