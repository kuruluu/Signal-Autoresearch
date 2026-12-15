"""Within-sector transaction activity, with uncertain outcomes retained."""
import json
from collections import Counter
from pathlib import Path
import numpy as np
import discovery
import stock_revisit as revisit
import translation

sr=revisit.sr
NAMES=("attention","small_reversal","large_continuation")


def features(rows,days,i):
    window=[rows[d] for d in days[i-21:i+1]]
    c,v,n=np.array([[r["c"],r["v"],r["n"]] for r in window],float).T
    if not np.isfinite([c,v,n]).all() or min(c.min(),n.min(),v.min())<=0:
        raise ValueError("invalid inputs")
    r=c[1:]/c[:-1]-1
    return [r[-1],abs(r[-1]),r[:-1].std(),(c*v)[1:-1].mean(),
            np.log(v[-1]/v[1:-1].mean()),c[-1]/c[-21],np.log(n[-1]/n[1:-1].mean())]


def cell(x,y):
    r,_,_,_,v,_,n=x.T
    if len(r)<12 or np.isfinite(y).sum()<5:
        raise ValueError("insufficient peers")
    controls=list(x.T[:-1])
    small,large=np.maximum(n-v,0),np.maximum(v-n,0)
    scores=[]
    for score,extra,target in ((n,[],abs(y)),(-r*small,[n,small],y),(r*large,[n,large],y)):
        z=controls+extra
        w=discovery.residual(score,z)
        rank=lambda a: sr.unit_rank(a) if np.ptp(a)>0 else np.zeros_like(a)
        design=np.column_stack([np.ones(len(r)),*map(rank,z)])
        ref=rank(score)
        ref=discovery.unit(ref-design@np.linalg.lstsq(design,ref,rcond=1e-10)[0])
        np.testing.assert_allclose(w,ref,atol=1e-8)
        scores.append(revisit.bounded(w,target))
    return scores


def summarize(a):
    daily=a.mean(axis=1)
    low=daily[:,:,0]
    n=len(low)
    idx=((np.random.default_rng(711).integers(n,size=(5000,(n+3)//4,1))+np.arange(4))%n).reshape(5000,-1)[:,:n]
    draws=low[idx].mean(1)
    omitted=(a[:,:,:,0].sum(1,keepdims=True)-a[:,:,:,0]).mean(0)/(a.shape[1]-1)
    result={}
    for j,name in enumerate(NAMES):
        screen=discovery.screen(low[:,j],4)
        p=min(1.,3*(1+int((draws[:,j]>=2*screen["mean"]).sum()))/5001)
        worst=float(omitted[:,j].min())
        result[name]=dict(bounds=daily[:,j].mean(0).tolist(),halves=screen["halves"],
            lower_ci=np.quantile(draws[:,j],[.025,.975]).tolist(),adjusted_p=p,
            weakest_omission=worst,lead=bool(screen["watch"] and p<=.05 and worst>0))
    return result


def evaluate(data,first,check):
    days,bars,eligible,cash,structural=data
    start=days.index(first)
    groups=sorted(eligible[days[start]])
    results=[]
    reasons=Counter()
    for i in range(start,len(days)-6,5):
        if len(results)%4==0:
            check()
        row=[]
        for g in groups:
            x=[]
            y=[]
            for s in eligible[days[i]][g]:
                if any(days[i-251]<d<=days[i] and posted<=days[i] and k!="ambiguous cash"
                       for d,posted,k in structural.get(s,())):
                    continue
                x.append(features(bars[s],days,i))
                outcome,reason=sr.outcome(s,days[i+1],days[i+6],bars,cash,structural)
                reasons[reason]+=1
                y.append(outcome)
            row.append(cell(np.array(x),np.array(y,dtype=float)))
        results.append(row)
    return results,reasons,groups


def run(check):
    check()
    data,frozen,extra=sr.inputs(True)
    results,reasons,groups=evaluate(data,"2023-01-03",check)
    old=json.loads(Path(__file__).with_name("stocks_v2.json").read_bytes())
    if dict(reasons)!=old["outcomes"] or len(results)!=37 or len(groups)!=11:
        raise ValueError("cohort drift")
    check()
    return dict(dates=len(results),groups=len(groups),source=frozen["input_digest"],**extra,
                outcomes=dict(reasons),studies=summarize(np.array(results)),promotion=False)


if __name__=="__main__":
    rng=np.random.default_rng(711)
    fixture=rng.normal(size=(100,7))
    test=cell(fixture,np.exp(fixture[:,-1]))
    assert test[0][0]>.85
    flat=fixture.copy()
    flat[:,-1]=0
    assert not np.any(cell(flat,fixture[:,0])[0])
    r=run(translation.idle_check())
    path=Path(__file__).with_name("stock_activity_result.json")
    if path.exists() and json.loads(path.read_bytes())!=r:
        raise ValueError("replay drift")
    path.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(r["studies"])
