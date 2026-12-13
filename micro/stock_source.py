"""Read-only bounded data acquisition. Only aggregates leave ignored state."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import urllib.request
sys.path.append(str(Path(__file__).resolve().parents[1]))
from paperlab.broker import Alpaca,ApiError

ROOT=Path(__file__).resolve().parent/"state/roster_20221224"
SHA="2f8dc5efbfae2019b098e82a27451f56bc235846"
URL="https://raw.githubusercontent.com/datasets/s-and-p-500-companies/"+SHA+"/data/constituents.csv"
HASH="deeca477070fa5b1b83414a55c80d06991535cfd2b5f9304936da924b11c8332"
FIRST="2022-01-03"
LAST="2023-09-29"
ASOF="2022-12-23"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def store(path,raw):
    tmp=path.with_suffix(".part")
    tmp.write_bytes(raw)
    tmp.rename(path)


def roster(fetch=False):
    path=ROOT/"roster.csv"
    if fetch and not path.exists():
        ROOT.mkdir(parents=True,exist_ok=True)
        with urllib.request.urlopen(URL,timeout=20) as r:
            raw=r.read()
        if digest(raw)!=HASH:
            raise ValueError("snapshot drift")
        store(path,raw)
    raw=path.read_bytes()
    if digest(raw)!=HASH:
        raise ValueError("invalid snapshot")
    data=list(csv.DictReader(raw.decode().splitlines()))
    rows={r["Symbol"]:r["Sector"] for r in data}
    if len(rows)!=503 or len(data)!=503 or len(set(rows.values()))!=11:
        raise ValueError("roster mismatch")
    return rows


def groups(rows):
    symbols=sorted(rows)
    for i in range(0,len(symbols),20):
        yield symbols[i:i+20]


def batch(symbols,kind,client=None):
    if not symbols or len(symbols)>20 or not all(re.fullmatch(r"[A-Z]+(?:\.[A-Z])?",s) for s in symbols):
        raise ValueError("symbols")
    params=dict(symbols=",".join(symbols),start=FIRST,end=LAST)
    if kind in ("bars","literal"):
        endpoint="/v2/stocks/bars"
        params.update(timeframe="1Day",adjustment="raw",feed="sip",
                      asof=ASOF if kind=="bars" else "-",limit=10000)
        field="bars"
    elif kind=="actions":
        endpoint="/v1/corporate-actions"
        field="corporate_actions"
        params.update(limit=1000)
    else:
        raise ValueError("kind")
    request=json.dumps([endpoint,params],sort_keys=True).encode()
    path=ROOT/(kind+"_"+digest(request)[:18]+".json")
    if not path.exists():
        if client is None:
            raise FileNotFoundError(2,"Missing registered batch",str(path))
        result={}
        seen=set()
        while True:
            time.sleep(.55)
            for attempt in range(3):
                try:
                    reply=client.request(endpoint,params,data=True)
                    break
                except ApiError as exc:
                    if exc.status not in (429,500,502,503,504) or attempt==2:
                        raise
                    time.sleep(4*(attempt+1))
            for k,records in (reply[field] or {}).items():
                result.setdefault(k,[]).extend(records)
            token=reply.get("next_page_token")
            if not token:
                break
            if token in seen or len(seen)>=20:
                raise ValueError("pagination")
            seen.add(token)
            params["page_token"]=token
        if field=="bars":
            if set(result)-set(symbols) or any(not FIRST<=r["t"][:10]<=LAST for a in result.values() for r in a):
                raise ValueError("unexpected date or symbol")
        payload=json.dumps(result,sort_keys=True,allow_nan=False).encode()
        store(path,json.dumps(dict(request=digest(request),sha=digest(payload),records=result),
                              sort_keys=True,allow_nan=False).encode())
    envelope=json.loads(path.read_bytes())
    raw=json.dumps(envelope["records"],sort_keys=True,allow_nan=False).encode()
    if envelope["request"]!=digest(request) or envelope["sha"]!=digest(raw):
        raise ValueError("batch drift")
    return envelope["records"],envelope["sha"]


if __name__=="__main__":
    rows=roster(True)
    client=Alpaca()
    for i,group in enumerate(groups(rows)):
        for kind in ("bars","actions"):
            records,_=batch(group,kind,client)
            print(i,kind,sum(map(len,records.values())),flush=True)
