"""Freeze the registered EUR/USD London-fix endpoint quotes."""
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from urllib.error import URLError

from researchlab.fx_fixing_inputs import LONDON, NEW_YORK, archive, ticks, vendor_key
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE/"fx_fixing_post_london_audit"
YEARS = (2019, 2022, 2023)


def shift(key, seconds):
    value = datetime.strptime(key,"%Y%m%d %H%M%S%f")+timedelta(seconds=seconds)
    return value.strftime("%Y%m%d %H%M%S%f")[:-3]


def windows(day):
    fix = vendor_key(day,"16:00",LONDON)
    end = vendor_key(day,"17:00",NEW_YORK)
    return {
        "mid_entry":(shift(fix,-5),fix,True),
        "mid_exit":(shift(end,-5),end,True),
        "buy":(fix,shift(fix,5),False),
        "sell":(shift(end,-5),shift(end,-.001),False),
    }


def extract(raw, year, month):
    selected, lookup = {}, {}
    for d in range(1,monthrange(year,month)[1]+1):
        day = date(year,month,d)
        if day.weekday() < 5:
            day = day.isoformat()
            selected[day] = {}
            lookup[day.replace("-","")] = (day, windows(day))
    prior_day = None
    for stamp,bid,ask,_ in ticks(raw,year,month,weekdays_only=True):
        if stamp[:8] != prior_day:
            prior_day = stamp[:8]
            day, periods = lookup[prior_day]
        for name,(low,high,last) in periods.items():
            if low <= stamp <= high and (last or name not in selected[day]):
                b,a = float(bid),float(ask)
                if isfinite(b) and isfinite(a) and 0 < b <= a:
                    selected[day][name] = [stamp,b,a]
    return selected


def capture_month(period):
    year,month = period
    key = f"{year}-{month:02}"
    output = OUT/"raw_endpoint_cache"/f"{key}.json"
    if output.exists():
        return key,json.loads(output.read_text(encoding="utf-8"))
    try:
        raw = archive(year,month)
    except URLError:
        raw = archive(year,month)
    days = extract(raw,year,month)
    result = dict(archive_sha256=sha256(raw).hexdigest(),days=days)
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(result),encoding="utf-8")
    temporary.replace(output)
    return key,result


def main():
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    (OUT/"raw_endpoint_cache").mkdir(exist_ok=True)
    periods = [(year,month) for year in YEARS for month in range(1,13)]
    results = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = {period:pool.submit(capture_month,period) for period in periods}
        for period,job in jobs.items():
            key,result = job.result()
            results[key] = result
    raw = json.dumps(results,sort_keys=True,allow_nan=False).encode()
    (OUT/"endpoint_raw_inputs.json").write_bytes(raw)
    summary = {}
    for key,vintage in results.items():
        days = vintage["days"]
        if not all(day[:7] == key for day in days):
            raise ValueError("Invalid cached quote session dates")
        summary[key] = dict(archive_sha256=vintage["archive_sha256"], weekdays=len(days),
                            mechanism=sum({"mid_entry","mid_exit"} <= d.keys() for d in days.values()),
                            execution=sum({"buy","sell"} <= d.keys() for d in days.values()))
    details = dict(input_sha256=sha256(raw).hexdigest(),months=summary)
    (OUT/"INPUT_QUALITY.json").write_text(json.dumps(details,indent=2)+"\n")
    for year in YEARS:
        rows = [x for k,x in summary.items() if k.startswith(str(year))]
        print(year,{k:sum(r[k] for r in rows) for k in ("weekdays","mechanism","execution")})


if __name__ == "__main__":
    main()
