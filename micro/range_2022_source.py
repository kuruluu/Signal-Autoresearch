"""Bounded local cache for historical roster and 2022 transfer."""
import csv
import importlib.util
import json
import sys
import urllib.request
from collections import Counter
import stock_source as original
import stock_coverage as coverage
import translation as tr

SHA="bcced33a916862e79b6cc78069f9c987c3a7d246"
HASH="275217d6155a7b2a80e496ac5b4801b423059f3256ce13507d843f2ba850f899"


def adapter(last):
    spec=importlib.util.spec_from_file_location("range_history",original.__file__)
    src=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(src)
    src.FIRST="2021-01-04"
    src.LAST=last
    src.ASOF="2021-10-06"
    src.ROOT=original.ROOT.parent/"stock_2022"
    return src


src=adapter("2022-12-30")
actions=adapter("2023-03-31")


def roster(fetch):
    path=src.ROOT/"roster.csv"
    if fetch and not path.exists():
        src.ROOT.mkdir(exist_ok=True,parents=True)
        raw=urllib.request.urlopen(original.URL.replace(original.SHA,SHA),timeout=20).read()
        assert src.digest(raw)==HASH
        src.store(path,raw)
    raw=path.read_bytes()
    assert src.digest(raw)==HASH
    rows=list(csv.DictReader(raw.decode().splitlines()))
    sectors={r["Symbol"]:r["Sector"] for r in rows}
    assert len(rows)==len(sectors)==505 and len(set(sectors.values()))==11
    return sectors


def load(check,fetch=False):
    check()
    sectors=roster(fetch)
    client=src.Alpaca() if fetch else None
    raw=coverage.SPY.read_bytes()
    assert src.digest(raw)==coverage.SPY_SHA
    days=sorted(d for d in json.loads(raw)["opens"] if src.FIRST<=d<=src.LAST)
    calendar=set(days)
    pins=[HASH]
    bars={}
    events={}
    def ingest(group):
        rows,h=actions.batch(group,"actions",client)
        pins.append(h)
        for k,records in rows.items():
            for r in records:
                key=(k,r["id"])
                if events.setdefault(key,r)!=r:
                    raise ValueError("action conflict")
    for i,group in enumerate(src.groups(sectors)):
        check()
        data,h=src.batch(group,"bars",client)
        pins.append(h)
        for s in group:
            rows=data.get(s,[])
            table={r["t"][:10]:r for r in rows}
            assert len(table)==len(rows) and not set(table)-calendar
            bars[s]=table
        ingest(group)
        if fetch:
            print(i+1,flush=True)
    successors={r["new_symbol"] for (k,_),r in events.items() if k=="name_changes"
                and r["old_symbol"] in sectors and src.ASOF<r["process_date"]<=src.LAST}
    for group in src.groups(sorted(successors-set(sectors))):
        check()
        ingest(group)
    check()
    return sectors,days,bars,events,src.digest(json.dumps(pins).encode())


if __name__=="__main__":
    sectors,days,bars,events,h=load(tr.idle_check(),"--fetch" in sys.argv)
    print(h,len(days),sum(not r for r in bars.values()),Counter(k for k,_ in events))
    print([(r["old_symbol"],r["new_symbol"]) for (k,_),r in events.items()
           if k=="name_changes" and src.ASOF<r["process_date"]<=src.LAST][:35])
