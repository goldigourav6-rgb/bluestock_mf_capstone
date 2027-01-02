"""
Shared helpers used by day3_eda.py, day4_performance.py and day6_advanced.py.
Keep this file in the same folder (scripts/). You never run it directly.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")          # draw charts to files, no pop-up window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ---- folders (built from this file's location, so no hard-coded paths) ----
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
CH = ROOT / "reports" / "charts"
for _p in (OUT, CH):
    _p.mkdir(parents=True, exist_ok=True)

# ---- constants ----
RF = 0.065   # risk-free rate (RBI repo rate proxy)
TD = 252     # trading days in a year


def load_fund():
    return pd.read_csv(RAW / "01_fund_master.csv", dtype={"amfi_code": str})


def load_nav():
    return pd.read_csv(OUT / "clean_nav.csv", dtype={"amfi_code": str},
                       parse_dates=["date"])


def load_tx():
    return pd.read_csv(OUT / "clean_transactions.csv", dtype={"amfi_code": str},
                       parse_dates=["transaction_date"])


def load_holdings():
    return pd.read_csv(RAW / "09_portfolio_holdings.csv", dtype={"amfi_code": str})


def wide_nav(nav):
    """One column per fund, one row per date, holidays forward-filled."""
    return nav.pivot(index="date", columns="amfi_code", values="nav").sort_index().ffill()


def benchmark_returns(name_contains="nifty 100"):
    """Daily returns of one benchmark index (falls back to Nifty 50)."""
    import re
    b = pd.read_csv(RAW / "10_benchmark_indices.csv", parse_dates=["date"])

    def squash(text):
        """'NIFTY_100', 'Nifty 100 TRI' and 'nifty100' all become 'nifty100...'."""
        return re.sub(r"[^a-z0-9]", "", str(text).lower())

    names = b["index_name"].map(squash)
    for key in (name_contains, "nifty 50"):
        k = squash(key)
        sel = b[names.str.contains(k, na=False)
                & ~names.str.contains("mid|small|next", na=False)]
        if len(sel):
            print(f"  benchmark used: {sel['index_name'].iloc[0]}")
            return sel.set_index("date")["close_value"].sort_index().pct_change().dropna()
    raise ValueError("No Nifty 100 / Nifty 50 rows found. Index names in the file: "
                     + ", ".join(sorted(b["index_name"].astype(str).unique())))


def find_col(df, *keywords):
    """First column whose name contains any keyword, else None."""
    for k in keywords:
        for c in df.columns:
            if k in c.lower():
                return c
    return None


def save_chart(name):
    plt.tight_layout()
    plt.savefig(CH / name, dpi=130)
    plt.close()
    print("  saved", name)


def run_section(fn, *args):
    """Run one section; if it fails, print the error and carry on."""
    import traceback
    try:
        print(f"== {fn.__name__}")
        return fn(*args)
    except Exception:
        print(f"!! {fn.__name__} FAILED:")
        traceback.print_exc()
        return None