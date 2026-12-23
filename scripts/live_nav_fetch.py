import requests
import pandas as pd 
from pathlib import Path 
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

schemes = {
    "125497": "HDFC Top 100",
    "119551": "SBI Bluechip",
    "120503": "ICICI Pru Bluechip",
    "118632": "Nippon Indian Large Cap",
    "119092": "Axis Bluechip",
    "120841": "Kotak Bluechip"

}

def fetch_nav(code):
    url = f"https://api.mfapi.in/mf/{code}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    result = response.json()
    return pd.DataFrame(result["data"])

for code, name in schemes.items():
    df = fetch_nav(code)
    df.to_csv(RAW_DIR / f"nav_{code}.csv",index=False)
    print(name, df.shape)