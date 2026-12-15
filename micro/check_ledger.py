"""Check exported files against frozen economics and synthetic FIFO cases."""
import csv
import json
import tempfile
from math import isclose
from pathlib import Path
import ledger
import translation


def verify(folder):
    frozen=json.loads((translation.HERE/"translation_result.json").read_bytes())
    index=json.loads((folder/"index.json").read_bytes())
    models={"control":frozen["control"]}
    models.update({k:v["full"] for k,v in frozen["studies"].items()})
    expected={f"{m}-{p}-{b}bp":books[p][str(b)] for m,books in models.items()
              for p in translation.POLICIES for b in (0,5,15)}
    expected["SPY"]=frozen["spy"]
    counts=[0,0,0]
    for book in index["books"]:
        prefix=book["id"]
        name=prefix[4:]
        if "oracle" in name or "crosscheck" in name:
            continue
        ref=expected.pop(name)
        with (folder/(prefix+".orders.csv")).open() as f:
            orders=list(csv.DictReader(f))
        with (folder/(prefix+".matches.csv")).open() as f:
            matches=list(csv.DictReader(f))
        left={r["id"]:int(r["filled"]) for r in orders}
        counts[0]+=sum(v>0 for v in left.values())
        counts[1]+=len(matches)
        counts[2]+=sum(v==0 for v in left.values())
        for r in matches:
            for k,side in (("entry","buy"),("exit","sell")):
                key=r[k+"_id"]
                order=orders[int(key)-1]
                assert (order["symbol"],order["side"],order["session"])==(r["symbol"],side,r[k])
                left[key]-=int(r["shares"])
        assert not any(left.values())
        gain=sum(float(r["net_pnl"]) for r in matches)
        assert isclose(gain+10000,ref["ending"],abs_tol=1e-6,rel_tol=0)
        for key,field in (("fees","cost"),("turnover","notional")):
            if key in ref:
                assert isclose(sum(float(r[field]) for r in orders),ref[key],abs_tol=1e-6,rel_tol=0)
        assert sum(int(r["requested"])-int(r["filled"]) for r in orders)==ref["missed"]
    assert not expected
    print("49 verified. Fills, FIFO matches, missed orders",counts)


def synthetic():
    with tempfile.TemporaryDirectory() as tmp:
        with ledger.capture("fixture",Path(tmp)):
            h=ledger.History("fifo",.001,list("abcd"),["X"],{"b":[(0,None,1)]})
            h.order(0,0,3,10)
            h.day(1)
            h.order(1,0,2,12)
            h.order(1,0,1,12,12,True)
            h.order(2,0,-4,15)
            h.order(3,0,-1,11)
            h.finish(10000+71-54+3-.125)
            assert [m["dividends"] for m in h.tables["matches"]]==[3,0,0]
            assert [m["shares"] for m in h.tables["matches"]]==[3,1,1]


if __name__=="__main__":
    synthetic()
    verify(max(ledger.ROOT.glob("translation-*"),key=lambda d:d.stat().st_mtime))
