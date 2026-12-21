"""Market framing transfer. Synthetic by default."""
import exact_replay as e
import framing_noise as f
import numpy as np
import json,sys
from pathlib import Path

def build(t,m,r,base,check):
    assert len(t)==248 and t.min()>=63 and np.all(np.diff(t)==5)
    assert r.shape==(len(m),9) and base.shape==(248,7,9)
    assert all(np.isfinite(v).all() for v in (m,r,base))
    rows=[]
    for j,i in enumerate(t):
        if j%16==0:
            check()
        a,b=m[i-63:i],r[i-63:i]
        gap,se=f.slopes(a,b)
        assert se.min()>1e-12
        x=a-a.mean()
        beta=x@b/(x@x)
        # Residual scale is proportional to slope SE across names on this date.
        z=np.column_stack((np.ones(len(a)),a,np.maximum(a,0)))
        err=b-z@np.linalg.solve(z.T@z,z.T@b)
        sigma=np.sqrt((err**2).sum(0)/(len(a)-3))
        np.testing.assert_allclose(sigma/sigma.mean(),se/se.mean(),atol=1e-10)
        rows.append(np.vstack([base[j],beta,sigma,-abs(gap),-abs(gap/se)]))
    ranks=e.em.units(np.array(rows)).transpose(0,2,1)/18
    return ranks/np.maximum(ranks.std(1,keepdims=True),1e-9)

def evaluate(z,t,y,check):
    assert y.shape==(248,9) and np.isfinite(y).all()
    return {k:e.score(z[:,:,[*range(9),j]],t,y,check) for j,k in enumerate(('raw','scaled'),9)}

def controls():
    rng=np.random.default_rng(819)
    t=np.arange(260,1500,5)
    m=rng.normal(0,.01,1510)
    r=m[:,None]+rng.normal(size=(len(m),9))*np.linspace(.005,.025,9)
    base=rng.normal(size=(248,7,9))
    noop=lambda:None
    z=build(t,m,r,base,noop)
    r[t[100]:]*=2
    alt=build(t,m,r,base,noop)
    np.testing.assert_array_equal(z[:101],alt[:101])
    for k,y in [('risk_only',-.01*z[:,:,8]),('planted',.01*(z[:,:,9]+z[:,:,10]))]:
        result=evaluate(z,t,y+rng.normal(0,.001,(248,9)),noop)
        print(k,[(key,round(v['gain'],5),v['passed']) for key,v in result.items()])
        assert all(v['passed']==(k=='planted') for v in result.values())
    # Independently generate latent sensitivities and outcomes. Neither
    # target uses estimated gaps, fitted coefficients or observed ranks.
    order=rng.permutation(9)
    gap=np.linspace(-1.6,1.6,9)[order]
    residual=rng.normal(0,.001,(len(m),9))
    returns=m[:,None]+.5*np.abs(m[:,None])*gap+residual
    design=build(t,m,returns,base,noop)
    noise=rng.normal(0,.003,(248,9))
    for sign in (-1,1):
        target=noise+sign*.01*abs(gap)
        scores=evaluate(design,t,target,noop)
        print('latent',sign,[(key,round(v['gain'],5),round(v['slope'],6),v['passed']) for key,v in scores.items()])
        assert all(v['passed']==(sign==-1) for v in scores.values())

def historical():
    check=e.tr.idle_check()
    check()
    out={}
    for group in e.a.PANELS:
        check()
        data,t,y=e.a.dp.inputs(group)
        _,days,o,c,_,fields,cash,spy=data
        assert days[-1]<'2024' and t[-1]+6<len(days)
        s=np.array([spy['opens'][d] for d in days])
        div=np.array([spy['dividends'].get(d,0.) for d in days])
        m=(np.diff(s)+div[1:])/s[:-1]
        r=(np.diff(o,axis=0)+np.diff(cash,axis=0))/o[:-1]
        base=np.array([e.a.dp.features(o,c,fields['volume'],i)[:7] for i in t])
        np.testing.assert_allclose(y,e.tr.panel.labels(o,cash,t,5),atol=1e-12,rtol=0)
        out[group]=evaluate(build(t,m,r,base,check),t,y,check)
    check()
    dest=Path(__file__).with_name('framing_transfer_result.json')
    body=dict(scores=out,screen=all(v['passed'] for g in out.values() for v in g.values()),promotion=False)
    if dest.exists():
        assert json.loads(dest.read_text())==body
    else:
        dest.write_text(json.dumps(body,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    if sys.argv[1:]==['--historical']:
        historical()
    elif not sys.argv[1:]:
        controls()
    else:
        raise ValueError('unknown mode')
