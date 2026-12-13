"""Bounded historical quote snapshots. No latest feed, no trading service."""
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
import json
import math
import time
import stock_source as src
from stock_coverage import SPY,SPY_SHA

SYMBOLS="XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
CACHE=src.ROOT.parent/"sector_quotes_1"
ZONE=ZoneInfo("America/New_York")


def schedule():
    raw=SPY.read_bytes()
    if src.digest(raw)!=SPY_SHA:
        raise ValueError("calendar drift")
    days=sorted(d for d in json.loads(raw)["opens"] if "2022-01-03"<=d<="2023-12-29")
    return days[::5]


def params(day):
    if not "2022-01-03"<=day<="2023-12-29":
        raise ValueError("unregistered day")
    end=datetime.strptime(day+" 09:35","%Y-%m-%d %H:%M").replace(tzinfo=ZONE).astimezone(timezone.utc)
    fmt="%Y-%m-%dT%H:%M:%SZ"
    return dict(symbols=",".join(SYMBOLS),feed="sip",asof="-",sort="asc",limit=10000,
                start=(end-timedelta(seconds=10)).strftime(fmt),end=end.strftime(fmt))


def retrieve(client,args):
    rows={s:[] for s in SYMBOLS}
    seen=set()
    query=args.copy()
    while True:
        for attempt in range(3):
            time.sleep(.45)
            try:
                page=client.request("/v2/stocks/quotes",query,data=True)
                break
            except src.ApiError as e:
                if attempt==2 or e.status not in (429,500,502,503,504):
                    raise
                time.sleep(3*(attempt+1))
        for symbol,updates in (page["quotes"] or {}).items():
            rows[symbol].extend(updates)
        token=page.get("next_page_token")
        if not token:
            break
        if token in seen or len(seen)>10:
            raise ValueError("pagination")
        seen.add(token)
        query["page_token"]=token
    return rows


def select(rows,args):
    top=None
    previous=-1
    for row in rows:
        stamp=row["t"]
        if not stamp.endswith("Z") or not args["start"][:17]==stamp[:17]:
            if stamp[:19]==args["end"][:19]:
                continue
            raise ValueError("out of window")
        second,_,frac=stamp[17:-1].partition(".")
        offset=(int(second)-50)*10**9+int(frac.ljust(9,"0"))
        if not 0<=offset<10**10 or offset<previous:
            raise ValueError("out of order")
        previous=offset
        top=row
    if top is None:
        return "missing",None
    age=10**10-previous
    if age>5*10**9:
        return "stale",None
    if not all(math.isfinite(top[k]) and top[k]>0 for k in ("as","bs","ap","bp")):
        return "invalid",None
    if top["ap"]<=top["bp"]:
        return "locked_crossed",None
    half=1e4*(top["ap"]-top["bp"])/(top["ap"]+top["bp"])
    return "ok",dict(cost=half,age_ns=age,conditions=top.get("c",[]))


def snapshot(day,client=None):
    args=params(day)
    path=CACHE/(day+".json")
    if not path.exists():
        if client is None:
            raise FileNotFoundError(2,"Missing registered quote",str(path))
        CACHE.mkdir(exist_ok=True,parents=True)
        rows=retrieve(client,args)
        block={}
        for s,updates in rows.items():
            status,_=select(updates,args)
            valid=[r for r in updates if r["t"][:19]<args["end"][:19]]
            block[s]=dict(count=len(valid),last=valid[-1:] or [],status=status)
        src.store(path,json.dumps(dict(args=args,block=block),allow_nan=False,sort_keys=True).encode())
    raw=path.read_bytes()
    item=json.loads(raw)
    if item["args"]!=args or sorted(item["block"])!=SYMBOLS:
        raise ValueError("snapshot mismatch")
    result={}
    for s,b in item["block"].items():
        state,selected=select(b["last"],args)
        if state!=b["status"]:
            raise ValueError("selection drift")
        result[s]=(state,selected)
    return result,src.digest(raw)


if __name__=="__main__":
    client=src.Alpaca()
    for i,day in enumerate(schedule(),1):
        snapshot(day,client)
        if i%20==0:
            print(i,"snapshots",flush=True)
    print("complete",i)
