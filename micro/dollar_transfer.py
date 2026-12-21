"""Guarded stock range interaction, with sharp marginal missing-label bounds."""
import dollar_range
import numpy as np
import json,sys
from pathlib import Path
from publish_result import publish

def weights(names,c,h,l,v):
    n=len(names)
    assert n>=12 and c.shape==(n,22) and h.shape==l.shape==v.shape==(n,21)
    assert all(np.isfinite(a).all() and a.min()>0 for a in (c,h,l,v))
    daily=c[:,1:]/c[:,:-1]-1
    peak=daily.max(1)
    lottery=np.zeros(n)
    lottery[np.lexsort((names,-peak))[:n//3]]=1
    price=np.log(c[:,-1])
    width=h.max(1)-l.min(1)
    assert width.min()>0
    controls=[np.ones(n),price,lottery,price*lottery,peak,c[:,-1]/c[:,0]-1,
              daily.std(1),np.log((c[:,1:]*v).mean(1))]
    def design(z):
        return np.column_stack(controls+[z,z*lottery])
    x=design(np.log(width))
    assert np.linalg.matrix_rank(x)==10
    contrast=np.zeros((2,10))
    contrast[:,-1]=-1
    contrast[1,-2]=-1
    w=contrast@np.linalg.pinv(x)
    other=design(np.log(width/c[:,-1]))
    q,r=np.linalg.qr(other)
    independent=np.linalg.solve(r.T,contrast.T).T@q.T
    np.testing.assert_allclose(w,independent,rtol=1e-8,atol=1e-9)
    np.testing.assert_allclose(w@x,contrast,atol=1e-9)
    return w,x

def bounds(w,y):
    y=np.asarray(y,float)
    assert not np.isinf(y).any()
    missing=np.isnan(y)
    mid=w@np.clip(np.nan_to_num(y),-.2,.2)
    half=.2*abs(w[:,missing]).sum(1)
    return np.column_stack([mid-half,mid+half])

def score(rows,check):
    a=np.array(rows)
    assert len(a)>=45 and a.shape[1:]==(2,2)
    lower=a[:,:,0]
    halves=np.array([x.mean(0) for x in np.array_split(lower,2)])
    n=len(a)
    rng=np.random.default_rng(819)
    hits=np.zeros(2)
    for j in range(40):
        if j%5==0:
            check()
        starts=rng.integers(n,size=(500,(n+3)//4,1))
        ix=((starts+np.arange(4))%n).reshape(500,-1)[:,:n]
        hits+=(lower[ix].mean(1)>=2*lower.mean(0)-1e-12).sum(0)
    p=np.minimum(1,4*(hits+1)/20001)
    return dict(n=n,means=a.mean(0).tolist(),halves=halves.tolist(),adjusted=p.tolist(),
                passed=bool(halves.min()>0 and p.max()<=.05 and lower.mean(0).min()>0))

def annual(data,year,check):
    import stock_reversal as sr
    days,bars,eligible,cash,events=data
    assert days[-1]<'2024' and days[-1][:4]==year
    start=next(i for i,d in enumerate(days) if d[:4]==year)
    rows=[]
    counts={}
    for i in range(start,len(days)-6,5):
        check()
        d=days[i]
        cells=[]
        for sector,group in sorted(eligible[d].items()):
            names=sorted(s for s in group if not any(days[i-21]<date<=d and posted<=d
                         for date,posted,_ in events.get(s,())))
            def field(k,n):
                return np.array([[bars[s][day][k] for day in days[i+1-n:i+1]] for s in names],float)
            w,_=weights(names,field('c',22),field('h',21),field('l',21),field('v',21))
            y=[]
            for s in names:
                value,why=sr.outcome(s,days[i+1],days[i+6],bars,cash,events)
                counts[why]=counts.get(why,0)+1
                y.append(value)
            cells.append(bounds(w,y))
        assert len(cells)==11
        rows.append(np.mean(cells,axis=0))
    return dict(score(rows,check),counts=counts)

def verify_pin():
    import hashlib
    root=Path(__file__).parent
    pin=json.loads((root/'dollar_transfer_pin.json').read_text())
    assert len(pin['files'])==8
    for name,digest in pin['files'].items():
        assert hashlib.sha256((root/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,name

def historical():
    import translation as tr
    import range_2022_panel as rp
    check=tr.idle_check()
    check()
    panel,audit=rp.load(check)
    assert audit==json.loads((tr.HERE/'range_2022_panel_result.json').read_text())
    first=annual(panel,'2022',check)
    check()
    panel,_,_=rp.sr.inputs(repaired=True)
    second=annual(panel,'2023',check)
    check()
    publish(tr.HERE/'dollar_transfer_result.json',dict(first=first,second=second,
            screen=first['passed'] and second['passed'],promotion=False))

def controls():
    rng=np.random.default_rng(819)
    n=60
    c=np.exp(rng.normal(0,.02,(n,22)).cumsum(1))*rng.uniform(5,200,(n,1))
    h=c[:,1:]*1.01
    l=c[:,1:]*.99
    w,x=weights(np.arange(n),c,h,l,rng.lognormal(size=h.shape))
    y=-.01*x[:,-1]
    planted=bounds(w,y)
    np.testing.assert_allclose(planted,.01,atol=1e-10)
    null=bounds(w,-.01*x[:,3])
    np.testing.assert_allclose(null,0,atol=1e-10)
    y[0]=np.nan
    np.testing.assert_allclose(bounds(w,y),np.sort(np.array([w@np.nan_to_num(y,nan=v) for v in (-.2,.2)]).T),atol=1e-10)
    assert score([planted]*49,lambda:None)['passed']
    assert not score([null]*49,lambda:None)['passed']
    print('coefficient identity, price interaction, missing bound and gate controls passed')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    verify_pin()
    if sys.argv[1:]==['--historical']:
        historical()
    elif not sys.argv[1:]:
        controls()
    else:
        raise ValueError('unknown mode')
