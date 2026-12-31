"""
Day 2: clean the raw CSVs and load them into SQLite.

Put this file in:  bluestock_mf_capstone/scripts/
Run from the project root:  python scripts/day2_clean_and_load.py

Outputs:
  data/processed/clean_nav.csv, clean_transactions.csv, clean_performance.csv
  data/bluestock_mf.db   (ignored by git via *.db)
  sql/queries_output.txt (results of the sample queries)
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DB = ROOT / "data" / "bluestock_mf.db"
OUT.mkdir(parents=True, exist_ok=True)


def clean_nav():
    """Parse dates, sort, drop duplicates, drop NAV <= 0, forward-fill per fund."""
    df = pd.read_csv(RAW / "02_nav_history.csv", dtype={"amfi_code": str})
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    print("NAV raw rows:", len(df),
          "| bad dates:", df["date"].isna().sum(),
          "| duplicates:", df.duplicated(["amfi_code", "date"]).sum(),
          "| nav<=0:", (df["nav"] <= 0).sum())
    df = df.dropna(subset=["date"])
    df = df.drop_duplicates(["amfi_code", "date"])
    df.loc[df["nav"] <= 0, "nav"] = pd.NA
    df = df.sort_values(["amfi_code", "date"])
    # forward-fill missing NAV (holidays) within each fund only
    df["nav"] = df.groupby("amfi_code")["nav"].ffill()
    df = df.dropna(subset=["nav"])
    # daily return per fund
    df["daily_return"] = df.groupby("amfi_code")["nav"].pct_change()
    df.to_csv(OUT / "clean_nav.csv", index=False)
    return df


def clean_transactions():
    """Standardise type, validate amount, check KYC, fix dates."""
    df = pd.read_csv(RAW / "08_investor_transactions.csv", dtype={"amfi_code": str})
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df["transaction_type"] = (df["transaction_type"].astype(str).str.strip()
                              .str.lower().map({"sip": "SIP", "lumpsum": "Lumpsum",
                                                "redemption": "Redemption"}))
    df["kyc_status"] = df["kyc_status"].astype(str).str.strip().str.title()
    print("Transactions raw rows:", len(df),
          "| bad dates:", df["transaction_date"].isna().sum(),
          "| bad type:", df["transaction_type"].isna().sum(),
          "| amount<=0:", (df["amount_inr"] <= 0).sum(),
          "| kyc values:", sorted(df["kyc_status"].unique()))
    df = df.dropna(subset=["transaction_date", "transaction_type"])
    df = df[df["amount_inr"] > 0].drop_duplicates()
    df.to_csv(OUT / "clean_transactions.csv", index=False)
    return df


def clean_performance():
    """Numeric returns, flag negative Sharpe, check expense ratio range if present."""
    df = pd.read_csv(RAW / "07_scheme_performance.csv", dtype={"amfi_code": str})
    for col in ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "sharpe_ratio"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "sharpe_ratio" in df.columns:
        df["negative_sharpe_flag"] = df["sharpe_ratio"] < 0
    if "expense_ratio_pct" in df.columns:
        bad = ~df["expense_ratio_pct"].between(0.1, 2.5)
        print("Funds with expense ratio outside 0.1-2.5:", bad.sum())
    df.to_csv(OUT / "clean_performance.csv", index=False)
    return df


def load_database(nav, tx, perf):
    """Create SQLite DB: dim_fund + fact tables + a few extra tables."""
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    fund = pd.read_csv(RAW / "01_fund_master.csv", dtype={"amfi_code": str})
    fund.to_sql("dim_fund", con, index=False)
    nav.to_sql("fact_nav", con, index=False)
    tx.to_sql("fact_transactions", con, index=False)
    perf.to_sql("fact_performance", con, index=False)
    for name, f in [("fact_aum", "03_aum_by_fund_house.csv"),
                    ("fact_sip_industry", "04_monthly_sip_inflows.csv"),
                    ("fact_category_inflows", "05_category_inflows.csv"),
                    ("fact_folio_count", "06_industry_folio_count.csv"),
                    ("fact_portfolio", "09_portfolio_holdings.csv"),
                    ("fact_benchmark", "10_benchmark_indices.csv")]:
        pd.read_csv(RAW / f).to_sql(name, con, index=False)
    con.execute("CREATE INDEX idx_nav ON fact_nav (amfi_code, date)")
    con.execute("CREATE INDEX idx_tx ON fact_transactions (amfi_code)")
    con.commit()
    return con


QUERIES = {
    "1. Funds per fund house":
        "SELECT fund_house, COUNT(*) AS funds FROM dim_fund GROUP BY fund_house ORDER BY funds DESC",
    "2. Average NAV per month (first fund in table)":
        "SELECT substr(date,1,7) AS month, ROUND(AVG(nav),2) AS avg_nav FROM fact_nav "
        "WHERE amfi_code = (SELECT amfi_code FROM dim_fund LIMIT 1) GROUP BY month ORDER BY month LIMIT 12",
    "3. Transactions by state":
        "SELECT state, COUNT(*) AS n, SUM(amount_inr) AS total_inr FROM fact_transactions "
        "GROUP BY state ORDER BY total_inr DESC",
    "4. Funds with expense ratio < 1%":
        "SELECT scheme_name, expense_ratio_pct FROM dim_fund WHERE expense_ratio_pct < 1 "
        "ORDER BY expense_ratio_pct",
    "5. Transaction type split":
        "SELECT transaction_type, COUNT(*) AS n, SUM(amount_inr) AS total_inr "
        "FROM fact_transactions GROUP BY transaction_type",
    "6. Average SIP amount by age group":
        "SELECT age_group, ROUND(AVG(amount_inr),0) AS avg_sip FROM fact_transactions "
        "WHERE transaction_type='SIP' GROUP BY age_group ORDER BY age_group",
    "7. T30 vs B30 total invested":
        "SELECT city_tier, SUM(amount_inr) AS total_inr FROM fact_transactions GROUP BY city_tier",
    "8. Top 5 funds by transaction value":
        "SELECT d.scheme_name, SUM(t.amount_inr) AS total_inr FROM fact_transactions t "
        "JOIN dim_fund d ON d.amfi_code = t.amfi_code GROUP BY d.scheme_name "
        "ORDER BY total_inr DESC LIMIT 5",
    "9. Date range of NAV data per fund (first 5)":
        "SELECT amfi_code, MIN(date) AS first_date, MAX(date) AS last_date, COUNT(*) AS rows_ "
        "FROM fact_nav GROUP BY amfi_code LIMIT 5",
    "10. Funds by risk category":
        "SELECT risk_category, COUNT(*) AS funds FROM dim_fund GROUP BY risk_category",
}


def run_queries(con):
    (ROOT / "sql").mkdir(exist_ok=True)
    lines = []
    for title, sql in QUERIES.items():
        res = pd.read_sql_query(sql, con)
        lines.append(f"-- {title}\n{sql};\n{res.to_string(index=False)}\n")
    (ROOT / "sql" / "queries_output.txt").write_text("\n".join(lines), encoding="utf-8")
    (ROOT / "sql" / "queries.sql").write_text(
        "\n\n".join(f"-- {t}\n{s};" for t, s in QUERIES.items()), encoding="utf-8")


if __name__ == "__main__":
    nav = clean_nav()
    tx = clean_transactions()
    perf = clean_performance()
    con = load_database(nav, tx, perf)
    run_queries(con)
    con.close()
    print("Done. DB:", DB)