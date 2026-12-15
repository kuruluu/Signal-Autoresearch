"""Fixed earlier-year transfer for stock range. No broker interface."""
from collections import Counter
import json
import numpy as np
import range_2022_panel as rp
import range_alert as alert
from range_risk import ac,feature
from range_robustness import stress

tr=ac.tr


def run(check,observer=None):
    check()
    (days,bars,eligible,cash,events),audit=rp.load(check)
    assert audit==json.loads((tr.HERE/"range_2022_panel_result.json").read_bytes())
    regimes=stress()
    history=[]
    counts=Counter()
    rows=[]
    for d,groups in sorted(eligible.items()):
        check()
        i=days.index(d)
        cells=[]
        for group,names in sorted(groups.items()):
            def field(k):
                return np.array([[bars[s][t][k] for t in days[i-21:i+1]] for s in names],float)
            x=np.column_stack([ac.ef.design(field("c"),field("v")),feature(names,bars,days,i)])
            labels=[]
            for s in names:
                y,reason=rp.sr.outcome(s,days[i+1],days[i+6],bars,cash,events)
                counts[reason]+=1
                labels.append(y)
            y=np.asarray(labels,float)
            assert np.isfinite(y).sum()>=5
            cells.append((x,*ac.ef.intervals(abs(y)),names,y))
        train=[(a,b,[c[:5] for c in cs]) for a,b,cs in history if ac.vintage.mature(b,d)]
        if len(train)>=12:
            sample=[(x[ok]/np.sqrt(len(p)),p/np.sqrt(len(p))) for _,_,cs in train for x,_,_,p,ok in cs]
            coef=ac.model(np.vstack([a for a,b in sample]),np.concatenate([b for a,b in sample]))
            rates=[]
            for x,_,_,_,_,names,y in cells:
                base,aug=[alert.flags(names,x[:,ac.COLUMNS[k]]@coef[k]) for k in ("base","count")]
                direct=alert.flags(names,x[:,-1])
                rates.append([alert.bound(aug-w,y) for w in (base,direct)])
            gain=ac.score(train,[c[:5] for c in cells],(("base","count"),))[0]
            rows.append((d,regimes[d],gain,np.mean(rates,axis=0)))
        if observer is not None:
            observer(days,bars,i,cells,len(train)>=12,regimes[d])
        history.append((d,days[i+6],cells))
    dates,high,a,rates=map(np.asarray,zip(*rows))
    n=len(dates)
    ix=((np.random.default_rng(886).integers(n,size=(5000,(n+3)//4,1))+np.arange(4))%n).reshape(5000,-1)[:,:n]
    v=a[:,0]
    p=float((1+(v[ix].mean(1)>=2*v.mean()).sum())/5001)
    gains=[float(v[g].mean()/a[g,2].mean()) if len(a[g]) else None for g in
           [np.arange(n),*np.array_split(np.arange(n),2),~high,high]]
    check()
    return dict(first=str(dates[0]),last=str(dates[-1]),n=n,stress=int(high.sum()),outcomes=dict(counts),
        gains=gains,p=p,observed=float(1-a[:,3].mean()/a[:,2].mean()),alerts=rates.mean(0).tolist(),
        passes=bool(min(high.sum(),(~high).sum())>=4 and gains[0]>=.01 and min(gains)>0 and p<=.05))


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"range_2022_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
