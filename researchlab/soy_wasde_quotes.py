"""Collect only registered SOYB quote windows with local checkpoints."""
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial

import pandas as pd

from paperlab.broker import Alpaca
from researchlab.allocation_quotes import select_quote
from researchlab.gas_storage_capture import Capture
from researchlab.soy_wasde_calendar import DIRECTORY, END, START

WINDOWS = {"pre": ("11:58:00", 120), "five": ("12:05:00", 60),
           "thirty": ("12:30:00", 60)}


def calendar():
    raw = (DIRECTORY / "frozen_calendar.json").read_text(encoding="utf-8")
    audit = json.loads((DIRECTORY / "calendar_quality.json").read_text())
    if hashlib.sha256(raw.encode("utf-8")).hexdigest() != audit["calendar_sha256"]:
        raise ValueError("Frozen calendar hash changed")
    return json.loads(raw)


def bounds(date, window):
    if not START <= date <= END:
        raise ValueError("Quote date outside registered window")
    clock, seconds = WINDOWS[window]
    start = pd.Timestamp(f"{date} {clock}", tz="America/New_York")
    return start, start + pd.Timedelta(seconds=seconds)


def quote_for(capture, task):
    date, window = task
    start, end = bounds(date, window)
    params = dict(start=start.isoformat(), end=end.isoformat(), feed="sip",
                  sort="desc" if window == "pre" else "asc", limit=10000)
    tokens = set()
    while True:
        response = capture.request(params)
        rows = response["quotes"] or []
        result = select_quote((r for r in rows if pd.Timestamp(r["t"]) != end), start, end)
        token = response.get("next_page_token")
        if result or not token:
            return result
        if token in tokens:
            raise ValueError("Repeated continuation token")
        tokens.add(token)
        params["page_token"] = token


def tasks_for(pairs):
    return [(p[side], w) for p in pairs if p["control"]
            for side in ("release", "control") for w in WINDOWS]


def read_quotes(path, tasks):
    quotes = {}
    if not path.exists():
        return quotes
    expected = set(tasks)
    for line in path.read_text().splitlines():
        row = json.loads(line)
        key = row["date"], row["window"]
        if key in quotes or key not in expected:
            raise ValueError("Duplicate or unexpected saved quote")
        quote = row["quote"]
        if quote:
            start, end = bounds(*key)
            if select_quote([quote], start, end) is None or pd.Timestamp(quote["t"]) >= end:
                raise ValueError("Saved quote violates timing or quote constraints")
        quotes[key] = quote
    return quotes


if __name__ == "__main__":
    tasks = tasks_for(calendar())
    path = DIRECTORY / "soy_raw_quotes.jsonl"
    existing = read_quotes(path, tasks)
    pending = [task for task in tasks if task not in existing]
    capture = Capture(Alpaca("sip"), symbol="SOYB")
    with path.open("a", encoding="utf-8") as out, ThreadPoolExecutor(max_workers=4) as pool:
        for (date, window), result in zip(pending, pool.map(partial(quote_for, capture), pending)):
            out.write(json.dumps(dict(date=date, window=window, quote=result)) + "\n")
            out.flush()
    all_quotes = read_quotes(path, tasks)
    if all_quotes.keys() != set(tasks):
        raise ValueError("Incomplete capture")
    print(dict(windows=len(all_quotes),
               empty=dict(Counter(w for (_, w), r in all_quotes.items() if r is None))), flush=True)
