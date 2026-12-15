"""SPY monthly event windows using elapsed sessions only."""
from datetime import date
import json
import numpy as np
import engine
import translation as tr


def decisions(days):
    counts={}
    pairs={}
    for i,d in enumerate(days):
        k=d[:7]
        counts[k]=counts.get(k,0)+1
        if counts[k] in (1,11):
            pairs.setdefault(k,[]).append(i)
    return pairs


def labels(t,p,c,bps):
    start=t+1
    end=start+5
    costs=bps/10000
    sums=np.cumsum(c)
    return (p[end]*(1-costs)+sums[end]-sums[start])/(p[start]*(1+costs))-1


def controls():
    p=np.full(10,100.)
    c=np.zeros(10)
    c[[1,2,6,7]]=1
    assert abs(labels(0,p,c,0)-.02)<1e-12
    ds=["2016-01-29","2016-02-01","2016-02-03"]
    assert decisions(ds)=={"2016-01":[0],"2016-02":[1]}
    assert decisions(ds[1:])=={"2016-02":[0]}


def run(check):
    check()
    controls()
    raw=engine.SOURCE.read_bytes()
    assert engine.hashlib.sha256(raw).hexdigest()==engine.DIGEST
    data=json.loads(raw)
    days=sorted(data["opens"])
    assert len(days)==2012 and days[0]>="2016-01-01" and days[-1]<"2024"
    p=np.array([data["opens"][d] for d in days],float)
    cash=np.array([data["dividends"].get(d,0.) for d in days],float)
    assert p.min()>0 and np.isfinite(p).all() and np.count_nonzero(cash)==32
    pairs=decisions(days)
    assert list(pairs)==[f"{y}-{m:02d}" for y in range(2016,2024) for m in range(1,13)]
    t=np.array(list(pairs.values()))
    assert t.shape==(96,2)
    lengths=[]
    for month,row in pairs.items():
        durations=[]
        for j,i in enumerate(row):
            assert decisions(days[:i+1])[month]==row[:j+1]
            assert days[i+6][:7]==month
            durations.append((date.fromisoformat(days[i+6])-date.fromisoformat(days[i+1])).days)
        lengths.append(durations)
    gross,net=[labels(t,p,cash,bps) for bps in (0,15)]
    for i in t.flat:
        for bps,observed in ((0,gross),(15,net)):
            value=(p[i+6]*(10000-bps)+10000*sum(cash[i+2:i+7]))/(p[i+1]*(10000+bps))-1
            assert abs(value-observed[t==i].item())<1e-12
    check()
    x=np.column_stack([gross[:,0]-gross[:,1],net[:,0]])
    ix=((np.random.default_rng(902).integers(96,size=(5000,32,1))+np.arange(3))%96).reshape(5000,96)
    means=x[ix].mean(1)
    avg=x.mean(0)
    prob=(1+(means>=2*avg).sum(0))/5001
    halves=x[:,0].reshape(2,-1).mean(1)
    worst=min(x[np.arange(96)//12!=k,0].mean() for k in range(8))
    check()
    return dict(n=len(x),gross_bp=(gross.mean(0)*1e4).tolist(),net_bp=(net.mean(0)*1e4).tolist(),
                paired_net_bp=float((net[:,0]-net[:,1]).mean()*1e4),
                endpoints=["paired_gross","early_net"],mean_bp=(avg*1e4).tolist(),
                median_bp=(np.median(x,axis=0)*1e4).tolist(),p=prob.tolist(),
                lower_bp=(np.quantile(means,.05,axis=0)*1e4).tolist(),
                halves_bp=(halves*1e4).tolist(),worst_year_omission_bp=float(worst*1e4),
                different_duration=int(np.count_nonzero(np.diff(lengths,axis=1))),
                mean_calendar_days=np.mean(lengths,0).tolist(),
                passes=bool(avg[0]>=.002 and avg[1]>0 and min(halves)>0 and worst>0 and max(prob)<=.05))


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"month_start_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
