"""Capture the registered UNG SIP windows with local resumable storage."""
import hashlib
import json
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from paperlab.broker import Alpaca, ApiError
from researchlab.allocation_quotes import select_quote
from researchlab.gas_storage_calendar import BASE, DIRECTORY, END, START
from researchlab.research_review import read_records, require_review_complete

WINDOWS = {
    "decision": ("10:29:55", 5),
    "immediate": ("10:30:00", 2),
    "five": ("10:35:00", 2),
    "delayed": ("11:00:00", 2),
}


def quote_window(date, window):
    if not START <= date <= END:
        raise ValueError("Date outside registered sample")
    clock, seconds = WINDOWS[window]
    start = pd.Timestamp(f"{date} {clock}", tz="America/New_York")
    return start, start + pd.Timedelta(seconds=seconds)


class Capture:
    def __init__(self, broker, symbol="UNG"):
        self.broker = broker
        self.symbol = symbol
        self.lock = threading.Lock()
        self.next_request = 0.0

    def request(self, params):
        for attempt in range(5):
            with self.lock:
                delay = max(0, self.next_request - time.monotonic())
                time.sleep(delay)
                self.next_request = time.monotonic() + 0.36
            try:
                return self.broker.request(f"/v2/stocks/{self.symbol}/quotes", params, data=True)
            except ApiError as exc:
                if exc.status not in (429, 500, 502, 503, 504) or attempt == 4:
                    raise
                time.sleep(2 ** (attempt + 1))

    def quote(self, task):
        date, window = task
        start, end = quote_window(date, window)
        params = dict(start=start.isoformat(), end=end.isoformat(), feed="sip",
                      limit=10000, sort="asc")
        tokens = set()
        while True:
            response = self.request(params)
            rows = response["quotes"] or []
            quote = select_quote(rows, start, end)
            if quote and (window != "decision" or pd.Timestamp(quote["t"]) < end):
                return quote
            token = response.get("next_page_token")
            if not token:
                return None
            if token in tokens:
                raise ValueError("Repeated quote page")
            tokens.add(token)
            params["page_token"] = token


def main():
    require_review_complete(BASE, read_records(BASE / "cycles.jsonl"))
    calendar = (DIRECTORY / "eligible_weeks.json").read_bytes()
    audit = json.loads((DIRECTORY / "quality_summary.json").read_text())
    if hashlib.sha256(calendar).hexdigest() != audit["calendar_sha256"]:
        raise ValueError("Frozen calendar hash mismatch")
    tasks = [(week[day], window)
             for week in json.loads(calendar) if not week["exclusion"]
             for day in ("wednesday", "thursday") for window in WINDOWS]
    path = DIRECTORY / "ung_raw_quotes.jsonl"
    saved = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            key = row["date"], row["window"]
            if key in saved or key not in tasks:
                raise ValueError("Invalid stored capture entry")
            saved[key] = row["quote"]
    pending = [task for task in tasks if task not in saved]
    capture = Capture(Alpaca("sip"))
    print(f"Scheduled {len(tasks)} windows, {len(pending)} outstanding", flush=True)
    with path.open("a", encoding="utf-8") as out, ThreadPoolExecutor(max_workers=4) as pool:
        for count, ((date, window), quote) in enumerate(zip(pending, pool.map(capture.quote, pending)), 1):
            saved[date, window] = quote
            out.write(json.dumps(dict(date=date, window=window, quote=quote)) + "\n")
            out.flush()
            if count % 100 == 0:
                print(f"Captured {count}/{len(pending)} outstanding windows", flush=True)
    missing = Counter(window for (_, window), quote in saved.items() if quote is None)
    print(dict(captured=len(saved), missing=dict(missing)), flush=True)


if __name__ == "__main__":
    main()
