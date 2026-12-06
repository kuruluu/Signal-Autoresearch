"""Capture date-bounded inputs for the fixed commodity currency forecasts."""
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

from paperlab.broker import Alpaca
from researchlab.muni_cef_capture import pages
from researchlab.research_review import read_records, require_review_complete

BASE=Path("research/replication_first")
OUT=BASE/"commodity_currency_audit"
START, END="2017-01-01","2023-12-31"
FUNDS=("DBA","DBB","DBP")
DBB_CORRECTIONS={"2018-12-24": 0.24376, "2018-12-26": 0.0, "2019-12-23": 0.27250}


def fred(series):
    lower="1992-01-01"
    url=f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd={lower}&coed={END}"
    with urlopen(url,timeout=15) as response:
        raw=response.read()
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    dates=[r["observation_date"] for r in rows]
    if dates!=sorted(set(dates)) or not all(lower<=d<=END for d in dates):
        raise ValueError(f"Unexpected {series} dates")
    values={r["observation_date"]:float(r[series]) for r in rows if r[series] not in ("",".")}
    if not values or min(values.values())<=0:
        raise ValueError(f"Invalid {series} observations")
    return values


def boc():
    url=("https://www.bankofcanada.ca/valet/observations/FXAUDCAD,FXNZDCAD,FXUSDCAD/"
         f"json?start_date={START}&end_date={END}")
    with urlopen(url,timeout=15) as response:
        rows=json.load(response)["observations"]
    dates=[r["d"] for r in rows]
    values={r["d"]:[float(r[k]["v"]) for k in ("FXAUDCAD","FXNZDCAD","FXUSDCAD")] for r in rows}
    if dates!=sorted(set(dates)) or not all(START<=d<=END for d in dates):
        raise ValueError("Unexpected Bank of Canada dates")
    if len(values)!=1745 or any(min(row)<=0 for row in values.values()):
        raise ValueError("Incomplete FX cross rates")
    return values


def bars(broker,symbol,adjustment,calendar):
    params=dict(symbols=symbol,start=START,end=END,timeframe="1Day",adjustment=adjustment,
                feed="sip",limit=10000)
    result={}
    for page in pages(broker,"/v2/stocks/bars",params):
        for r in page["bars"][symbol]:
            day=r["t"][:10]
            if day in result or min(r["o"],r["c"])<=0:
                raise ValueError("Invalid fund opening or close")
            result[day]=[r["o"],r["c"]]
    if result.keys()!=set(calendar):
        raise ValueError("ETF calendar mismatch")
    return result


def fund(broker,symbol,calendar):
    unadjusted=bars(broker,symbol,"raw",calendar)
    adjusted=bars(broker,symbol,"all",calendar)
    actions={}
    params=dict(symbols=symbol,start=START,end=END,types="cash_dividend,forward_split,reverse_split",limit=1000)
    for page in pages(broker,"/v1/corporate-actions",params):
        for kind,rows in page["corporate_actions"].items():
            if kind!="cash_dividends" and rows:
                raise ValueError(f"Unresolved {symbol} split")
            for row in rows:
                day=row["ex_date"]
                if day in actions or day not in adjusted or float(row["rate"])<=0:
                    raise ValueError("Invalid ETF dividend")
                actions[day]=float(row["rate"])
    audit={}
    for day,rate in actions.items():
        i=calendar.index(day)
        previous=calendar[i-1]
        now_factor=adjusted[day][1]/unadjusted[day][1]
        previous_factor=adjusted[previous][1]/unadjusted[previous][1]
        expected=1/(1-rate/unadjusted[previous][1])
        discrepancy=abs(now_factor/previous_factor/expected-1)
        audit[day]=dict(reported_rate=rate,factor_relative_error=discrepancy,verified=discrepancy<.0005)
    return {d:v[0] for d,v in adjusted.items()},audit


def reconcile_dbb():
    input_path = OUT/"fx_commodity_raw_inputs.json"
    raw = input_path.read_bytes()
    quality = json.loads((OUT/"INPUT_QUALITY.json").read_text())
    if hashlib.sha256(raw).hexdigest() != quality["input_sha256"]:
        raise ValueError("Frozen input digest mismatch")
    payload = json.loads(raw)
    calendar = payload["calendar"]
    broker = Alpaca("sip")
    raw_bars = bars(broker, "DBB", "raw", calendar)
    adjusted = bars(broker, "DBB", "all", calendar)
    frozen = payload["funds"]["DBB"]
    if any(adjusted[day][0] != frozen[day] for day in calendar):
        raise ValueError("Current adjusted opens differ from the frozen opens")
    events = {}
    for day, cash in DBB_CORRECTIONS.items():
        prior = calendar[calendar.index(day)-1]
        prior_close = raw_bars[prior][1]
        vendor_jump = (adjusted[day][1]/raw_bars[day][1]) / (adjusted[prior][1]/prior_close)
        intended_jump = 1/(1-cash/prior_close)
        events[day] = dict(cash=cash, vendor_jump=vendor_jump, intended_jump=intended_jump)
    report = dict(input_sha256=quality["input_sha256"], events=events)
    (OUT/"DBB_RECONCILIATION.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    broker=Alpaca("sip")
    calendar=[r["date"] for r in broker.calendar(START,END)]
    if len(calendar)!=1760 or calendar!=sorted(set(calendar)):
        raise ValueError("Unexpected U.S. calendar")
    with ThreadPoolExecutor(max_workers=5) as pool:
        rates=pool.submit(boc)
        historics=list(pool.map(fred,("DEXUSAL","DEXUSNZ","PNFUELINDEXM")))
        all_funds=list(pool.map(lambda name:fund(broker,name,calendar),FUNDS))
        modern=rates.result()
    funds,checks=zip(*all_funds,strict=True)
    audit=dict(zip(FUNDS,checks,strict=True))
    payload=dict(calendar=calendar,boc=modern,hist_aud=historics[0],hist_nzd=historics[1],
                 imf=historics[2],funds=dict(zip(FUNDS,funds,strict=True)))
    raw=json.dumps(payload,sort_keys=True).encode()
    (OUT/"fx_commodity_raw_inputs.json").write_bytes(raw)
    quality=dict(input_sha256=hashlib.sha256(raw).hexdigest(),modern_daily_rates=len(modern),
                 imf_months=len(historics[2]),fund_sessions=len(calendar),dividends=audit)
    (OUT/"INPUT_QUALITY.json").write_text(json.dumps(quality,indent=2)+"\n")
    print({k:(len(v),sum(r["verified"] for r in v.values())) for k,v in audit.items()})
