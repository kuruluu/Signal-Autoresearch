"""Dedicated bounded, local-only universe transfer cache."""
import json
import time
from pathlib import Path
from stock_source import Alpaca,digest,store

SYMBOLS="IWM IWF IWD IJR IJH IVV VTI VUG VTV".split()
FIRST,LAST="2018-01-01","2023-12-29"
ROOT=Path(__file__).resolve().parent/"state"/"etf_transfer1"


def batch(group,kind,client=None):
    if group not in (SYMBOLS[:5],SYMBOLS[5:]):
        raise ValueError("unexpected group")
    params=dict(symbols=",".join(group),start=FIRST,end=LAST)
    if kind=="bars":
        path="/v2/stocks/bars"
        params.update(feed="sip",adjustment="raw",asof="-",timeframe="1Day",limit=10000)
    elif kind=="corporate_actions":
        path="/v1/corporate-actions"
        params.update(limit=1000)
    else:
        raise ValueError(kind)
    signature=digest(json.dumps([path,params],sort_keys=True).encode())
    dest=ROOT/(signature+".json")
    if client and not dest.exists():
        ROOT.mkdir(parents=True,exist_ok=True)
        records={}
        tokens=set()
        while True:
            time.sleep(.6)
            reply=client.request(path,params,data=True)
            for k,v in (reply[kind] or {}).items():
                records.setdefault(k,[]).extend(v)
            token=reply.get("next_page_token")
            if not token:
                break
            if token in tokens or len(tokens)>=5:
                raise ValueError("pagination")
            tokens.add(token)
            params["page_token"]=token
        validate(group,kind,records)
        store(dest,json.dumps(records,sort_keys=True,allow_nan=False).encode())
    raw=dest.read_bytes()
    records=json.loads(raw)
    validate(group,kind,records)
    return records,digest(raw)


def validate(group,kind,records):
    for name,rows in records.items():
        for r in rows:
            if kind=="bars":
                symbol,date=name,r["t"][:10]
            else:
                symbol=r.get("symbol")
                date=r.get("ex_date") or r.get("effective_date") or r.get("process_date")
            if symbol not in group or not date or not FIRST<=date<=LAST:
                raise ValueError("unregistered date or symbol")


if __name__=="__main__":
    client=Alpaca()
    for group in (SYMBOLS[:5],SYMBOLS[5:]):
        for k in ("bars","corporate_actions"):
            records,h=batch(group,k,client)
            print(k,{a:len(v) for a,v in records.items()},h,flush=True)
