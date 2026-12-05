"""Capture date-bounded inputs for the registered DBC replay."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from paperlab.broker import Alpaca
from researchlab.allocation_quotes import select_quote
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
START, END = "2016-04-01", "2023-12-31"
# DBC annual filing distribution notes. In 2018 the second broker row
# repeats the rate on the issuer's record date.
PAYMENTS = {
    "2018-12-24": ("2018-12-31", 0.18853),
    "2019-12-23": ("2019-12-31", 0.25383),
    "2022-12-19": ("2022-12-23", 0.14467),
    "2023-12-18": ("2023-12-22", 1.08926),
}


def capture(broker):
    sessions = [row["date"] for row in broker.calendar(START, END)]
    if sessions != sorted(set(sessions)) or not all(START <= d <= END for d in sessions):
        raise ValueError("Invalid calendar coverage")
    boundaries = {}
    for date in sessions:
        boundaries.setdefault(str(pd.Period(date, freq="Q")), date)
    expected = pd.period_range("2016Q2", "2023Q4", freq="Q").astype(str).tolist()
    if list(boundaries) != expected:
        raise ValueError("Quarter missing from calendar")
    dates = [*boundaries.values(), sessions[-1]]

    def quote(date):
        start = pd.Timestamp(date + " 09:31:00", tz="America/New_York")
        end = start + pd.Timedelta(minutes=4)
        params = dict(start=start.isoformat(), end=end.isoformat(), feed="sip",
                      limit=10000, sort="asc")
        tokens = set()
        while True:
            response = broker.request("/v2/stocks/DBC/quotes", params, data=True)
            result = select_quote(response["quotes"] or [], start, end)
            if result or not response.get("next_page_token"):
                return result
            token = response["next_page_token"]
            if token in tokens:
                raise ValueError("Repeated quote page")
            tokens.add(token)
            params["page_token"] = token

    with ThreadPoolExecutor(max_workers=3) as pool:
        quotes = dict(zip(dates, pool.map(quote, dates)))
    missing = [date for date, quote in quotes.items() if quote is None]
    if missing:
        raise ValueError(f"Missing eligible boundary quotes: {missing}")
    bars = broker.request("/v2/stocks/bars", dict(
        symbols="DBC", timeframe="1Day", start=START, end=END, adjustment="raw",
        feed="sip", sort="asc", limit=10000), data=True)
    closes = {pd.Timestamp(row["t"]).tz_convert("America/New_York").date().isoformat():
              row["c"] for row in bars["bars"]["DBC"]}
    if (bars.get("next_page_token") or len(closes) != len(bars["bars"]["DBC"])
            or set(closes) != set(sessions) or any(price <= 0 for price in closes.values())):
        raise ValueError("Invalid daily close coverage")
    response = broker.request("/v1/corporate-actions", dict(
        symbols="DBC", types="cash_dividend,forward_split,reverse_split",
        start="2016-01-01", end=END), data=True)
    actions = response["corporate_actions"]
    if response.get("next_page_token") or set(actions) - {"cash_dividends"}:
        raise ValueError("Unresolved actions or pagination")
    dividends = []
    for action in actions.get("cash_dividends", []):
        ex_date, rate = action["ex_date"], float(action["rate"])
        if action["symbol"] != "DBC" or ex_date not in closes:
            raise ValueError("Unresolved cash distribution")
        if ex_date == "2018-12-26" and rate == 0.18853:
            continue
        pay_date, expected_rate = PAYMENTS[ex_date]
        if rate != expected_rate:
            raise ValueError("Broker and issuer distribution rates differ")
        dividends.append(dict(ex_date=ex_date, payable_date=pay_date, rate=rate))
    if sorted(row["ex_date"] for row in dividends) != sorted(PAYMENTS):
        raise ValueError("Missing or duplicate reconciled distribution")
    return dict(boundaries=boundaries, quotes=quotes, closes=closes, dividends=dividends)


if __name__ == "__main__":
    require_review_complete(BASE, read_records(BASE / "cycles.jsonl"))
    result = capture(Alpaca("sip"))
    directory = BASE / "commodity_fx_audit"
    (directory / "dbc_raw_input.json").write_text(json.dumps(result), encoding="utf-8")
    summary = dict(sessions=len(result["closes"]), boundaries=len(result["quotes"]),
                   dividends=len(result["dividends"]), source_range=[START, END])
    (directory / "quality_summary.json").write_text(json.dumps(summary, indent=2),
                                                    encoding="utf-8")
    print(summary)
