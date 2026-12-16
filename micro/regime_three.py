"""Manual bounded study, requiring a paused worker."""
import hashlib
import json
import numpy as np
import auto_discovery as ad
import direction_pipeline as dp
from direction_transfer import tr

RULES=('trend','liquidity','defensive')


def inputs(group):
    data,t,y=dp.inputs(group)
    _,days,o,c,_,fields,cash,spy=data
    assert days[-1]<'2024' and len(t)==248 and np.all(np.diff(t)==5)
    np.testing.assert_allclose(y,(o[t+6]-o[t+1]+cash[t+6]-cash[t+1])/o[t+1],atol=1e-12)
    p=np.array([spy['opens'][d] for d in days])
    div=np.array([spy['dividends'].get(d,0.) for d in days])
    m=(np.diff(p)+div[1:])/p[:-1]
    r=(np.diff(o,axis=0)+np.diff(cash,axis=0))/o[:-1]
    rows=[]
    states=[]
    for i in t:
        market=m[i-63:i]
        a=market-market.mean()
        beta=a@r[i-63:i]/(a@a)
        raw=dp.features(o,c,fields['volume'],i)[:7]
        rows.append(np.vstack((raw,beta)))
        wealth=np.r_[1.,np.cumprod(1+market)]
        states.append([np.prod(1+market[-21:])>1,
                       np.mean(market[-5:]**2)>np.mean(market**2),
                       wealth[-1]<=.95*max(wealth)])
    return np.array(rows),np.array(states),y,t


def design(raw,state,j,verify=False):
    ranks=np.array([ad.ranks(col,verify) for col in raw.transpose(1,0,2)]).transpose(1,2,0)
    z=ranks/np.maximum(ranks.std(1,keepdims=True),1e-9)
    extra=z[:,:,(2,6,5)[j]]*state[:,j,None]*(1 if j!=2 else -1)
    return np.dstack((z,extra))


def score(pred,slope,y,state):
    base,full=[dp.panel.corr(p,y[78:]) for p in pred]
    delta=full-base
    n=len(delta)
    ix=np.random.default_rng(820).integers(n,size=(5000,(n+7)//8,1))
    ix=((ix+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,6*(1+int((delta[ix].mean(1)>=2*delta.mean()-1e-12).sum()))/5001)
    halves=[[float(a.mean()) for a in np.array_split(v,2)] for v in (full,delta)]
    active=int(state[78:].sum())
    return dict(n=n,active=active,base=float(base.mean()),ic=float(full.mean()),
                gain=float(delta.mean()),halves=halves,slope=slope,adjusted_p=p,
                passed=bool(min(active,n-active)>=30 and delta.mean()>=.01 and
                            min(sum(halves,[]))>0 and slope>0 and p<=.05))


def controls():
    rng=np.random.default_rng(820)
    t=5*np.arange(248)
    raw=rng.normal(size=(248,8,9))
    states=rng.random((248,3))<.5
    for j in range(3):
        z=design(raw,states,j)
        noise=rng.normal(size=(248,9))
        y=noise*.05+z[:,:,-1]+.4*z[:,:,0]
        pred,slope=ad.forecast(z,y,t,False)
        assert score(pred,slope,y,states[:,j])['passed']
        assert not score(*ad.forecast(z,noise,t,False),noise,states[:,j])['passed']
        y[77:]*=-10
        np.testing.assert_array_equal(pred[:,:26],ad.forecast(z,y,t,False)[0][:,:26])


def run(check):
    check()
    controls()
    sources={}
    for group in ad.PANELS:
        check()
        sources[group]=inputs(group)
    np.testing.assert_array_equal(sources['sector'][1],sources['style'][1])
    results={}
    for j,name in enumerate(RULES):
        results[name]={}
        for group,(raw,states,y,t) in sources.items():
            check()
            z=design(raw,states,j)
            pred,slope=ad.forecast(z,y,t,False)
            alt,b=ad.forecast(design(raw,states,j,True),y,t,True)
            np.testing.assert_allclose(pred,alt,atol=1e-10)
            np.testing.assert_allclose(slope,b,atol=1e-10)
            m=score(pred,slope,y,states[:,j])
            assert m['passed']==score(alt,b,y,states[:,j])['passed']
            results[name][group]=m
        results[name]['advance']=all(results[name][g]['passed'] for g in ad.PANELS)
    check()
    return results


if __name__=='__main__':
    check=tr.idle_check()
    pin=hashlib.sha256((tr.HERE/'REGIME_THREE.md').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    result=run(check)
    assert result==run(check)
    print(json.dumps(dict(plan=pin,results=result),allow_nan=False,indent=2))
