"""Capture and audit bounded municipal closed-end fund study inputs."""
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from paperlab.broker import Alpaca

DIRECTORY = Path("research/replication_first/muni_cef_january_audit")
FUNDS = "NAD NEA NEV NIM NMI NMZ NUV NUW NVG NXP NXQ NXR NZF".split()
SYMBOLS = sorted([*FUNDS, "MUB"])
START, END = "2017-01-01", "2023-12-31"
EXITS = {"NEV": "2022-06-03", "NXQ": "2021-12-03", "NXR": "2021-12-03"}


def pages(broker, endpoint, params):
    tokens = set()
    params = params.copy()
    while True:
        response = broker.request(endpoint, params, data=True)
        yield response
        token = response.get("next_page_token")
        if not token:
            break
        if token in tokens:
            raise ValueError("Repeated page token")
        tokens.add(token)
        params["page_token"] = token


def capture(broker):
    sessions = [row["date"] for row in broker.calendar(START, END)]
    if sessions != sorted(set(sessions)) or any(not START <= day <= END for day in sessions):
        raise ValueError("Invalid calendar")
    symbols = ",".join(SYMBOLS)
    dates = defaultdict(dict)
    for page in pages(broker, "/v2/stocks/bars", dict(
        symbols=symbols, start=START, end=END, timeframe="1Day", feed="sip",
        adjustment="raw", sort="asc", limit=10000,
    )):
        for symbol, bars in page["bars"].items():
            for row in bars:
                # Daily quote date is the market session date for these U.S. bars.
                ts = datetime.fromisoformat(row["t"].replace("Z", "+00:00"))
                if ts.tzinfo != timezone.utc or ts.hour not in (4, 5):
                    raise ValueError("Unexpected daily bar timestamp")
                date = ts.date().isoformat()
                if date in dates[symbol] or min(row["o"], row["c"]) <= 0:
                    raise ValueError("Duplicate or invalid bar")
                dates[symbol][date] = [row["o"], row["c"]]
    if set(dates) != set(SYMBOLS):
        raise ValueError("Unexpected symbol coverage")
    for symbol in SYMBOLS:
        if set(dates[symbol]) != {day for day in sessions if day <= EXITS.get(symbol, END)}:
            raise ValueError(f"Unexpected date coverage for {symbol}")

    distributions, other = [], []
    for page in pages(broker, "/v1/corporate-actions", dict(
        symbols=symbols, start=START, end=END,
        types="cash_dividend,forward_split,reverse_split", limit=1000,
    )):
        for kind, rows in page["corporate_actions"].items():
            if kind == "cash_dividends":
                distributions.extend(rows)
            else:
                other.extend(dict(kind=kind, action=row) for row in rows)
    counts = Counter()
    for row in distributions:
        symbol, date = row["symbol"], row["ex_date"]
        if (symbol not in SYMBOLS or not START <= date <= END or float(row["rate"]) <= 0):
            raise ValueError("Unexpected distribution")
        counts[symbol, date] += 1
    summary = dict(
        sessions=len(sessions), symbols=len(dates), distributions=len(distributions),
        same_ex_date_count=sum(n > 1 for n in counts.values()),
        out_of_session_count=sum(d not in dates[s] for s, d in counts),
        other_actions=len(other),
        records_by_symbol=dict(Counter(row["symbol"] for row in distributions)),
    )
    return dict(sessions=sessions, bars=dict(dates), distributions=distributions,
                other_actions=other), summary


if __name__ == "__main__":
    panel, summary = capture(Alpaca("sip"))
    (DIRECTORY / "muni_raw_panel.json").write_text(json.dumps(panel), encoding="utf-8")
    (DIRECTORY / "quality_summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                    encoding="utf-8")
    print(summary)
