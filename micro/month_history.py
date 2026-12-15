"""Separate earlier SPY archive with the original event clock."""
import csv
from datetime import datetime,timezone
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import month_start as ms
tr=ms.tr


def inputs():
    root=Path("research/replication_first/p118_execution_inputs")
    raw=(root/"SPY_1993_2023.csv").read_bytes()
    events=(root/"events.json").read_bytes()
    assert sha256(raw).hexdigest()=="d4284f173a1c43960b8e7ab8109a529e5ce113e015baa454548247b6018c4174"
    assert sha256(events).hexdigest()=="e68ce157b6d085e5c7ee2e496f6a0f85c4dfa15f32db31b1268e7e27df5c9b4b"
    rows=list(csv.DictReader(raw.decode().splitlines()))
    days=[r["date"] for r in rows]
    assert days==sorted(set(days)) and len(days)==7786 and days[-1]=="2023-12-29"
    p=np.array([float(r["open"]) for r in rows])
    assert p.min()>0 and np.isfinite(p).all()
    c=np.zeros(len(p))
    ev=json.loads(events)
    assert not ev.get("splits") and len(ev["dividends"])==125
    for v in ev["dividends"].values():
        d=datetime.fromtimestamp(v["date"],timezone.utc).date().isoformat()
        c[days.index(d)]+=v["amount"]
    return days,p,c


def evaluate(data,first,last,n):
    days,p,c=data
    pairs={k:v for k,v in ms.decisions(days).items() if first<=k<=last}
    t=np.array(list(pairs.values()))
    assert t.shape==(n,2) and np.all(t[:,1]-t[:,0]==10)
    assert days[t[-1,1]+6][:7]==last
    spill=[k for k,v in pairs.items() if days[v[1]+6][:7]!=k]
    assert spill==(["2001-09"] if n==275 else [])
    g,h=[ms.labels(t,p,c,b) for b in (0,15)]
    for b,mat in ((0,g),(15,h)):
        for j,row in enumerate(t):
            for k,i in enumerate(row):
                a=i+1
                cost=p[a]*(1+b/10000)
                proceeds=p[a+5]*(1-b/10000)+sum(c[a+1:a+6])
                assert abs(proceeds/cost-1-mat[j,k])<1e-12
    x=np.column_stack([g[:,0]-g[:,1],h[:,0]])
    ix=((np.random.default_rng(902).integers(n,size=(5000,(n+2)//3,1))+np.arange(3))%n).reshape(5000,-1)[:,:n]
    means=x[ix].mean(1)
    avg=x.mean(0)
    prob=(1+(means>=2*avg).sum(0))/5001
    years=np.array([k[:4] for k in pairs])
    worst=min(x[years!=yr,0].mean() for yr in sorted(set(years)))
    halves=[float(a.mean()*1e4) for a in np.array_split(x[:,0],2)]
    return dict(n=n,spill=spill,gross_bp=(g.mean(0)*1e4).tolist(),
                endpoints=["paired_gross","early_net"],mean_bp=(avg*1e4).tolist(),
                median_bp=(np.median(x,0)*1e4).tolist(),halves_bp=halves,
                excluding_spill_bp=(x[[k not in spill for k in pairs]].mean(0)*1e4).tolist(),
                worst_year_omission_bp=float(worst*1e4),p=prob.tolist(),
                lower_bp=(np.quantile(means,.05,axis=0)*1e4).tolist(),
                passes=bool(avg[0]>=.002 and min(halves)>0 and worst>0 and avg[1]>0 and max(prob)<=.05))


def run(check):
    original=ms.run(check)
    assert original==json.loads((tr.HERE/"month_start_result.json").read_bytes())
    data=inputs()
    check()
    old=evaluate(data,"1993-02","2015-12",275)
    overlap=evaluate(data,"2016-01","2023-12",96)
    check()
    return dict(earlier=old,source_check=overlap,advance=original["passes"] and old["passes"])


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"month_history_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
