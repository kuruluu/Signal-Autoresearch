"""Paired individual-stock risk classification. No portfolio interface."""
import json
import numpy as np
import range_2022_panel as rp
from range_alert import flags
from range_risk import feature,ac

tr=ac.tr


def metrics(w,y):
    ok=np.isfinite(y)
    z=y[ok]
    fixed=w[ok]@np.column_stack([z<=-.05,np.clip(-z,0,.1),z>=.05])
    width=np.array([1.,.1,1.])
    return np.array([fixed+op(w[~ok],0).sum()*width for op in (np.minimum,np.maximum)])


def audit(data,year,check,observer=None):
    days,bars,eligible,cash,events=data
    if year==2022:
        dates=sorted(eligible)
    else:
        dates=[]
        for first,last in [("2023-01-03","2023-09-29"),("2023-10-02","2023-12-29")]:
            dates.extend(days[days.index(first):days.index(last)-5:5])
    assert len(dates)==49
    cells=[]
    mature=[]
    prev={}
    changes=[]
    overlap=[]
    unknown=0
    for j,day in enumerate(dates):
        if j%6==0:
            check()
        i=days.index(day)
        mature.append(ac.vintage.mature(days[i+6],days[-1]))
        groups=[]
        for g,stocks in sorted(eligible[day].items()):
            names=[s for s in stocks if not any(days[i-21]<d<=day and post<=day
                                                for d,post,_ in events.get(s,()))]
            assert len(names)>=5
            c=np.array([[bars[s][d]["c"] for d in days[i-21:i+1]] for s in names],float)
            vol=(c[:,1:]/c[:,:-1]-1).std(1)
            width=feature(names,bars,days,i)
            v,r=[flags(names,-value) for value in (vol,width)]
            for value,w in [(vol,v),(width,r)]:
                chosen=sorted(zip(value,names))[:len(names)//5]
                assert {s for _,s in chosen}==set(np.asarray(names)[w>0])
            y=np.array([rp.sr.outcome(s,days[i+1],days[i+6],bars,cash,events)[0] for s in names],float)
            if observer is not None:
                observer(i,g,names,c,vol,y)
            unknown+=int((~np.isfinite(y)&((v+r)>0)).sum())
            groups.append([metrics(w,y) for w in (v,r,v-r)])
            overlap.append(float(np.minimum(v,r).sum()))
            current=[set(np.asarray(names)[w>0]) for w in (v,r)]
            if g in prev:
                changes.append([len(a-b)/len(a) for a,b in zip(current,prev[g])])
            prev[g]=current
        assert len(groups)==11
        cells.append(groups)
    a=np.asarray(cells)
    low=a[:,:,2,0,:2]
    path=low.mean(1)
    ix=((np.random.default_rng(887).integers(49,size=(5000,13,1))+np.arange(4))%49).reshape(5000,-1)[:,:49]
    p=np.minimum(1.,4*(1+(path[ix].mean(1)>=2*path.mean(0)).sum(0))/5001)
    halves=np.array([g.mean(0) for g in np.array_split(path,2)])
    worst=np.min([np.delete(low,j,axis=1).mean((0,1)) for j in range(11)],axis=0)
    lag=path[mature].mean(0)
    passes=(p<=.05)&(path.mean(0)>=[.0025,.0005])&(halves.min(0)>0)&(worst>0)&(lag>0)
    return dict(dates=len(dates),unknown=unknown,overlap=float(np.mean(overlap)),
                new_members=np.mean(changes,0).tolist(),bounds=a.mean((0,1)).tolist(),
                halves=halves.tolist(),worst=worst.tolist(),mature=lag.tolist(),
                adjusted_p=p.tolist(),passes=passes.tolist())


def run(check):
    check()
    np.testing.assert_allclose(metrics(np.array([1.,-1.,0.]),np.array([-.2,np.nan,np.nan])),
                               [[0,0,-1],[1,.1,0]])
    np.testing.assert_allclose(metrics(np.zeros(2),np.array([np.nan,np.nan])),0)
    data,meta=rp.load(check)
    assert meta==json.loads((tr.HERE/"range_2022_panel_result.json").read_bytes())
    early=audit(data,2022,check)
    del data
    late=audit(ac.vintage.load(check)[2],2023,check)
    check()
    return {"2022":early,"2023":late}


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"range_downside_result.json"
    if path.exists() and json.loads(path.read_bytes())!=result:
        raise ValueError("replay drift")
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
