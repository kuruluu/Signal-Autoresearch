"""Capture and score the registered UNG pre-release quote amendment."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from paperlab.broker import Alpaca
from researchlab.allocation_quotes import select_quote
from researchlab.gas_storage_calendar import BASE, DIRECTORY
from researchlab.gas_storage_capture import Capture, WINDOWS, quote_window
from researchlab.gas_storage_score import score, verify_saved_quotes
from researchlab.research_review import read_records, require_review_complete

AMENDMENT = DIRECTORY / "ung_amended_decisions.jsonl"


def inputs():
    weeks = json.loads((DIRECTORY / "eligible_weeks.json").read_text())
    rows = [json.loads(line) for line in (DIRECTORY / "ung_raw_quotes.jsonl").read_text().splitlines()]
    quotes = {(r["date"], r["window"]): r["quote"] for r in rows}
    expected = {(w[day], window) for w in weeks if not w["exclusion"]
                for day in ("wednesday", "thursday") for window in WINDOWS}
    if quotes.keys() != expected or len(rows) != len(quotes):
        raise ValueError("Invalid original capture")
    verify_saved_quotes(quotes)
    days = [w[key] for w in weeks if not w["exclusion"]
            and all(quotes[w[d], k] is not None for d in ("wednesday", "thursday")
                    for k in WINDOWS if k != "decision")
            for key in ("wednesday", "thursday")]
    if len(days) != 186:
        raise ValueError("Amendment calendar mismatch")
    return weeks, quotes, days


def bounds(day):
    _, end = quote_window(day, "decision")
    return end - pd.Timedelta(minutes=1), end


def decision(capture, day):
    start, end = bounds(day)
    params = dict(start=start.isoformat(), end=end.isoformat(), feed="sip", sort="desc", limit=10000)
    tokens = set()
    while True:
        response = capture.request(params)
        rows = response["quotes"] or []
        quote = select_quote(
            (r for r in rows if pd.Timestamp(r["t"]) != end), start, end
        )
        if quote or not response.get("next_page_token"):
            return quote
        token = response["next_page_token"]
        if token in tokens:
            raise ValueError("Repeated quote page")
        tokens.add(token)
        params["page_token"] = token


def stored(days):
    records = {}
    if AMENDMENT.exists():
        for line in AMENDMENT.read_text().splitlines():
            row = json.loads(line)
            day, quote = row["date"], row["quote"]
            if day not in days or day in records:
                raise ValueError("Invalid amended capture entry")
            start, end = bounds(day)
            if quote is not None and (
                select_quote([quote], start, end) is None or pd.Timestamp(quote["t"]) >= end
            ):
                raise ValueError("Amended quote outside pre-release window")
            records[day] = quote
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", action="store_true")
    args = parser.parse_args()
    require_review_complete(BASE, read_records(BASE / "cycles.jsonl"))
    weeks, quotes, days = inputs()
    saved = stored(days)
    if args.score:
        if set(saved) != set(days):
            raise ValueError("Amended capture incomplete")
        for date, quote in saved.items():
            quotes[date, "decision"] = quote
        ages = [(bounds(date)[1] - pd.Timestamp(quote["t"])).total_seconds()
                for date, quote in saved.items() if quote is not None]
        result = score(weeks, quotes)
        result["decision_quote_age_seconds"] = dict(
            median=float(np.median(ages)), max=max(ages), count=len(ages),
        )
        directory = DIRECTORY / "amended"
        directory.mkdir(exist_ok=True)
        (directory / "RESULTS.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result))
        return
    pending = [day for day in days if day not in saved]
    capture = Capture(Alpaca("sip"))
    with AMENDMENT.open("a", encoding="utf-8") as out, ThreadPoolExecutor(max_workers=4) as pool:
        for day, quote in zip(pending, pool.map(lambda day: decision(capture, day), pending)):
            out.write(json.dumps(dict(date=day, quote=quote)) + "\n")
            out.flush()
    records = stored(days)
    print(dict(requested=len(days), captured=len(records),
               available=sum(q is not None for q in records.values())), flush=True)


if __name__ == "__main__":
    main()
