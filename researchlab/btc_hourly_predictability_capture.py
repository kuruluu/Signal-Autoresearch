"""Capture bounded Bitstamp candles for the registered BTC r8-to-r22 study."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from time import sleep
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE/"btc_hourly_predictability_audit"
HISTORICAL = ("2013-03-03", "2020-05-31")
MODERN = ("2023-01-01", "2023-12-31")
PILOT = ("2013-03-03", "2019-03-09", "2023-06-10")
HOURS = (6,7,20,21)


def utc(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())


def fetch(start, end, step):
    params = urlencode(dict(start=start,end=end,step=step,limit=(end-start)//step+1))
    url = "https://www.bitstamp.net/api/v2/ohlc/btcusd/?"+params
    for delay in (1, 3, None):
        try:
            with urlopen(url,timeout=20) as response:
                raw = response.read()
            break
        except URLError:
            if delay is None:
                raise
            sleep(delay)
    rows = json.loads(raw)["data"]["ohlc"]
    candles = {}
    for row in rows:
        stamp = int(row["timestamp"])
        if not start <= stamp <= end or (stamp-start)%step or stamp in candles:
            raise ValueError("Unexpected or duplicated Bitstamp timestamp")
        o,h,l,c,v = (float(row[k]) for k in ("open","high","low","close","volume"))
        if not all(isfinite(x) for x in (o,h,l,c,v)) or not 0 < l <= min(o,c) <= max(o,c) <= h or v < 0:
            raise ValueError("Invalid OHLCV candle")
        candles[stamp] = [o,c,v]
    if list(candles) != sorted(candles):
        raise ValueError("Unsorted Bitstamp response")
    return candles, sha256(raw).hexdigest()


def hourly(span):
    first,last = map(utc,span)
    tasks = [(start, min(start+959*3600,last+23*3600)) for start in range(first,last+86400,960*3600)]
    selected, metadata = {}, []
    def batch(bounds):
        start,end = bounds
        frame,digest = fetch(start,end,3600)
        wanted = {str(t):row for t,row in frame.items() if t%86400//3600 in HOURS}
        return wanted,dict(start=start,end=end,expected=(end-start)//3600+1,
                           rows=len(frame),sha256=digest)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for wanted,quality in pool.map(batch,tasks):
            selected.update(wanted)
            metadata.append(quality)
    return selected,metadata


def minutes(day):
    start = day+21*3600+60
    end = day+22*3600
    rows,digest = fetch(start,end,60)
    return str(day),dict(entry=rows.get(start),exit=rows.get(end),sha256=digest)


def audit(closes):
    facts = {}
    for day in PILOT:
        start = utc(day)
        sample,digest = fetch(start,start+86399-299,300)
        tests = {}
        for hour in HOURS:
            one = closes.get(str(start+hour*3600))
            five = sample.get(start+hour*3600+55*60)
            tests[str(hour)] = bool(one and five and one[2]>0 and five[2]>0 and one[1]==five[1])
        facts[day] = dict(rows=len(sample),close_matches=tests,sha256=digest)
    return facts


def main():
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    hist,hist_checks = hourly(HISTORICAL)
    modern,modern_checks = hourly(MODERN)
    first,last = map(utc,MODERN)
    with ThreadPoolExecutor(max_workers=8) as pool:
        marks = dict(pool.map(minutes,range(first,last+1,86400)))
    comparison = audit(hist|modern)
    payload = dict(historical=hist,modern=modern,minute_marks=marks)
    raw = json.dumps(payload,sort_keys=True,allow_nan=False).encode()
    (OUT/"btc_hourly_raw_inputs.json").write_bytes(raw)
    quality = dict(input_sha256=sha256(raw).hexdigest(),historical_batches=hist_checks,
                   modern_batches=modern_checks,minute_days=len(marks),
                   valid_minute_days=sum(all(v and v[2]>0 for v in (r["entry"],r["exit"])) for r in marks.values()),
                   five_minute_checks=comparison)
    (OUT/"INPUT_QUALITY.json").write_text(json.dumps(quality,indent=2)+"\n")
    print({k:sum(x["rows"] for x in v) for k,v in (("historical",hist_checks),("modern",modern_checks))})
    print(quality["valid_minute_days"],comparison)


if __name__ == "__main__":
    main()
