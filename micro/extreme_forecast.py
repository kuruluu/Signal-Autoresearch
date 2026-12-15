"""Chronological incremental MAX risk model. No order generation."""
import json
from datetime import date
import numpy as np
import maximum_return as m


def percentile(x):
    return .5+.5*np.sign(x[:,None]-x).mean(1)


def intervals(y):
    ok=np.isfinite(y)
    lower=np.zeros(len(y))
    upper=np.ones(len(y))
    p=percentile(y[ok])
    lower[ok]=p*ok.mean()
    upper[ok]=lower[ok]+1-ok.mean()
    return lower,upper,p,ok


def controls():
    y=np.array([0.,1.,1.,2.,np.nan])
    lo,hi,p,ok=intervals(y)
    np.testing.assert_allclose(p,[.125,.5,.5,.875])
    for value in (-1,0,1,2,3):
        actual=percentile(np.r_[y[:4],value])
        assert (actual>=lo-1e-12).all() and (actual<=hi+1e-12).all()
    assert np.allclose(percentile(np.ones(5)),.5)


def design(prices,volume):
    r=prices[:,1:]/prices[:,:-1]-1
    ends=prices[:,1::5]
    assert ends.shape[1]==5
    dollar=prices*volume
    cols=[r.std(1),(np.minimum(r,0)**2).mean(1),prices[:,-1]/prices[:,0]-1,
          abs(prices[:,-1]/prices[:,-6]-1),abs(ends[:,1:]/ends[:,:-1]-1).mean(1),
          np.log(dollar[:,-1]/dollar[:,1:-1].mean(1)),r.max(1)]
    return np.column_stack([np.ones(len(r)),*map(percentile,cols)])


def records(data,previous,check,key,extra=None,audit=None):
    days,bars,eligible=data[:3]
    rows={}
    def observe(day,g,prices,labels,mature):
        i=days.index(day)
        names=[s for s in eligible[day][g] if not any(
            days[i-21]<d<=day and posted<=day for d,posted,_ in data[4].get(s,()))]
        volume=np.array([[bars[s][d]["v"] for d in days[i-21:i+1]] for s in names])
        x=design(prices,volume)
        if extra is not None:
            x=np.column_stack([x,extra(names,bars,days,i)])
        if audit is not None:
            audit(day,names,labels[:,0])
        rows.setdefault(day,[]).append((x,*intervals(abs(labels[:,0]))))
    parent=json.loads((m.tr.HERE/"maximum_return_result.json").read_bytes())
    assert m.study(data,previous,check,observe)==parent[key]
    return [(day,days[days.index(day)+6],cells) for day,cells in sorted(rows.items())]


def score(train,cells):
    a,b=[],[]
    for _,_,groups in train:
        for x,_,_,p,ok in groups:
            a.append(x[ok]/np.sqrt(len(p)))
            b.append(p/np.sqrt(len(p)))
    A,B=np.vstack(a),np.concatenate(b)
    coefs=[np.linalg.lstsq(A[:,:k],B,rcond=None)[0] for k in (7,8)]
    stats=[]
    for x,lo,hi,p,ok in cells:
        base,aug=[x[:,:len(c)]@c for c in coefs]
        def gain(t):
            return (base-t)**2-(aug-t)**2
        g,h=gain(lo),gain(hi)
        stats.append([np.minimum(g,h).mean(),np.maximum(g,h).mean(),
                      ((base[ok]-p)**2).mean(),((aug[ok]-p)**2).mean()])
    return np.mean(stats,axis=0)


def summary(rows,primary=False):
    a=np.array(rows)
    lo,hi,base,aug=a.mean(0)
    report=dict(n=len(rows),gain_bounds=[float(lo/base),float(hi/base)],observed=float(1-aug/base))
    if primary:
        n=len(a)
        ix=((np.random.default_rng(881).integers(n,size=(5000,(n+3)//4,1))
             +np.arange(4))%n).reshape(5000,-1)[:,:n]
        report["p"]=float((1+(a[ix,0].mean(1)>=2*lo).sum())/5001)
        report["halves"]=[float(g[:,0].mean()/g[:,2].mean()) for g in np.array_split(a,2)]
    return report


def run(check):
    check()
    controls()
    old,new,full,_=m.vintage.load(check)
    history=records(new,old[3],check,"development")+records(full,None,check,"q4")
    assert len(history)==49
    first,later,early=[],[],[]
    for i,(day,end,cells) in enumerate(history):
        if i%6==0:
            check()
        train=[r for r in history[:i] if m.vintage.mature(r[1],day)]
        if len(train)<12:
            continue
        assert all((date.fromisoformat(day)-date.fromisoformat(r[1])).days>=30 for r in train)
        row=score(train,cells)
        if day<"2023-10-02":
            first.append(row)
        else:
            later.append(row)
            if m.vintage.mature(end,full[0][-1]):
                early.append(row)
    assert len(later)==12 and len(early)==8
    a,b,c=summary(first,True),summary(later),summary(early)
    check()
    return dict(development=a,q4=b,lag=c,screen=a["gain_bounds"][0]>=.01 and a["p"]<=.05
                and min(a["halves"]+[b["gain_bounds"][0],c["gain_bounds"][0]])>0)


if __name__=="__main__":
    result=run(m.tr.idle_check())
    path=m.tr.HERE/"extreme_forecast_result.json"
    if path.exists() and json.loads(path.read_bytes())!=result:
        raise ValueError("replay drift")
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
