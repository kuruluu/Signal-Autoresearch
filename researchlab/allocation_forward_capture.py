"""Append-only quote capture for the registered allocation forward test."""
import argparse
import json
import math
import os
from pathlib import Path
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import exchange_calendars as xc
import pandas as pd

from paperlab.credentials import read_credentials
from .allocation_quotes import select_quote

START, END = "2026-12-07", "2027-12-31"
SYMBOLS = ("SPY", "IEF")
CACHE = Path(__file__).resolve().parents[1] / "research/data/allocation_forward_quotes"


def completed_session(day, now):
    if pd.Timestamp(day).date().isoformat() != day or not START <= day <= END:
        raise ValueError("Date outside registered window")
    calendar = xc.get_calendar("XNYS", start=START, end=END)
    if not calendar.is_session(day) or now <= calendar.session_close(day):
        raise ValueError("A completed registered exchange session is required")


def fetch(symbol, day, headers):
    begin = pd.Timestamp(f"{day} 09:31:00", tz="America/New_York")
    end = begin + pd.Timedelta(seconds=2)
    query = dict(start=begin.isoformat(), end=end.isoformat(), feed="sip", sort="asc", limit=10000)
    tokens = set()
    while True:
        url = f"https://data.alpaca.markets/v2/stocks/{symbol}/quotes?{urlencode(query)}"
        with urlopen(Request(url, headers=headers), timeout=15) as response:
            batch = json.load(response)
        quote = select_quote(batch.get("quotes") or [], begin, end)
        token = batch.get("next_page_token")
        if quote is not None or not token:
            return quote
        if token in tokens:
            raise ValueError("Repeated continuation token")
        tokens.add(token)
        query["page_token"] = token


def fetch_close(symbol, day, headers):
    start = pd.Timestamp(day, tz="America/New_York")
    end = start + pd.DateOffset(days=1)
    query = urlencode(dict(start=start.isoformat(), end=end.isoformat(), feed="sip",
                           adjustment="raw", timeframe="1Day", limit=10))
    url = f"https://data.alpaca.markets/v2/stocks/{symbol}/bars?{query}"
    with urlopen(Request(url, headers=headers), timeout=15) as response:
        batch = json.load(response)
    rows = batch.get("bars") or []
    if len(rows) != 1 or batch.get("next_page_token"):
        raise ValueError("Expected one daily closing bar")
    row = rows[0]
    if pd.Timestamp(row["t"]).tz_convert("America/New_York").date().isoformat() != day:
        raise ValueError("Unexpected daily closing bar date")
    if not math.isfinite(row["c"]) or row["c"] <= 0:
        raise ValueError("Invalid closing mark")
    return row["c"]


def capture(day, now, cache, get_quote, get_close):
    completed_session(day, now)
    target = cache / f"{day}.json"
    if target.exists():
        return target
    quotes = {symbol: get_quote(symbol, day) for symbol in SYMBOLS}
    closes = {symbol: get_close(symbol, day) for symbol in SYMBOLS}
    if any(not math.isfinite(close) or close <= 0 for close in closes.values()):
        raise ValueError("Invalid closing mark")
    record = {"date": day, "captured_utc": now.isoformat(), "feed": "sip",
              "quotes": quotes, "raw_closes": closes}
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=cache, delete=False) as stream:
        pending = Path(stream.name)
        json.dump(record, stream, indent=2)
        stream.write("\n")
    try:
        os.link(pending, target)
    except FileExistsError:
        pass
    finally:
        pending.unlink()
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", help="Completed exchange session in YYYY-MM-DD format")
    args = parser.parse_args()
    keys = read_credentials()
    if not all(keys.values()):
        raise RuntimeError("Alpaca credentials are unavailable")
    headers = {key.replace("_", "-"): val for key, val in keys.items()}
    target = capture(args.session, pd.Timestamp.now(tz="UTC"), CACHE,
                     lambda symbol, day: fetch(symbol, day, headers),
                     lambda symbol, day: fetch_close(symbol, day, headers))
    print(target.name)


if __name__ == "__main__":
    main()
