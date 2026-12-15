"""Bounded extension using the original cache adapter in an isolated namespace."""
import importlib.util
import json
from pathlib import Path
import stock_source as original

spec=importlib.util.spec_from_file_location("stock_2023q4",original.__file__)
src=importlib.util.module_from_spec(spec)
spec.loader.exec_module(src)
src.FIRST="2023-10-02"
src.LAST="2023-12-29"
src.ROOT=original.ROOT.parent/"stock_2023q4"


def fetch(client=None):
    src.ROOT.mkdir(parents=True,exist_ok=True)
    sectors=original.roster()
    hashes=[]
    bars={}
    actions={}
    def ingest(group):
        data,h=src.batch(group,"actions",client)
        hashes.append(h)
        for kind,records in data.items():
            for r in records:
                key=(kind,r["id"])
                if key in actions and actions[key]!=r:
                    raise ValueError("action conflict")
                actions[key]=r
    for group in src.groups(sectors):
        rows,h=src.batch(group,"bars",client)
        hashes.append(h)
        bars.update(rows)
        ingest(group)
    successors={"COR","EG","FI","RVTY"}
    for (kind,_),r in actions.items():
        if kind=="name_changes" and r["old_symbol"] in sectors:
            successors.add(r["new_symbol"])
    ingest(sorted(successors))
    return bars,actions,src.digest(json.dumps(hashes).encode())


if __name__=="__main__":
    from collections import Counter
    bars,events,h=fetch(src.Alpaca())
    print(len(bars),Counter(k for k,_ in events),h)
    print([(r["old_symbol"],r["new_symbol"],r["old_cusip"]==r["new_cusip"]) for (k,_),r in events.items() if k=="name_changes"])
