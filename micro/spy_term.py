"""Exploratory implied volatility slope screen. See SPY_TERM.md."""
import csv
import hashlib
import json
import math
import numpy as np
from spy_vix import audit, source, tr

URL="https://fred.stlouisfed.org/graph/fredgraph.csv?id=VXVCLS&cosd=2007-01-01&coed=2023-12-31"
PIN="010e655979a9b53e3cc420f3d2dbf183e1417221c6c4bd0b81626a5f21f4c2b3"


def fit(x,y,t):
    b=np.linalg.lstsq(x,y,rcond=None)[0]
    q,r=np.linalg.qr(x)
    assert np.max(abs(b-np.linalg.solve(r,q.T@y)))<1e-9
    return float(t@b),float(b[-1])


def score(rows):
    mean,base,aug,beta=np.array(rows).T
    d=base-aug
    n=len(d)
    rng=np.random.default_rng(914)
    starts=rng.integers(n,size=(5000,(n+7)//8))
    idx=((starts[:,:,None]+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=(1+int(np.sum((d-d.mean())[idx].mean(1)>=d.mean())))/5001
    return dict(n=n,vs_mean=float(1-aug.mean()/mean.mean()),
                vs_controls=float(1-aug.mean()/base.mean()),p=p,
                median_beta=float(np.median(beta)),
                passed=bool(aug.mean()<min(mean.mean(),base.mean()) and np.median(beta)<0 and p<=.05))


def lag(days,i,v,w):
    k=days[i-1]
    if k in v and k in w:
        return math.log(v[k]),math.log(w[k]/v[k])


def run(check):
    check()
    assert lag(['a','b'],1,{'b':1},{'b':1}) is None
    x=np.column_stack([np.ones(120),np.random.default_rng(914).normal(size=(120,4))])
    for b in (0.,-.02):
        y=.01*x[:,1]+b*x[:,-1]
        assert abs(fit(x[:-1],y[:-1],x[-1])[1]-b)<1e-12
    raw=(tr.HERE/'state/vxv_bounded_tmp.csv').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==PIN
    rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
    ds=[r['observation_date'] for r in rows]
    assert ds==sorted(set(ds)) and '2007'<=ds[0]<ds[-1]<'2024'
    w={r['observation_date']:float(r['VXVCLS']) for r in rows if r['VXVCLS'] not in ('','.')}
    assert all(math.isfinite(a) and a>0 for a in w.values())
    v=source()
    days,records=audit.build_records()
    dates,o,div=audit.sr.mh.inputs()
    assert dates==days and days[-1]<'2024'
    indexes,features,labels,missing=[],[],[],[]
    for i,f,_ in records:
        if days[i-1]<ds[0]:
            continue
        pair=lag(days,i,v,w)
        if pair is None:
            missing.append(days[i-1])
            continue
        indexes.append(i)
        features.append([1,pair[0],f[-1],f[3],pair[1]])
        labels.append((o[i+6]+sum(div[i+2:i+7]))/o[i+1]-1)
    x,y=np.array(features),np.array(labels)
    out={'early':[],'late':[]}
    for j,i in enumerate(indexes):
        if j%60==0:
            check()
        n=int(np.searchsorted(indexes,i-6))
        if n<104 or days[i]<'2016'<=days[i+6]:
            continue
        assert indexes[n-1]+6<i<=indexes[n]+6
        base,_=fit(x[:n,:-1],y[:n],x[j,:-1])
        pred,b=fit(x[:n],y[:n],x[j])
        out['early' if days[i]<'2016' else 'late'].append(
            [(a-y[j])**2 for a in (y[:n].mean(),base,pred)]+[b])
    report={k:score(a) for k,a in out.items()}
    check()
    return dict(missing=missing,**report)


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_term_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
