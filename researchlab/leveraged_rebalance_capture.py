"""Capture the registered leveraged ETF mechanism and intraday forecast inputs."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
from urllib.request import Request,urlopen
from zoneinfo import ZoneInfo

from paperlab.broker import Alpaca
from researchlab.muni_cef_capture import pages
from researchlab.research_review import read_records,require_review_complete

BASE=Path("research/replication_first")
OUT=BASE/"leveraged_rebalance_audit"
START,END="2016-01-04","2023-05-31"
NY=ZoneInfo("America/New_York")
LEVERAGE={"SH":-1,"SDS":-2,"SPXU":-3,"SSO":2,"UPRO":3}
CLOCKS=("15:30","15:35","15:55")
ARCHIVE_URL=("https://web.archive.org/web/20230602093928id_/"
             "https://accounts.profunds.com/etfdata/historical_nav.csv")
ARCHIVE_SHA256="2e0353a45f0d657e83d3934a06f7097ce4ba3a0bc3d3f6740a37c8c9be2f3a84"


def capture_index():
    start=int(datetime(2016,1,4,tzinfo=timezone.utc).timestamp())
    end=int(datetime(2023,6,1,tzinfo=timezone.utc).timestamp())
    url=f"https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?period1={start}&period2={end}&interval=1d"
    with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=15) as response:
        result=json.load(response)["chart"]["result"][0]
    dates=[datetime.fromtimestamp(t,NY).date().isoformat() for t in result["timestamp"]]
    values=result["indicators"]["quote"][0]["close"]
    if dates!=sorted(set(dates)) or not all(START<=d<=END for d in dates) or any(v is None or v<=0 for v in values):
        raise ValueError("Invalid S&P 500 closes")
    return dict(zip(dates,values,strict=True))


def get_endpoints(broker,days):
    start,end=days[0],days[-1]
    lo=datetime.fromisoformat(start+"T15:30:00").replace(tzinfo=NY)
    hi=datetime.fromisoformat(end+"T16:00:00").replace(tzinfo=NY)
    params=dict(symbols="SPY",timeframe="5Min",start=lo.isoformat(),end=hi.isoformat(),
                feed="sip",adjustment="raw",limit=10000)
    hits=defaultdict(dict)
    candidates=set(days)
    for page in pages(broker,"/v2/stocks/bars",params):
        for row in page["bars"]["SPY"]:
            stamp=datetime.fromisoformat(row["t"].replace("Z","+00:00")).astimezone(NY)
            d,t=stamp.date().isoformat(),stamp.strftime("%H:%M")
            if d not in candidates or t not in CLOCKS:
                continue
            if t in hits[d] or min(row["o"],row["c"])<=0:
                raise ValueError("Invalid SPY endpoint")
            hits[d][t]=row["c"] if t=="15:30" else row["o"]
    return {d:[hits[d][t] for t in CLOCKS] for d in days if hits[d].keys()==set(CLOCKS)}


def archive_rows():
    path=OUT/"letf_raw_archive_rows.json"
    if not path.exists():
        request=Request(ARCHIVE_URL,headers={"User-Agent":"Mozilla/5.0"})
        with urlopen(request,timeout=30) as response:
            if "02 Jun 2023" not in response.headers.get("Memento-Datetime",""):
                raise ValueError("Issuer archive did not resolve to the verified date")
            content=response.read()
        if hashlib.sha256(content).hexdigest()!=ARCHIVE_SHA256:
            raise ValueError("Issuer archive digest changed")
        reader=csv.DictReader(io.TextIOWrapper(io.BytesIO(content),encoding="utf-8-sig"))
        selected=defaultdict(list)
        for row in reader:
            if row["Ticker"] in LEVERAGE:
                selected[row["Ticker"]].append(row)
        if selected.keys()!=LEVERAGE.keys():
            raise ValueError("Issuer archive lacks a registered fund")
        path.write_text(json.dumps(selected,sort_keys=True)+"\n",encoding="utf-8")
    raw=path.read_bytes()
    data=json.loads(raw)
    output={}
    for symbol in LEVERAGE:
        rows={}
        for row in data[symbol]:
            date=datetime.strptime(row["Date"],"%m/%d/%Y").date().isoformat()
            if not START<=date<=END:
                continue
            amounts=[float(row[k].replace(",","").replace("$",""))
                     for k in ("Shares Outstanding (000)","Assets Under Management")]
            if date in rows or min(amounts)<=0:
                raise ValueError("Invalid archived shares or AUM")
            rows[date]=amounts
        output[symbol]=rows
    return output,hashlib.sha256(raw).hexdigest()


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    b=Alpaca("sip")
    c=b.calendar(START,END)
    dates=[r["date"] for r in c]
    if dates!=sorted(set(dates)) or not all(START<=d<=END for d in dates):
        raise ValueError("Invalid exchange calendar")
    full=[r["date"] for r in c if r["open"]=="09:30" and r["close"]=="16:00"]
    months=defaultdict(list)
    for day in full:
        months[day[:7]].append(day)
    with ThreadPoolExecutor(max_workers=4) as pool:
        index_future=pool.submit(capture_index)
        monthly=list(pool.map(lambda ds:get_endpoints(b,ds),months.values()))
        index=index_future.result()
    marks={d:v for month in monthly for d,v in month.items()}
    daily={}
    params=dict(symbols="SPY",timeframe="1Day",start=START,end=END,feed="sip",adjustment="raw",limit=10000)
    for page in pages(b,"/v2/stocks/bars",params):
        for row in page["bars"]["SPY"]:
            date=row["t"][:10]
            if date in daily or min(row["c"],row["v"])<=0:
                raise ValueError("Invalid SPY daily data")
            daily[date]=[row["c"],row["v"]]
    if set(daily)!=set(dates) or set(index)!=set(dates):
        raise ValueError("Calendar and daily data disagree")
    issuer,archive_hash=archive_rows()
    joint=set(dates).intersection(*(r.keys() for r in issuer.values()))
    inputs=dict(dates=dates,full=full,issuer=issuer,index=index,daily=daily,marks=marks)
    raw=json.dumps(inputs,sort_keys=True).encode()
    (OUT/"letf_raw_combined_inputs.json").write_bytes(raw)
    q=dict(input_sha256=hashlib.sha256(raw).hexdigest(),archive_rows_sha256=archive_hash,
           sessions=len(dates),joint_issuer_sessions=len(joint),full_sessions=len(full),
           exact_endpoint_sessions=len(marks),missing_mark_dates=sorted(set(full)-marks.keys()))
    (OUT/"INPUT_QUALITY.json").write_text(json.dumps(q,indent=2)+"\n",encoding="utf-8")
    print(q)
