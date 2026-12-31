"""
DAY 3: Exploratory Data Analysis (EDA) - 10 charts saved to reports/charts/
Run from project root:  python scripts/day3_eda.py
Needs:  python scripts/day2_clean_and_load.py  to have run first.
"""
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from common import (RAW, find_col, load_fund, load_holdings, load_nav, load_tx,
                    run_section, save_chart, wide_nav)

fund = load_fund()
nav = load_nav()
tx = load_tx()
wide = wide_nav(nav)
rets = wide.pct_change().dropna(how="all")


def chart_nav_trend():
    (wide / wide.iloc[0] * 100).plot(legend=False, figsize=(11, 5), lw=0.8)
    plt.title("NAV trend of all funds (rebased to 100)")
    plt.ylabel("Rebased NAV")
    save_chart("01_nav_trend.png")


def chart_aum_by_house():
    aum = pd.read_csv(RAW / "03_aum_by_fund_house.csv")
    house = find_col(aum, "house", "amc", "fund")
    value = aum.select_dtypes("number").columns[-1]
    aum.groupby(house)[value].last().sort_values().plot.barh(figsize=(8, 5))
    plt.title(f"Latest AUM by fund house ({value})")
    save_chart("02_aum_by_house.png")


def chart_sip_trend():
    sip = pd.read_csv(RAW / "04_monthly_sip_inflows.csv")
    sip.plot(x="month", y="sip_inflow_crore", figsize=(11, 4), legend=False)
    plt.title("Monthly SIP inflow (Rs crore)")
    save_chart("03_sip_trend.png")


def chart_category_heatmap():
    cat = pd.read_csv(RAW / "05_category_inflows.csv")
    m, c = find_col(cat, "month", "date"), find_col(cat, "categ")
    v = find_col(cat, "inflow") or cat.select_dtypes("number").columns[-1]
    sns.heatmap(cat.pivot_table(index=c, columns=m, values=v, aggfunc="sum"),
                cmap="YlGnBu")
    plt.title("Net inflow by category and month")
    save_chart("04_category_heatmap.png")


def chart_folio_growth():
    folio = pd.read_csv(RAW / "06_industry_folio_count.csv")
    folio.set_index(folio.columns[0]).select_dtypes("number").plot(figsize=(9, 4))
    plt.title("Industry folio count (crore)")
    save_chart("05_folio_growth.png")


def chart_sip_by_age():
    s = tx[tx.transaction_type == "SIP"]
    order = sorted(s.age_group.unique())
    sns.boxplot(data=s, x="age_group", y="amount_inr", order=order, showfliers=False)
    plt.title("SIP amount by age group")
    save_chart("06_sip_by_age.png")


def chart_by_state():
    tx.groupby("state").amount_inr.sum().sort_values().plot.barh(figsize=(8, 5))
    plt.title("Total transaction amount by state (Rs)")
    save_chart("07_by_state.png")


def chart_t30_b30():
    tx.groupby("city_tier").amount_inr.sum().plot.pie(autopct="%1.0f%%", figsize=(5, 5))
    plt.ylabel("")
    plt.title("T30 vs B30 share of amount")
    save_chart("08_t30_b30.png")


def chart_correlation():
    sns.heatmap(rets.iloc[:, :10].corr(), cmap="coolwarm", center=0)
    plt.title("Correlation of daily returns (first 10 funds)")
    save_chart("09_correlation.png")


def chart_sectors():
    h = load_holdings()
    w, s = find_col(h, "weight"), find_col(h, "sector")
    h.groupby(s)[w].sum().plot.pie(figsize=(7, 7), wedgeprops={"width": 0.45})
    plt.ylabel("")
    plt.title("Sector weights across equity funds")
    save_chart("10_sectors.png")


def chart_tx_type():
    tx.groupby("transaction_type").amount_inr.sum().plot.bar()
    plt.title("Total amount by transaction type (Rs)")
    save_chart("11_tx_type.png")


if __name__ == "__main__":
    for f in (chart_nav_trend, chart_aum_by_house, chart_sip_trend,
              chart_category_heatmap, chart_folio_growth, chart_sip_by_age,
              chart_by_state, chart_t30_b30, chart_correlation, chart_sectors,
              chart_tx_type):
        run_section(f)
    print("\nDay 3 done. Look in reports/charts/")
