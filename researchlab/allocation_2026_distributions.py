"""Extract only the registered 2026 distribution window from issuer sources."""
import hashlib
import html
import io
import json
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

import openpyxl

START, END = "2026-01-01", "2026-11-30"
SPY = "https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx"
IEF = "https://www.ishares.com/us/products/239456/ishares-710-year-treasury-bond-etf"


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as response:
        return response.read()


def datestr(value, date_format):
    return datetime.strptime(value, date_format).date().isoformat()


def load_spy():
    book = openpyxl.load_workbook(io.BytesIO(fetch(SPY)), read_only=True, data_only=True)
    records = {}
    for _, symbol, _, ex, _, pay, rate, short_gain, long_gain, _ in book.active.values:
        if symbol != "SPY":
            continue
        date = datestr(ex, "%m/%d/%Y")
        if START <= date <= END:
            if date in records or float(short_gain or 0) or float(long_gain or 0):
                raise ValueError("Unexpected SPY distribution composition")
            records[date] = dict(payable_date=datestr(pay, "%m/%d/%Y"), rate=float(rate))
    return records


def load_ief():
    page = html.unescape(fetch(IEF).decode())
    def field(key):
        offset = page.index('"' + key + '":{') + len(key) + 3
        return json.JSONDecoder().raw_decode(page[offset:])[0]["formattedValue"]
    records = {}
    fields = [field(key) for key in ("exDate", "payableDate", "totalDistribution")]
    for ex, pay, rate in zip(*fields, strict=True):
        date = datestr(ex, "%b %d, %Y")
        if START <= date <= END:
            if date in records:
                raise ValueError("Duplicate IEF distribution date")
            records[date] = dict(payable_date=datestr(pay, "%b %d, %Y"),
                                 rate=float(rate.replace("$", "").replace(",", "")))
    return records


def main():
    root = Path(__file__).resolve().parents[1]
    out = root / "research/replication_first/allocation_band_2026_001"
    data = {"spy": load_spy(), "ief": load_ief()}
    counts = {symbol: len(rows) for symbol, rows in data.items()}
    if counts != {"spy": 3, "ief": 10}:
        raise ValueError(f"Review issuer completeness: {counts}")
    audit = {"counts": counts, "sources": {"spy": SPY, "ief": IEF}, "hashes": {}}
    for symbol, rows in data.items():
        if any(not (row["payable_date"] >= date and row["rate"] > 0) for date, row in rows.items()):
            raise ValueError("Invalid distribution")
        path = root / f"research/data/allocation_band_2026_{symbol}_issuer.json"
        with path.open("x", encoding="utf-8") as f:
            json.dump(rows, f, sort_keys=True)
        audit["hashes"][path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    with (out / "quality_summary.json").open("x", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)
    print(counts)


if __name__ == "__main__":
    main()
