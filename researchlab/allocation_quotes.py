"""Date-bounded SIP quote lookup for the registered execution model."""
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd


def select_quote(rows, start, end):
    for row in rows:
        ts = pd.Timestamp(row["t"])
        if not start <= ts <= end:
            raise ValueError("Quote outside requested interval")
        if 0 < row["bp"] <= row["ap"] and row["bs"] > 0 and row["as"] > 0:
            return {k: row[k] for k in ("t", "bp", "ap", "bs", "as")}
    return None


def first_quote(symbol, date, headers):
    if symbol not in {"SPY", "IEF"} or not "2026-01-01" <= date <= "2026-11-30":
        raise ValueError("Symbol or date outside registered sample")
    start = pd.Timestamp(date + " 09:31:00", tz="America/New_York")
    end = start + pd.Timedelta(seconds=2)
    params = dict(start=start.isoformat(), end=end.isoformat(), feed="sip", limit=10000, sort="asc")
    seen = set()
    while True:
        url = f"https://data.alpaca.markets/v2/stocks/{symbol}/quotes?{urlencode(params)}"
        with urlopen(Request(url, headers=headers), timeout=15) as response:
            page = json.load(response)
        quote = select_quote(page.get("quotes") or [], start, end)
        if quote is not None:
            return quote
        token = page.get("next_page_token")
        if not token:
            return None
        if token in seen:
            raise ValueError("Repeated quote continuation token")
        seen.add(token)
        params["page_token"] = token
