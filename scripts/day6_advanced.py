"""
DAY 6: Advanced analytics
rolling 90-day Sharpe, investor cohorts, SIP continuity (at-risk investors),
sector concentration (HHI) and a simple fund recommender.

Run from project root:  python scripts/day6_advanced.py
Needs:  day2 and day4 scripts to have run first.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import (OUT, TD, find_col, load_fund, load_holdings, load_nav,
                    load_tx, run_section, save_chart, wide_nav)

fund = load_fund()
names = fund.set_index("amfi_code")["scheme_name"].to_dict()
tx = load_tx()
wide = wide_nav(load_nav())
rets = wide.pct_change().dropna(how="all")
score = pd.read_csv(OUT / "fund_scorecard.csv", dtype={"amfi_code": str})


def rolling_sharpe():
    for code in score.amfi_code.head(5):
        r = rets[code]
        (r.rolling(90).mean() / r.rolling(90).std() * np.sqrt(TD)).plot(
            label=names.get(code, code)[:25], figsize=(11, 5))
    plt.legend(fontsize=7)
    plt.title("Rolling 90-day Sharpe ratio (top 5 funds)")
    save_chart("13_rolling_sharpe.png")


def cohort_analysis():
    first_year = tx.groupby("investor_id").transaction_date.min().dt.year.rename("cohort")
    t = tx.join(first_year, on="investor_id")
    sips = t[t.transaction_type == "SIP"]
    out = sips.groupby("cohort").amount_inr.agg(
        avg_sip="mean", total_invested="sum", sip_count="count")
    out.to_csv(OUT / "cohort_analysis.csv")
    print(out.round(0))


def sip_continuity():
    s = tx[tx.transaction_type == "SIP"].sort_values(["investor_id", "transaction_date"])
    s["gap_days"] = s.groupby("investor_id").transaction_date.diff().dt.days
    g = s.groupby("investor_id").agg(sip_count=("gap_days", "size"),
                                     avg_gap_days=("gap_days", "mean"))
    g = g[g.sip_count >= 6]                       # investors with 6+ SIPs
    g["at_risk"] = g.avg_gap_days > 35            # gap > 35 days = at risk
    g.to_csv(OUT / "sip_continuity.csv")
    print(f"At-risk investors: {int(g.at_risk.sum())} of {len(g)}")


def sector_hhi():
    h = load_holdings()
    w, s = find_col(h, "weight"), find_col(h, "sector")
    by = h.groupby(["amfi_code", s])[w].sum().reset_index()
    by["share"] = by[w] / by.groupby("amfi_code")[w].transform("sum")
    hhi = (by.share ** 2).groupby(by.amfi_code).sum().rename("hhi").reset_index()
    hhi["scheme"] = hhi.amfi_code.map(names)
    hhi = hhi.sort_values("hhi", ascending=False)
    hhi.to_csv(OUT / "sector_hhi.csv", index=False)
    hhi.set_index("scheme").hhi.plot.barh(figsize=(8, 5))
    plt.title("Sector concentration (HHI): higher = more concentrated")
    save_chart("14_sector_hhi.png")


def recommend(risk):
    """Top 3 funds by Sharpe for Low / Moderate / High risk appetite."""
    grades = {"Low": ["Low"],
              "Moderate": ["Moderate", "Moderately High"],
              "High": ["High", "Very High"]}[risk]
    pick = score[score.risk_category.isin(grades)].nlargest(3, "sharpe")
    return pick[["scheme", "sharpe", "cagr_3y", "risk_category"]]


if __name__ == "__main__":
    for f in (rolling_sharpe, cohort_analysis, sip_continuity, sector_hhi):
        run_section(f)
    for appetite in ("Low", "Moderate", "High"):
        print(f"\nRecommendation for {appetite} risk appetite:")
        print(recommend(appetite).round(3).to_string(index=False))
    print("\nDay 6 done.")
