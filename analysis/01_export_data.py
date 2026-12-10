"""Task 1: export the small gold tables from Databricks to Parquet.

Read-only: runs plain SELECT statements against ships.gold.fct_port_visit,
ships.gold.dim_vessel and (for the before/after comparison only)
ships.gold.fct_port_visit_before_review. Credentials come from environment variables
(DATABRICKS_HOST, DATABRICKS_HTTP_PATH, DATABRICKS_TOKEN); nothing is printed
or written to disk.

Usage:  python analysis/01_export_data.py
Output: analysis/data/fct_port_visit.parquet, analysis/data/dim_vessel.parquet,
        analysis/data/fct_port_visit_before_review.parquet (the table before the reliability fixes)
"""
import os
from pathlib import Path

import pandas as pd
from databricks import sql

DATA_DIR = Path(__file__).resolve().parent / "data"
TABLES = {
    "fct_port_visit": "ships.gold.fct_port_visit",
    "dim_vessel": "ships.gold.dim_vessel",
    "fct_port_visit_before_review": "ships.gold.fct_port_visit_before_review",
}
EXPECTED_ROWS = {"fct_port_visit": 33_962, "fct_port_visit_before_review": 35_332, "dim_vessel": None}  # dim_vessel: 9,387 *vessels* (SCD2 => more rows)
EXPECTED_VESSELS = 9_387


def export() -> dict[str, pd.DataFrame]:
    DATA_DIR.mkdir(exist_ok=True)
    out = {}
    with sql.connect(
        server_hostname=os.environ["DATABRICKS_HOST"],
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
    ) as conn, conn.cursor() as cur:
        for name, full in TABLES.items():
            cur.execute(f"SELECT * FROM {full}")  # SELECT only
            df = cur.fetchall_arrow().to_pandas()
            df.to_parquet(DATA_DIR / f"{name}.parquet", index=False)
            out[name] = df
    return out


def report(dfs: dict[str, pd.DataFrame]) -> None:
    pd.set_option("display.width", 200, "display.max_columns", 50, "display.max_rows", 200)
    for name, df in dfs.items():
        print(f"\n===== {name}: {len(df):,} rows =====")
        print(pd.DataFrame({"dtype": df.dtypes.astype(str), "nulls": df.isna().sum(),
                            "null_%": (df.isna().mean() * 100).round(2)}))

    f, d = dfs["fct_port_visit"], dfs["dim_vessel"]

    print("\n===== Checks against the notes =====")
    print(f"fct_port_visit rows: {len(f):,} (expected {EXPECTED_ROWS['fct_port_visit']:,})")
    b = dfs["fct_port_visit_before_review"]
    print(f"fct_port_visit_before_review rows: {len(b):,} (expected {EXPECTED_ROWS['fct_port_visit_before_review']:,})")
    new_cols = ["wait_anchorage_hours", "wait_outside_hours", "n_outside_stops", "waiting_area", "hours_since_prev_visit"]
    print("new columns present:", {c: c in f.columns for c in new_cols})
    print(f"fct visit_id unique: {f['visit_id'].is_unique}")
    print(f"dim_vessel rows: {len(d):,}; distinct mmsi: {d['mmsi'].nunique():,} (expected {EXPECTED_VESSELS:,})")
    if "is_current" in d:
        cur_per = d[d["is_current"]].groupby("mmsi").size()
        print(f"dim_vessel: mmsi with >1 current row: {(cur_per > 1).sum()}, mmsi with no current row: "
              f"{d['mmsi'].nunique() - len(cur_per)}")
    for c in ["port_area", "vessel_type", "is_partial", "has_gaps"]:
        if c in f:
            print(f"\n{c} value counts:\n{f[c].value_counts(dropna=False).to_string()}")

    arr = pd.to_datetime(f["arrival_ts"])
    g = f.assign(year=arr.dt.year).groupby(["port_area", "year"])["arrival_ts"]
    print("\narrival_ts min/max per port and year (UTC):")
    print(pd.DataFrame({"n": g.size(), "min": g.min(), "max": g.max()}))

    print("\nSanity: wait_hours / berth_hours ranges")
    print(f[["wait_hours", "berth_hours"]].describe().T)
    print("negative wait_hours:", int((f["wait_hours"] < 0).sum()))


if __name__ == "__main__":
    report(export())
