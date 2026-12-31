"""
DAY 4: Fund performance analytics
CAGR (1/3/5y), Sharpe, Sortino, Alpha, Beta, Max drawdown, tracking error,
VaR/CVaR and a 0-100 fund scorecard.

Run from project root:  python scripts/day4_performance.py
Outputs (data/processed): fund_scorecard.csv, alpha_beta.csv, cagr_report.csv,
                          sharpe_values.csv, max_drawdown.csv
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from common import (OUT, RF, TD, benchmark_returns, load_fund, load_nav,
                    save_chart, wide_nav)


def cagr(series, years):
    """CAGR using trading days (252/year), as the PDF recommends."""
    n = int(TD * years)
    if len(series) <= n:
        return np.nan
    return (series.iloc[-1] / series.iloc[-n - 1]) ** (1 / years) - 1


def max_drawdown(series):
    """Worst peak-to-trough fall (a negative number)."""
    return (series / series.cummax() - 1).min()


def main():
    fund = load_fund()
    wide = wide_nav(load_nav())
    names = fund.set_index("amfi_code")["scheme_name"].to_dict()
    bench = benchmark_returns("nifty 100")

    rows = []
    for code in wide.columns:
        s = wide[code].dropna()
        r = s.pct_change().dropna()
        ann_ret = (1 + r).prod() ** (TD / len(r)) - 1          # annualised return
        vol = r.std() * np.sqrt(TD)                             # annual volatility
        downside = r[r < 0].std() * np.sqrt(TD)                 # downside volatility

        # Alpha / Beta: regress fund returns on benchmark returns
        j = pd.concat([r, bench], axis=1, join="inner").dropna()
        j.columns = ["fund", "bench"]
        beta = alpha = tracking_err = np.nan
        if len(j) > 60:
            lr = stats.linregress(j["bench"], j["fund"])
            beta, alpha = lr.slope, lr.intercept * TD
            tracking_err = (j["fund"] - j["bench"]).std() * np.sqrt(TD)

        var95 = np.percentile(r, 5)
        rows.append({
            "amfi_code": code, "scheme": names.get(code, code),
            "cagr_1y": cagr(s, 1), "cagr_3y": cagr(s, 3), "cagr_5y": cagr(s, 5),
            "ann_return": ann_ret, "volatility": vol,
            "sharpe": (ann_ret - RF) / vol if vol else np.nan,
            "sortino": (ann_ret - RF) / downside if downside else np.nan,
            "alpha": alpha, "beta": beta, "tracking_error": tracking_err,
            "max_drawdown": max_drawdown(s),
            "var95": var95, "cvar95": r[r <= var95].mean(),
        })

    m = pd.DataFrame(rows).merge(
        fund[["amfi_code", "fund_house", "category", "sub_category",
              "expense_ratio_pct", "risk_category"]], on="amfi_code", how="left")

    # ---- Scorecard: 30% 3y return, 25% Sharpe, 20% Alpha,
    #                 15% expense ratio (lower=better), 10% max drawdown ----
    def rank(col, higher_is_better=True):
        return m[col].rank(pct=True, ascending=higher_is_better)

    m["score"] = 100 * (0.30 * rank("cagr_3y") + 0.25 * rank("sharpe")
                        + 0.20 * rank("alpha")
                        + 0.15 * rank("expense_ratio_pct", False)
                        + 0.10 * rank("max_drawdown"))
    m = m.sort_values("score", ascending=False).reset_index(drop=True)

    m.to_csv(OUT / "fund_scorecard.csv", index=False)
    m[["amfi_code", "scheme", "alpha", "beta", "tracking_error"]].to_csv(
        OUT / "alpha_beta.csv", index=False)
    m[["amfi_code", "scheme", "cagr_1y", "cagr_3y", "cagr_5y"]].to_csv(
        OUT / "cagr_report.csv", index=False)
    m[["amfi_code", "scheme", "sharpe", "sortino"]].to_csv(
        OUT / "sharpe_values.csv", index=False)
    m[["amfi_code", "scheme", "max_drawdown"]].to_csv(
        OUT / "max_drawdown.csv", index=False)

    print(m[["scheme", "cagr_3y", "sharpe", "max_drawdown", "score"]]
          .head(10).round(3).to_string(index=False))

    # chart: top 5 funds vs benchmark (rebased to 100)
    top5 = m.amfi_code.head(5).tolist()
    plot = wide[top5] / wide[top5].iloc[0] * 100
    plot.columns = [names.get(c, c)[:28] for c in top5]
    plot.plot(figsize=(11, 5))
    plt.title("Top 5 funds by scorecard (rebased to 100)")
    save_chart("12_top5_funds.png")
    print("\nDay 4 done. Check data/processed/fund_scorecard.csv")


if __name__ == "__main__":
    main()
