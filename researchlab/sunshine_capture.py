"""Capture bounded weather and equity inputs for NYC-SUN-H01 and NYC-SUN-M01."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
from statistics import mean
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from paperlab.broker import Alpaca
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE / "sunshine_audit"
NY = ZoneInfo("America/New_York")
PRICE_URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?"
    "period1=378691200&period2=883612800&interval=1d"
)


def get(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as response:
        return response.read()


def weather(year):
    historical = year < 2000
    url = f"https://www.ncei.noaa.gov/pub/data/noaa/{year}/725030-14732-{year}.gz"
    data = get(url)
    observations = defaultdict(set)
    for row in gzip.decompress(data).splitlines():
        if row[4:15] != b"72503014732":
            raise ValueError("Unexpected weather station")
        t = datetime.strptime(row[15:27].decode(), "%Y%m%d%H%M").replace(
            tzinfo=timezone.utc).astimezone(NY)
        if t.year != year or t.weekday() >= 5:
            continue
        minute = t.hour*60 + t.minute
        if historical and 360 <= minute <= 960:
            codes = re.findall(rb"GF1(0[0-8])", row[105:])
            observations[t].update(map(int, codes))
        if not historical and 360 <= minute < 540:
            codes = [int(v) for v in re.findall(rb"GA[1-6](0[0-8])[01459]", row[105:])]
            if codes:
                observations[t].add(max(codes))
    chosen = {}
    for t, codes in sorted(observations.items()):
        if len(codes) == 1:
            chosen.setdefault((t.date().isoformat(), t.hour), next(iter(codes)))
    by_day = defaultdict(list)
    for (day, _), code in chosen.items():
        by_day[day].append(code)
    minimum = 6 if historical else 2
    daily = {d: mean(values) for d, values in by_day.items() if len(values) >= minimum}
    return daily, hashlib.sha256(data).hexdigest()


def prices():
    index = json.loads(get(PRICE_URL))["chart"]["result"][0]
    dates = [datetime.fromtimestamp(t, NY).date().isoformat() for t in index["timestamp"]]
    closes = index["indicators"]["quote"][0]["close"]
    if (len(dates) != 4046 or dates != sorted(set(dates)) or dates[0] != "1982-01-04"
            or dates[-1] != "1997-12-31" or any(p is None or p <= 0 for p in closes)):
        raise ValueError("Unexpected historical index coverage")
    broker = Alpaca("sip")
    sessions = [r["date"] for r in broker.calendar("2016-01-01", "2023-12-31")
                if r["open"] == "09:30" and r["close"] == "16:00"]
    result = broker.request("/v2/stocks/bars", dict(
        symbols="SPY", timeframe="1Day", start="2016-01-01", end="2023-12-31",
        adjustment="raw", feed="sip", limit=10000,
    ), data=True)
    rows = result["bars"]["SPY"]
    raw = {r["t"][:10]: [r["o"], r["c"]] for r in rows}
    if (not sessions or result.get("next_page_token") or len(raw) != len(rows)
            or any(not "2016-01-01" <= d <= "2023-12-31" for d in raw)
            or any(p <= 0 for pair in raw.values() for p in pair)
            or not set(sessions) <= raw.keys()):
        raise ValueError("Unexpected modern SPY coverage")
    return dict(zip(dates, closes, strict=True)), {d: raw[d] for d in sessions}


if __name__ == "__main__":
    require_review_complete(BASE, read_records(BASE / "cycles.jsonl"))
    years = [*range(1982, 1998), *range(2011, 2024)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        price_future = pool.submit(prices)
        sources = list(pool.map(weather, years))
        historical, modern = price_future.result()
    daily = {d: v for values, _ in sources for d, v in values.items()}
    payload = dict(cloud=daily, historical=historical, modern=modern)
    raw = json.dumps(payload, sort_keys=True).encode()
    (OUT / "sunshine_raw_join_inputs.json").write_bytes(raw)
    quality = {
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "weather_source_sha256": dict(zip(years, [digest for _, digest in sources], strict=True)),
        "coverage": {
            label: [sum(d in daily for d in prices_by_day), len(prices_by_day)]
            for label, prices_by_day in (("historical", historical), ("modern", modern))
        },
    }
    (OUT / "INPUT_QUALITY.json").write_text(json.dumps(quality, indent=2) + "\n", encoding="utf-8")
    print(quality["coverage"])
