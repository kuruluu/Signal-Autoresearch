"""Registered lagged links test. Synthetic controls by default."""
import exact_replay as e
import lagged_links as links
import numpy as np
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def design(o,c,v,t,check):
    assert c.shape==v.shape==o.shape and c.shape[1]==9
    assert len(t)==248 and np.all(np.diff(t)==5) and t[0]>=126 and t[-1]+6<len(c)
    assert all(np.isfinite(x).all() and x.min()>0 for x in (o,c,v))
    rows=[]
    for j,i in enumerate(t):
        if j%16==0:
            check()
        base=e.a.dp.features(o,c,v,i)[:7]
        sl=slice(i-25,i-4)
        lag=np.log((c[sl]*v[sl]).mean(0))
        effect,_=links.peer(c,i)
        rows.append(np.vstack([base,lag,effect]))
    z=e.em.units(np.array(rows)).transpose(0,2,1)/18
    assert z.shape==(248,9,9)
    return z/np.maximum(z.std(1,keepdims=True),1e-9)

def controls():
    links.check()
    rng=np.random.default_rng(819)
    c=np.exp(rng.normal(0,.01,(1510,9)).cumsum(0))
    v=rng.lognormal(size=c.shape)
    t=np.arange(260,1500,5)
    noop=lambda:None
    z=design(c,c,v,t,noop)
    copy=c.copy()
    copy[t[100]+1:]*=2
    np.testing.assert_array_equal(design(copy,copy,v,t,noop)[:101],z[:101])
    noise=rng.normal(0,.001,(248,9))
    for k,expected in [(1,True),(-1,False),(0,False)]:
        s=e.score(z,t,noise+.01*(z[:,:,0]+k*z[:,:,-1]),noop)
        print(k,s['passed'],round(s['gain'],5),s['adjusted_p'],round(s['slope'],6))
        assert s['passed']==expected and s['n']==170
        if k==-1:
            assert s['slope']<0 and s['gain']>.01

def run():
    check=e.tr.idle_check()
    check()
    assert e.hashlib.sha256((ROOT/'lagged_links.py').read_text().encode()).hexdigest() in (ROOT/'LAGGED_LINKS.md').read_text()
    results={}
    calendar=None
    for group in e.a.PANELS:
        check()
        data,t,y=e.a.dp.inputs(group)
        _,days,o,c,_,fields,div,_=data
        assert days[-1]<'2024' and y.shape==(248,9) and np.isfinite(y).all()
        dates=[days[i] for i in t]
        if calendar is not None:
            assert calendar==dates
        calendar=dates
        np.testing.assert_allclose(y,e.tr.panel.labels(o,div,t,5),rtol=0,atol=1e-12)
        z=design(o,c,fields['volume'],t,check)
        results[group]=e.score(z,t,y,check)
        assert results[group]['n']==170
    check()
    out=dict(scores=results,screen=all(s['passed'] for s in results.values()),promotion=False)
    path=ROOT/'lagged_links_result.json'
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        path.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print(out)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    if sys.argv[1:]==['--historical']:
        run()
    elif not sys.argv[1:]:
        controls()
    else:
        raise ValueError('unknown mode')
