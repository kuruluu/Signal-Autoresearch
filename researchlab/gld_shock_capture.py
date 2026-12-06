"""Freeze bounded consolidated ETF bars and a reconciled SPY dividend ledger."""
import hashlib
import json
from pathlib import Path

from paperlab.broker import Alpaca
from researchlab.muni_cef_capture import pages
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE / "gold_safe_haven_audit"
START, END = "2016-01-01", "2023-12-31"


def capture(broker):
    sessions = [r["date"] for r in broker.calendar(START, END)]
    if len(sessions) != 2012 or sessions != sorted(set(sessions)) or not all(START <= d <= END for d in sessions):
        raise ValueError("Unexpected exchange calendar")
    market = {}
    for symbol in ("SPY", "GLD"):
        result = broker.request("/v2/stocks/bars", dict(
            symbols=symbol, timeframe="1Day", start=START, end=END,
            adjustment="raw", feed="sip", limit=10000,
        ), data=True)
        rows = result["bars"][symbol]
        bars = {r["t"][:10]: [r["o"], r["c"]] for r in rows}
        if (result.get("next_page_token") or len(rows) != len(bars) or set(bars) != set(sessions)
                or any(min(pair) <= 0 for pair in bars.values())):
            raise ValueError(f"Unexpected {symbol} price coverage")
        market[symbol] = bars
    ledger = json.loads((OUT/"DIVIDEND_LEDGER.json").read_text(encoding="utf-8"))
    actions = {}
    for response in pages(broker, "/v1/corporate-actions", dict(
            symbols="SPY", types="cash_dividend", start=START, end=END, limit=1000)):
        for row in response["corporate_actions"].get("cash_dividends", []):
            day, rate = row["ex_date"], float(row["rate"])
            if day in actions or day not in ledger or abs(rate-ledger[day][0]) > .00051:
                raise ValueError("Invalid dividend")
            actions[day] = ledger[day]
    if set(ledger)-set(actions) != {"2016-03-18", "2018-06-15", "2023-12-15"}:
        raise ValueError("Unexpected action coverage gap")
    quarters = {(d[:4], (int(d[5:7])-1)//3) for d in ledger}
    if (len(ledger) != 32 or len(quarters) != 32 or set(ledger)-set(sessions)
            or any(rate <= 0 or pay < day for day,(rate,pay) in ledger.items())):
        raise ValueError("Incomplete quarterly distribution coverage")
    return dict(sessions=sessions, market=market, dividends=ledger)


if __name__ == "__main__":
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    inputs = capture(Alpaca("sip"))
    raw = json.dumps(inputs, sort_keys=True).encode()
    (OUT/"gld_shock_raw_inputs.json").write_bytes(raw)
    summary = dict(sessions=len(inputs["sessions"]), dividends=len(inputs["dividends"]),
                   supplemental_ex_dates=["2016-03-18", "2018-06-15", "2023-12-15"],
                   input_sha256=hashlib.sha256(raw).hexdigest())
    (OUT/"INPUT_QUALITY.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(summary)
