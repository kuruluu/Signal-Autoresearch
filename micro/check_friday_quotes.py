"""Synthetic selection and independent paired quote reconstruction."""
import json
from datetime import datetime,timezone
import numpy as np
import friday_quotes as f


def controls():
    args=dict(start="2023-01-20T14:34:50Z",end="2023-01-20T14:35:00Z")
    def row(s,b=100.,a=100.01):
        return {"t":f"2023-01-20T14:34:{s}Z","bp":b,"ap":a,"as":1,"bs":1}
    good=row(56)
    for rows,state in [([],"missing"),([row(54)],"stale"),([row(55)],"ok"),
                       ([good,row(58,a=100)],"locked_crossed"),
                       ([good,row(59,a=99)],"locked_crossed"),
                       ([good,row(59,b=0)],"invalid"),
                       ([good,dict(row(59),bs=0)],"invalid")]:
        assert f.q.select(rows,args)[0]==state
    last=f.q.select([good,row(56,a=100.02)],args)[1]
    assert abs(last["cost"]-200/200.02)<1e-9


def verify():
    report=json.loads((f.tr.HERE/"friday_quotes_result.json").read_bytes())
    for clock,result in report.items():
        means=[]
        for pair,n in zip(f.schedule(),result["coverage"],strict=True):
            values=[]
            for d in pair:
                path=f.ROOT/f"{d}_{clock.replace(':','')}.json"
                args,items=json.loads(path.read_bytes())
                end=datetime.fromisoformat(args["end"].replace("Z","+00:00"))
                assert end.astimezone(f.q.ZONE).strftime("%Y-%m-%d %H:%M")==f"{d} {clock}"
                costs={}
                for symbol,(state,rows) in items.items():
                    if not rows:
                        assert state=="missing"
                        continue
                    r=rows[-1]
                    age=(end-datetime.fromisoformat(r["t"].replace("Z","+00:00"))).total_seconds()
                    ok=0<age<=5 and min(r[k] for k in ["bp","bs","as"])>0 and r["ap"]>r["bp"]
                    assert ok==(state=="ok")
                    if ok:
                        costs[symbol]=5000*(r["ap"]-r["bp"])/((r["ap"]+r["bp"])/2)
                values.append(costs)
            a,b=values
            keys=a.keys()&b.keys()
            assert len(keys)==n
            if n>=6:
                means.append(sum(a[k]-b[k] for k in keys)/n)
        assert len(means)==result["valid"]
        assert abs(np.mean(means)-result["savings"][0])<1e-10
        print(clock,len(means),result["counts"])


if __name__=="__main__":
    controls()
    verify()
