"""Parse and reconcile issuer cash distributions for the allocation forward test."""
import html
import io
import json
import math
import hashlib
from pathlib import Path

import openpyxl
import pandas as pd

from .allocation_2026_distributions import IEF, SPY, datestr
from .allocation_forward_capture import END, START, completed_session


def add(records, ex_date, payable, rate):
    if ex_date in records or payable < ex_date or not math.isfinite(rate) or rate <= 0:
        raise ValueError(f"Invalid distribution dated {ex_date}")
    records[ex_date] = {"payable_date": payable, "rate": rate}


def spy_records(raw):
    book = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    records = {}
    try:
        for _, symbol, _, ex, _, pay, rate, short_gain, long_gain, _ in book.active.values:
            if symbol != "SPY":
                continue
            day = datestr(ex, "%m/%d/%Y")
            if START <= day <= END:
                total = sum(float(value or 0) for value in (rate, short_gain, long_gain))
                add(records, day, datestr(pay, "%m/%d/%Y"), total)
    finally:
        book.close()
    return records


def ief_records(raw):
    page = html.unescape(raw.decode())
    decoder = json.JSONDecoder()

    def field(key):
        needle = '"' + key + '":{'
        start = page.index(needle) + len(needle) - 1
        return decoder.raw_decode(page[start:])[0]["formattedValue"]

    records = {}
    for ex, pay, rate in zip(*(field(k) for k in ("exDate", "payableDate", "totalDistribution")),
                             strict=True):
        day = datestr(ex, "%b %d, %Y")
        if START <= day <= END:
            add(records, day, datestr(pay, "%b %d, %Y"), float(rate.replace("$", "").replace(",", "")))
    return records


def reconcile(old, new):
    """Keep disappeared or revised rows visible for investigation."""
    for day, record in old.items():
        if new.get(day) != record:
            raise ValueError(f"Issuer record changed or disappeared for {day}")
    return dict(sorted(new.items()))


def snapshot(day, now, folder, get_source):
    """Save a dated snapshot of confirmed ex-dates and source fingerprints."""
    completed_session(day, now)
    target = folder / f"{day}.json"
    if target.exists():
        return target
    later = sorted(folder.glob("*.json"))
    if later and later[-1].stem > day:
        raise ValueError("Cannot backdate a current issuer snapshot")
    prior = json.loads(later[-1].read_text(encoding="utf-8"))["distributions"] if later else {}
    sources = {}
    distributions = {}
    for symbol, url, parse in (("SPY", SPY, spy_records), ("IEF", IEF, ief_records)):
        raw = get_source(url)
        sources[symbol] = {"url": url, "sha256": hashlib.sha256(raw).hexdigest()}
        confirmed = {ex: event for ex, event in parse(raw).items() if ex <= day}
        distributions[symbol] = reconcile(prior.get(symbol, {}), confirmed)
    result = {"captured_utc": now.isoformat(), "through_session": day,
              "sources": sources, "distributions": distributions}
    folder.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    return target


if __name__ == "__main__":
    import argparse
    from .allocation_2026_distributions import fetch

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session")
    args = parser.parse_args()
    cache = Path(__file__).resolve().parents[1] / "research/data/allocation_forward_issuer"
    print(snapshot(args.session, pd.Timestamp.now(tz="UTC"), cache, fetch).name)

