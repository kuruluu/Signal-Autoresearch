"""Replay the registered historical variance-premium outcome reconstruction."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import numpy as np

from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE/"variance_premium_audit"
BILL = BASE/"bz2007_audit"/"TB3MS_1989_2008.csv"


def historical_month_ends():
    start = int(datetime(1990,1,1,tzinfo=timezone.utc).timestamp())
    end = int(datetime(2008,1,1,tzinfo=timezone.utc).timestamp())
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?"
           f"period1={start}&period2={end}&interval=1d")
    with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=15) as response:
        r = json.load(response)["chart"]["result"][0]
    zone = ZoneInfo("America/New_York")
    dates = [datetime.fromtimestamp(t,zone).date().isoformat() for t in r["timestamp"]]
    closes = r["indicators"]["quote"][0]["close"]
    if (dates != sorted(set(dates)) or not all("1990-01-01"<=d<="2007-12-31" for d in dates)
            or any(p is None or p<=0 for p in closes)):
        raise ValueError("Invalid historical closes")
    months = {d[:7]:[d,p] for d,p in zip(dates,closes,strict=True)}
    return months, url


def capture():
    author = json.loads((OUT/"vrp_raw_author_inputs.json").read_text(encoding="utf-8"))
    with BILL.open(encoding="utf-8-sig") as stream:
        bills = {r["observation_date"][:7]:float(r["TB3MS"]) for r in csv.DictReader(stream)}
    prices, url = historical_month_ends()
    months = [f"{y}-{m:02}" for y in range(1990,2008) for m in range(1,13)]
    if list(prices)!=months or not set(months)<=author.keys() or not set(months)<=bills.keys():
        raise ValueError("Incomplete historical month join")
    return dict(months=months, author=[author[d] for d in months], bills=[bills[d] for d in months],
                closes=[prices[d] for d in months], url=url,
                bill_sha256=hashlib.sha256(BILL.read_bytes()).hexdigest())


def fit(x,y):
    n=len(y)
    coef=np.polyfit(x,y,1)
    pred=np.polyval(coef,x)
    r2=1-np.sum((y-pred)**2)/np.sum((y-y.mean())**2)
    rng=np.random.default_rng(627)
    starts=rng.integers(n,size=(10000,(n+11)//12))
    ix=((starts[:,:,None]+np.arange(12))%n).reshape(10000,-1)[:,:n]
    a,b=x[ix],y[ix]
    centered=a-a.mean(axis=1,keepdims=True)
    slopes=(centered*b).sum(axis=1)/(centered**2).sum(axis=1)
    return dict(n=n,slope=float(coef[0]),adj_r2=float(1-(1-r2)*(n-1)/(n-2)),
                slope_ci95=np.quantile(slopes,[.025,.975]).tolist())


def evaluate(inputs):
    x, iv, _ = np.array(inputs["author"]).T
    price=np.array([p for _,p in inputs["closes"]])
    bills=np.array(inputs["bills"])
    result={}
    for h in (1,3):
        outcome=100/h*np.log(price[h:]/price[:-h])-bills[:-h]/12
        result[str(h)]=dict(premium=fit(x[:-h],outcome),implied_only=fit(iv[:-h],outcome))
        if h==1:
            result["annual_mean_excess_return_pct"]=float(outcome.mean()*12)
    return result


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    data=capture()
    raw=json.dumps(data,sort_keys=True).encode()
    (OUT/"vrp_raw_historical_join.json").write_bytes(raw)
    result=dict(input_sha256=hashlib.sha256(raw).hexdigest(),**evaluate(data))
    payload=json.dumps(result,indent=2,allow_nan=False)+"\n"
    (OUT/"RESULTS.json").write_text(payload,encoding="utf-8")
    print(payload)
