"""Chronological bidirectional transaction activity forecasts."""
import json
import numpy as np
import range_downside as rd
from extreme_forecast import percentile,intervals
tr=rd.tr


def features(x):
    prior=x[:,:-1]
    assert x.shape[1]==21 and np.isfinite(x).all() and x.min()>0
    return [percentile(a) for a in (x[:,-1]/prior.mean(1),
        x[:,-5:].mean(1)/x[:,:15].mean(1),prior.std(1)/prior.mean(1))]


def models(x,y):
    coefs=[]
    for a in (x[:,:-3],x):
        beta=np.linalg.lstsq(a,y,rcond=None)[0]
        assert np.max(abs(a.T@(a@beta-y)))<1e-8
        coefs.append(beta)
    return coefs


def controls():
    rng=np.random.default_rng(893)
    x=rng.normal(size=(2000,11))
    x[:,0]=1
    for k in (0,1):
        y=x[:,1]+rng.normal(size=len(x))+k*x[:,-1]
        losses=[np.mean((x[1000:,:len(b)]@b-y[1000:])**2) for b in models(x[:1000],y[:1000])]
        assert (losses[1]<.75*losses[0]) if k else abs(losses[0]-losses[1])<.05
    z=np.arange(1,211).reshape(10,21)
    np.testing.assert_allclose(features(z),features(2*z))


def assess(a):
    assert a.shape==(37,11,4)
    daily=a.mean(1)
    lo,hi,base,aug=daily.mean(0)
    ix=((np.random.default_rng(893).integers(37,size=(5000,10,1))+np.arange(4))%37).reshape(5000,-1)[:,:37]
    p=min(1.,float(4*(1+(daily[ix,0].mean(1)>=2*lo).sum())/5001))
    def gain(x):
        return float(x[...,0].mean()/x[...,2].mean())
    halves=[gain(x) for x in np.array_split(daily,2)]
    worst=min(gain(np.delete(a,j,axis=1)) for j in range(11))
    return dict(bounds=[float(lo/base),float(hi/base)],observed=float(1-aug/base),
                halves=halves,worst=worst,adjusted_p=p,
                passes=bool(lo/base>=.01 and min(halves+[worst])>0 and p<=.05))


def evaluate(data,year,check,extra=None):
    days,bars,_,_,events=data
    rows={}
    missing=[0,0]
    def observe(i,g,names,c,vol,_):
        def field(k):
            return np.array([[bars[s][d][k] for d in days[i-20:i+1]] for s in names],float)
        v,n=field("v"),field("n")
        ratio=field("h")[:,-1]/field("l")[:,-1]
        assert np.isfinite(ratio).all() and ratio.min()>=1
        base=[np.ones(len(c)),percentile(abs(c[:,-1]/c[:,-2]-1)),percentile(vol),
              percentile(np.log(ratio)),percentile((c[:,1:-1]*v[:,:-1]).mean(1))]
        inputs=features(v),features(n)
        additions=[] if extra is None else extra(c)
        if extra is not None:
            assert len(additions)==3
        d=days[i+1]
        cell=[]
        for j,(k,x) in enumerate((("v",v),("n",n))):
            design=np.column_stack(base+inputs[j]+inputs[1-j]+additions)
            target=[]
            for idx,s in enumerate(names):
                r=bars[s].get(d)
                if not r or not np.isfinite(r[k]) or r[k]<=0 or any(t==d for t,_,_ in events.get(s,())):
                    missing[j]+=1
                    target.append(np.nan)
                else:
                    target.append(r[k]/x[idx,1:].mean())
            assert np.isfinite(target).sum()>=5
            cell.append((design,*intervals(np.asarray(target))))
        rows.setdefault(i,[]).append(cell)
    parent=rd.audit(data,year,check,observe)
    assert parent==json.loads((tr.HERE/"range_downside_result.json").read_bytes())[str(year)]
    report={}
    for j,key in enumerate(("volume","count")):
        xx,yy,loss=[],[],[]
        previous=-1
        for step,i in enumerate(sorted(rows)):
            if step%10==0:
                check()
            assert previous<i
            previous=i+1
            if step>=12:
                coefs=models(np.vstack(xx),np.concatenate(yy))
                scores=[]
            for cell in rows[i]:
                x,lo,hi,p,ok=cell[j]
                if step>=12:
                    u,v=[x[:,:len(b)]@b for b in coefs]
                    g,h=[(u-y)**2-(v-y)**2 for y in (lo,hi)]
                    scores.append([np.minimum(g,h).mean(),np.maximum(g,h).mean(),
                                   ((u[ok]-p)**2).mean(),((v[ok]-p)**2).mean()])
                xx.append(x[ok]/np.sqrt(len(p)))
                yy.append(p/np.sqrt(len(p)))
            if step>=12:
                loss.append(scores)
        report[key]=dict(unknown=missing[j],**assess(np.array(loss)))
    return report


def run(check):
    check()
    controls()
    first=evaluate(rd.rp.load(check)[0],2022,check)
    second=evaluate(rd.ac.vintage.load(check)[2],2023,check)
    check()
    return {"2022":first,"2023":second}


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"activity_forecast_result.json"
    if path.exists() and json.loads(path.read_bytes())!=result:
        raise ValueError("replay drift")
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
