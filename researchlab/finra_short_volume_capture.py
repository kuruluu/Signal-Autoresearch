"""Capture the registered fixed-roster FINRA short-volume inputs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from paperlab.broker import Alpaca
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE / "short_volume_audit"
ROSTER = tuple(("MMM AXP AAPL BA CAT CVX CSCO KO DOW XOM GS HD INTC IBM JNJ JPM "
                "MCD MRK MSFT NKE PFE PG TRV UTX UNH VZ V WBA WMT DIS").split())
START, END = "2020-01-01", "2023-12-31"
BOUNDARY = "2020-04-03"
HEADER = "Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market"


def file_for(day):
    stamp = day.replace("-", "")
    url = f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{stamp}.txt"
    mapping = {("RTX" if name == "UTX" and day >= BOUNDARY else name): name for name in ROSTER}
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=12) as response:
        data = response.read()
        modified = response.headers.get("Last-Modified")
    lines = data.decode("ascii").splitlines()
    if len(lines) < 2 or lines[0] != HEADER or int(lines[-1]) != len(lines)-2:
        raise ValueError("Invalid FINRA header or trailer")
    rows = {}
    for line in lines[1:-1]:
        row_date, symbol, short, exempt, total, _ = line.split("|")
        if row_date != stamp:
            raise ValueError("Date mismatch")
        if symbol not in mapping:
            continue
        name = mapping[symbol]
        s, e, t = map(int, (short, exempt, total))
        if name in rows or not 0 <= e <= s <= t or t <= 0:
            raise ValueError(f"Invalid or duplicate member row: {symbol}")
        rows[name] = [s, t]
    return dict(rows=rows, source_rows=len(lines)-2, last_modified=modified,
                sha256=hashlib.sha256(data).hexdigest())


def fetch(day, path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        pass
    try:
        result = file_for(day)
    except (OSError, ValueError) as exc:
        return dict(error=f"{type(exc).__name__}: {exc}")
    path.write_text(json.dumps(result, sort_keys=True), encoding="utf-8")
    return result


if __name__ == "__main__":
    require_review_complete(BASE, read_records(BASE / "cycles.jsonl"))
    sessions = [r["date"] for r in Alpaca("sip").calendar(START, END)]
    if not sessions or sessions != sorted(set(sessions)) or not all(START <= d <= END for d in sessions):
        raise ValueError("Invalid calendar")
    cache = OUT / "finra_raw_session_cache"
    cache.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = dict(zip(sessions, pool.map(lambda d: fetch(d, cache/f"{d}.json"), sessions), strict=True))
    raw = json.dumps(results, sort_keys=True).encode()
    (OUT / "finra_raw_volume_inputs.json").write_bytes(raw)
    coverage = {key: dict(files=0, sessions=0, signal_eligible=0, formations=0)
                for key in ("2020-2021", "2022-2023")}
    for i, day in enumerate(sessions):
        group = coverage["2020-2021" if day < "2022" else "2022-2023"]
        group["sessions"] += 1
        group["files"] += "rows" in results[day]
        if 4 <= i < len(sessions)-22:
            group["formations"] += 1
            window = sessions[i-4:i+1]
            available = set(ROSTER).intersection(*(results[d].get("rows", {}) for d in window))
            if window[0] < BOUNDARY <= day:
                available.discard("UTX")
            group["signal_eligible"] += len(available) >= 27
    summary = dict(input_sha256=hashlib.sha256(raw).hexdigest(), coverage=coverage,
                   errors={d: item["error"] for d, item in results.items() if "error" in item})
    (OUT / "VOLUME_QUALITY.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(coverage, "failed files", len(summary["errors"]))
