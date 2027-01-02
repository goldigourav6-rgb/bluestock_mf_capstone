"""
DAY 5: Interactive dashboard (Streamlit)

Where it goes:  bluestock_mf_capstone/dashboard/app.py
Install once:   python -m pip install streamlit plotly
Run from root:  python -m streamlit run dashboard/app.py
Stop it:        press Ctrl + C in the terminal

It reads the files made by Day 2 and Day 4, so run those first.
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# ---------- 1. Find the data folders (no hard-coded paths) ----------
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

st.set_page_config(page_title="Bluestock MF Analytics", layout="wide")
st.title("Bluestock Mutual Fund Analytics")
st.caption("Educational project. Transaction data is simulated. "
           "Mutual fund investments are subject to market risks.")


# ---------- 2. Load data (cached so it loads only once) ----------
@st.cache_data
def load_data():
    score = pd.read_csv(OUT / "fund_scorecard.csv", dtype={"amfi_code": str})
    tx = pd.read_csv(OUT / "clean_transactions.csv", dtype={"amfi_code": str},
                     parse_dates=["transaction_date"])
    nav = pd.read_csv(OUT / "clean_nav.csv", dtype={"amfi_code": str},
                      parse_dates=["date"])
    sip = pd.read_csv(RAW / "04_monthly_sip_inflows.csv")
    return score, tx, nav, sip


score, tx, nav, sip = load_data()

tab1, tab2, tab3, tab4 = st.tabs(
    ["1. Industry overview", "2. Fund performance",
     "3. Investor analytics", "4. SIP trends"])

# ---------- TAB 1: Industry overview ----------
with tab1:
    c1, c2, c3 = st.columns(3)
    c1.metric("Schemes tracked", len(score))
    c2.metric("Latest SIP inflow (Rs crore)",
              f"{sip['sip_inflow_crore'].iloc[-1]:,.0f}")
    c3.metric("Transactions analysed", f"{len(tx):,}")

    funds_per_house = score.groupby("fund_house").size().reset_index(name="funds")
    st.plotly_chart(px.bar(funds_per_house, x="fund_house", y="funds",
                           title="Schemes per fund house"))

# ---------- TAB 2: Fund performance (2 slicers) ----------
with tab2:
    cats = sorted(score.category.dropna().unique())
    houses = sorted(score.fund_house.dropna().unique())
    cat = st.multiselect("Category", cats, default=cats)
    house = st.multiselect("Fund house", houses, default=houses)

    f = score[score.category.isin(cat) & score.fund_house.isin(house)]
    if f.empty:
        st.warning("No funds match these filters.")
    else:
        # bubble size must be positive
        f = f.assign(size=f["score"].clip(lower=1))
        st.plotly_chart(px.scatter(
            f, x="volatility", y="ann_return", color="category",
            size="size", hover_name="scheme",
            title="Return (Y) vs risk (X). Bigger bubble = higher score"))
        st.subheader("Fund scorecard")
        st.dataframe(f[["scheme", "cagr_3y", "sharpe", "sortino", "alpha",
                        "beta", "max_drawdown", "score"]].round(3))
        pick = st.selectbox("Show NAV history of", f.scheme)
        code = f.loc[f.scheme == pick, "amfi_code"].iloc[0]
        st.plotly_chart(px.line(nav[nav.amfi_code == code], x="date", y="nav",
                                title=f"NAV: {pick}"))

# ---------- TAB 3: Investor analytics (2 slicers) ----------
with tab3:
    states = sorted(tx.state.unique())
    ages = sorted(tx.age_group.unique())
    sel_state = st.multiselect("State", states, default=states)
    sel_age = st.multiselect("Age group", ages, default=ages)

    t = tx[tx.state.isin(sel_state) & tx.age_group.isin(sel_age)]
    if t.empty:
        st.warning("No transactions match these filters.")
    else:
        a, b = st.columns(2)
        a.plotly_chart(px.pie(t, names="transaction_type", values="amount_inr",
                              hole=0.5, title="SIP vs Lumpsum vs Redemption"))
        sip_age = (t[t.transaction_type == "SIP"].groupby("age_group")
                   .amount_inr.mean().reset_index())
        b.plotly_chart(px.bar(sip_age, x="age_group", y="amount_inr",
                              title="Average SIP amount by age group"))
        by_state = t.groupby("state").amount_inr.sum().reset_index()
        st.plotly_chart(px.bar(by_state, x="state", y="amount_inr",
                               title="Total amount by state (Rs)"))

# ---------- TAB 4: SIP trends ----------
with tab4:
    st.plotly_chart(px.bar(sip, x="month", y="sip_inflow_crore",
                           title="Monthly SIP inflow (Rs crore)"))
    st.plotly_chart(px.line(sip, x="month", y="active_sip_accounts_crore",
                            title="Active SIP accounts (crore)"))
