"""Build bounded month-end variance-premium inputs without scoring returns."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timedelta
import hashlib
import io
import json
import math
from urllib.request import urlopen
from zoneinfo import ZoneInfo

from paperlab.broker import Alpaca
from researchlab.muni_cef_capture import pages
from researchlab.research_review import read_records, require_review_complete
from researchlab.variance_premium_historical import BASE, OUT

NY = ZoneInfo("America/New_York")
CHANGE = timedelta(minutes=5)
HALTS = {"2020-03-09": ("09:34:13", "09:49:13"), "2020-03-12": ("09:35:44", "09:50:44"),
         "2020-03-16": ("09:30:01", "09:45:01"), "2020-03-18": ("12:56:17", "13:11:17")}
START, END = "2016-01-01", "2023-12-31"


def time_at(day, clock):
    return datetime.fromisoformat(day+"T"+clock).replace(tzinfo=NY)


def get_fred(series, start):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd={start}&coed={END}"
    with urlopen(url,timeout=12) as response:
        raw = response.read()
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    dates = [r["observation_date"] for r in rows]
    if not dates or dates != sorted(set(dates)) or not all(start <= d <= END for d in dates):
        raise ValueError(f"Invalid bounded {series} dates")
    return {r["observation_date"]:float(r[series]) for r in rows if r[series] not in ("",".")}


def regular_paths(broker, month):
    first,last = month[0]["date"],month[-1]["date"]
    bars = {}
    params = dict(symbols="SPY", timeframe="5Min",
                  start=time_at(first,month[0]["open"]).isoformat(),
                  end=time_at(last,month[-1]["close"]).isoformat(),
                  feed="sip", adjustment="raw", limit=10000)
    for p in pages(broker,"/v2/stocks/bars",params):
        for row in p["bars"]["SPY"]:
            t = datetime.fromisoformat(row["t"].replace("Z","+00:00")).astimezone(NY)
            if t in bars or min(row["o"],row["c"])<=0:
                raise ValueError("Duplicate timestamp or invalid bar")
            bars[t] = [row["o"],row["c"]]
    paths = {}
    for session in month:
        day = session["date"]
        t = time_at(day,session["open"])
        end = time_at(day,session["close"])
        clocks = []
        while t < end:
            clocks.append(t)
            t += CHANGE
        missing = [t for t in clocks if t not in bars]
        halt = [time_at(day,x) for x in HALTS.get(day,())]
        unresolved = [t for t in missing if not halt or not (halt[0]<=t and t+CHANGE<=halt[1])]
        if clocks[0] not in bars or clocks[-1] not in bars:
            unresolved.extend(t for t in (clocks[0],clocks[-1]) if t not in bars)
        paths[day] = dict(bars=[bars[t] for t in clocks if t in bars],
                          first=bars.get(clocks[0]),last=bars.get(clocks[-1]),
                          missing=[t.isoformat() for t in missing],
                          unresolved=[t.isoformat() for t in sorted(set(unresolved))])
    return paths


def derive(sessions, paths, dividend):
    groups = defaultdict(list)
    daily_wealth = {}
    prior_open = prior_close = None
    wealth = 1.
    for day in sessions:
        row = paths[day]
        current = row["first"][0] if row["first"] else None
        close = row["last"][1] if row["last"] else None
        cash = dividend.get(day,[0.])[0]
        rv = None
        if current is not None and prior_open is not None:
            wealth *= (current+cash)/prior_open
        if current is not None:
            daily_wealth[day] = wealth
        if prior_close is not None and current is not None and not row["unresolved"]:
            observed = [current]+[bar[1] for bar in row["bars"]]
            rv = (100*math.log((current+cash)/prior_close))**2 + math.fsum(
                (100*math.log(b/a))**2 for a,b in zip(observed,observed[1:]))
        groups[day[:7]].append((day,rv))
        prior_open,prior_close = current,close
    if len(daily_wealth)!=len(sessions):
        raise ValueError("Missing opening marks require an outcome rebuild")
    return groups,daily_wealth


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    broker = Alpaca("sip")
    calendar = broker.calendar(START,END)
    dates = [r["date"] for r in calendar]
    if len(dates)!=2012 or dates!=sorted(set(dates)) or not all(START<=d<=END for d in dates):
        raise ValueError("Unexpected session calendar")
    months = defaultdict(list)
    for day in calendar:
        months[day["date"][:7]].append(day)
    with ThreadPoolExecutor(max_workers=4) as pool:
        monthly_paths = list(pool.map(lambda records: regular_paths(broker,records),months.values()))
    paths = {d:row for month in monthly_paths for d,row in month.items()}
    dividend_path = BASE/"gold_safe_haven_audit"/"DIVIDEND_LEDGER.json"
    dividend = json.loads(dividend_path.read_text(encoding="utf-8"))
    groups,wealth = derive(dates,paths,dividend)
    vix = get_fred("VIXCLS",START)
    rates = get_fred("TB3MS","2015-12-01")
    usable,excluded = {},{}
    for month,rows in groups.items():
        end_day = rows[-1][0]
        missing = [d for d,v in rows if v is None]
        if missing or end_day not in vix:
            excluded[month] = dict(unusable_sessions=missing,vix_missing=end_day not in vix)
            continue
        iv = vix[end_day]**2/12
        rv = math.fsum(v for _,v in rows)
        usable[month] = dict(date=end_day,iv=iv,rv=rv,premium=iv-rv)
    payload = dict(sessions=dates,open_wealth=wealth,predictors=usable,rates=rates,
                   month_ends={k:v[-1][0] for k,v in groups.items()})
    raw = json.dumps(payload,sort_keys=True).encode()
    (OUT/"vrp_raw_modern_inputs.json").write_bytes(raw)
    quality = dict(input_sha256=hashlib.sha256(raw).hexdigest(),months=len(groups),
                   usable=len(usable),excluded=excluded,
                   authorized_halt_gaps={d:r["missing"] for d,r in paths.items()
                                         if r["missing"] and not r["unresolved"]})
    (OUT/"MODERN_INPUT_QUALITY.json").write_text(json.dumps(quality,indent=2)+"\n",encoding="utf-8")
    print(quality)
