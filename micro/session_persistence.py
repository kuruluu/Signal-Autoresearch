"""Session return decomposition on two point-in-time static rosters."""
import json
import math
import numpy as np
import range_downside as rd
from stock_pair import bounds
from continuous_momentum import rank,unit,tr


def parts(op,cl,cash):
    night=sum(math.log((a+b)/c) for a,b,c in zip(op[1:],cash,cl,strict=True))
    day=sum(math.log(c/a) for a,c in zip(op[:-1],cl,strict=True))
    ref=math.log(op[-1]/op[0])+sum(math.log1p(b/a) for a,b in zip(op[1:],cash))
    assert abs(night+day-ref)<1e-10
    return night-day,night,-day


def summarize(a,mature,two):
    both=a.mean((0,1))
    direction=-1 if two and both[1]<0 else 1
    lower=a[:,:,0] if direction==1 else -a[:,:,1]
    v=lower.mean(1)
    halves=[float(g.mean()) for g in np.array_split(v,2)]
    worst=min(float(np.delete(lower,j,axis=1).mean()) for j in range(11))
    lag=float(v[mature].mean())
    ix=((np.random.default_rng(889).integers(49,size=(5000,13,1))+np.arange(4))%49).reshape(5000,-1)[:,:49]
    p=min(1.,float((16 if two else 8)*(1+(v[ix].mean(1)>=2*v.mean()).sum())/5001))
    return dict(bounds=both.tolist(),direction=direction,halves=halves,omission=worst,lag=lag,
                adjusted_p=p,passes=bool(v.mean()>=.02 and min(halves+[worst,lag])>0 and p<=.05))


def study(data,year,check):
    days,bars,_,cash,_=data
    cells={}
    counts=[0,0,0]
    def observe(i,g,names,c,vol,y):
        op=np.array([[bars[s][d]["o"] for d in days[i-20:i+1]] for s in names])
        overnight=np.log(op/c[:,:-1]).sum(1)
        intra=np.log(c[:,1:]/op).sum(1)
        total=np.log(c[:,-1]/c[:,0])
        np.testing.assert_allclose(overnight+intra,total,atol=1e-10)
        x=np.column_stack([np.ones(len(names)),rank(total),rank(vol)])
        z=rank(overnight-intra)
        w=unit(z-x@np.linalg.lstsq(x,z,rcond=None)[0])
        assert max(abs(x.T@w))<1e-9
        future=days[i+1:i+7]
        rows=[]
        for s,value in zip(names,y):
            counts[0]+=1
            if not np.isfinite(value):
                counts[1]+=1
                rows.append([np.nan]*3)
                continue
            if not all(rd.rp.sr.coverage.usable(bars[s].get(d)) for d in future):
                counts[2]+=1
                rows.append([np.nan]*3)
                continue
            rows.append(parts([bars[s][d]["o"] for d in future],
                              [bars[s][d]["c"] for d in future[:-1]],
                              [cash.get(s,{}).get(d,0.) for d in future[1:]]))
        labels=np.column_stack([rows,y])
        assert np.isfinite(labels).sum(0).min()>=3
        cells.setdefault(i,{})[g]=[bounds(w,v) for v in labels.T]
    original=rd.audit(data,year,check,observe)
    assert original==json.loads((tr.HERE/"range_downside_result.json").read_bytes())[str(year)]
    dates=sorted(cells)
    a=np.array([[cells[i][g] for g in sorted(cells[i])] for i in dates])
    assert a.shape==(49,11,4,2)
    mature=[rd.ac.vintage.mature(days[i+6],days[-1]) for i in dates]
    out=dict(counts=counts)
    for j,key in enumerate(("contrast","overnight","negative_intraday","total")):
        out[key]=summarize(a[:,:,j],mature,j==3)
    return out


def run(check):
    check()
    np.testing.assert_allclose(rank(np.array([1,2,2,3])),[-2**-.5,0,0,2**-.5])
    delta,a,b=parts([100.,100.],[99.],[0.])
    assert delta>0 and abs(a-b)<1e-12
    parts([100.,98.,100.],[101.,99.],[2.,0.])
    early=study(rd.rp.load(check)[0],2022,check)
    later=study(rd.ac.vintage.load(check)[2],2023,check)
    check()
    return {"2022":early,"2023":later}


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"session_persistence_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for year,r in report.items():
        print(year,r["counts"])
        for k,v in r.items():
            if k!="counts":
                print(k,v["bounds"],v["adjusted_p"],v["passes"])
