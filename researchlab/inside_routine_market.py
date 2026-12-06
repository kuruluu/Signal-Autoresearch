"""Capture bounded raw bars and corporate actions for the insider diagnostic."""
import hashlib
import json
from bisect import bisect_left
from collections import Counter, defaultdict

from paperlab.broker import Alpaca
from researchlab.inside_routine_events import DIRECTORY, END, START
from researchlab.muni_cef_capture import pages


def frozen():
    payload = (DIRECTORY/"insider_raw_frozen_events.json").read_text(encoding="utf-8")
    audit = json.loads((DIRECTORY/"event_quality.json").read_text())
    if hashlib.sha256(payload.encode()).hexdigest() != audit["canonical_sha256"]:
        raise ValueError("Frozen event list changed")
    return json.loads(payload)


def capture(broker, sample):
    events, sessions = sample["events"], sample["sessions"]
    symbols = sorted({e["ticker"] for e in events} | {"SPY"})
    bars, actions = defaultdict(dict), defaultdict(list)
    base = dict(start=START, end=END)
    for i in range(0, len(symbols), 25):
        batch = ",".join(symbols[i:i+25])
        for response in pages(broker, "/v2/stocks/bars", dict(
            **base, symbols=batch, timeframe="1Day", adjustment="raw", feed="sip", limit=10000,
        )):
            for symbol, rows in response["bars"].items():
                for row in rows:
                    day = row["t"][:10]
                    if day in bars[symbol] or not START <= day <= END:
                        raise ValueError("Invalid daily bar date")
                    bars[symbol][day] = [row[k] for k in ("o","c","v")]
        for response in pages(broker, "/v1/corporate-actions", dict(
            **base, symbols=batch, types=("cash_dividend,forward_split,reverse_split,"
                                         "stock_merger,cash_merger,stock_and_cash_merger,name_change"),
            limit=1000,
        )):
            for kind, rows in response["corporate_actions"].items():
                for row in rows:
                    symbol = row.get("symbol") or row.get("old_symbol") or row.get("acquiree_symbol")
                    if not symbol:
                        raise ValueError(f"No corporate action symbol in {kind}")
                    actions[symbol].append(dict(kind=kind, **row))
    missing = Counter()
    for event in events:
        entry, exit = (bisect_left(sessions, event[key]) for key in ("entry","exit"))
        window = sessions[entry-21:exit+1]
        if any(day not in bars[event["ticker"]] or day not in bars["SPY"] for day in window):
            missing["routine" if event["routine"] else "opportunistic"] += 1
    summary = dict(symbols=len(bars), events=len(events), events_missing_bars=dict(missing),
                   actions=dict(Counter(row["kind"] for rows in actions.values() for row in rows)))
    return dict(bars=dict(bars), actions=dict(actions)), summary


if __name__ == "__main__":
    panel, summary = capture(Alpaca("sip"), frozen())
    (DIRECTORY/"insider_raw_market.json").write_text(json.dumps(panel), encoding="utf-8")
    (DIRECTORY/"market_quality.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(summary)
