"""Capture bounded exact-symbol prices for registered initial 13D events."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from paperlab.broker import Alpaca
from researchlab.muni_cef_capture import pages
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE/"activist_13d_audit"
NY = ZoneInfo("America/New_York")
START, END = "2016-01-01", "2023-12-31"


def window_plan(raw, mapping, calendar):
    dates = [s["date"] for s in calendar]
    opens = [datetime.fromisoformat(s["date"]+"T"+s["open"]).replace(tzinfo=NY) for s in calendar]
    closes = [datetime.fromisoformat(s["date"]+"T"+s["close"]).replace(tzinfo=NY) for s in calendar]
    plan = {}
    exits = {}
    excluded = {}
    for accession,event in sorted(raw.items(),key=lambda p:(p[1]["accepted_eastern"],p[0])):
        symbol=mapping[accession]["ticker_candidate"]
        cik=event["subject_cik"]
        if symbol=="FPAC" and event["filing"]=="2018-06-25":
            excluded[accession]="common class not separately trading"
            continue
        accepted=datetime.fromisoformat(event["accepted_eastern"])
        i=next((n for n,t in enumerate(closes) if t>accepted),None)
        j=next((n for n,t in enumerate(opens) if t>=accepted+timedelta(minutes=15)),None)
        if i is None or j is None or max(i,j)+20>=len(dates):
            excluded[accession]="terminal window outside bounded calendar"
            continue
        if cik in exits and accepted<opens[exits[cik]]:
            excluded[accession]="same-subject overlapping holding window"
            continue
        exits[cik]=j+20
        plan[accession]=dict(symbol=symbol,status=mapping[accession]["status"],accepted=accepted.isoformat(),
                             pre=dates[i-20] if i>=20 else None,pre_end=dates[i-1] if i else None,
                             anchor=dates[i],classic_end=dates[i+20],entry=dates[j],
                             exit1=dates[j+1],exit5=dates[j+5],exit20=dates[j+20],
                             start=dates[max(0,i-20)],end=dates[max(i,j)+20])
    return plan,excluded


def stock_bars(broker,symbol,start,end,adjustment="all"):
    params=dict(symbols=symbol,start=start,end=end,timeframe="1Day",adjustment=adjustment,
                feed="sip",asof="-",limit=10000)
    result={}
    for response in pages(broker,"/v2/stocks/bars",params):
        for row in response["bars"].get(symbol,[]):
            date=row["t"][:10]
            if date in result or not start<=date<=end or min(row["o"],row["c"])<=0:
                raise ValueError("Invalid price data")
            result[date]=[row["o"],row["c"]]
    return result


def capture_event(broker,plan):
    symbol,start,end=plan["symbol"],plan["start"],plan["end"]
    data=stock_bars(broker,symbol,start,end)
    # Store raw marks for explicit split/merger entitlement valuation in the next audit.
    raw=stock_bars(broker,symbol,start,end,"raw") if symbol=="EGN" else None
    successor=(stock_bars(broker,"FANG","2018-11-29",end,"raw")
               if symbol=="EGN" and end>="2018-11-29" else None)
    return dict(adjusted=data,raw=raw,successor=successor)


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    b=Alpaca("sip")
    manifest=json.loads((OUT/"EVENT_MANIFEST.json").read_text(encoding="utf-8"))
    cal=b.calendar(START,END)
    plan,excluded=window_plan(manifest,manifest,cal)
    with ThreadPoolExecutor(max_workers=4) as pool:
        prices=dict(zip(plan,pool.map(lambda p:capture_event(b,p),plan.values()),strict=True))
    spy=stock_bars(b,"SPY",START,END,"raw")
    if set(spy)!={r["date"] for r in cal}:
        raise ValueError("SPY daily data and calendar differ")
    ledger=json.loads((BASE/"gold_safe_haven_audit"/"DIVIDEND_LEDGER.json").read_text())
    blob=json.dumps(dict(plan=plan,excluded=excluded,prices=prices,spy=spy,spy_dividends=ledger),
                    sort_keys=True).encode()
    (OUT/"activist_raw_price_inputs.json").write_bytes(blob)
    fields=("pre","pre_end","anchor","classic_end","entry","exit1","exit5","exit20")
    missing={}
    for accession,entry in plan.items():
        rows=prices[accession]["adjusted"]
        unavailable=[k for k in fields if entry[k] not in rows]
        if unavailable:
            missing[accession]=dict(symbol=entry["symbol"],missing=unavailable,
                                      dates=len(rows),first=min(rows,default=None),last=max(rows,default=None))
    counts=Counter(k for item in missing.values() for k in item["missing"])
    q=dict(input_sha256=hashlib.sha256(blob).hexdigest(),planned=len(plan),structural_exclusions=excluded,
           original_bar_endpoint_missing_counts=dict(counts),missing_by_filing=missing,
           known_successor_windows=sum(bool(r["successor"]) for r in prices.values()))
    (OUT/"PRICE_INPUT_QUALITY.json").write_text(json.dumps(q,indent=2)+"\n")
    print({**q,"missing_by_filing":len(missing)})
