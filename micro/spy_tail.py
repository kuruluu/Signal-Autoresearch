"""Causal lower-tail calibration on the pinned variance study."""
import hashlib
import json
from pathlib import Path
import numpy as np
import spy_vix as sv

STAGE='spytail1'
MODELS=('history','range','vix')


def packet(model):
    if model not in MODELS:
        raise ValueError('comparison')
    h=hashlib.sha256()
    for f in (__file__,'SPY_TAIL.md','spy_vix.py','spy_range_audit.py','spy_range.py',
              'spy_comovement.py','month_history.py','spy_vix_result.json'):
        h.update((Path(__file__).parent/f).read_bytes().replace(b'\r\n',b'\n'))
    return dict(stage=STAGE,parent='SPY_TAIL.md',source=model,digest=h.hexdigest())


def register(db,add):
    for model in MODELS:
        p=packet(model)
        key=f'N.{STAGE}.{model}'
        add(db,key,p['parent'],STAGE,model,dict(digest=p['digest']))
        if json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])!=p:
            raise ValueError('registration conflict')


def quantiles(t,scale,r):
    assert (np.diff(t)>0).all() and np.isfinite(scale).all() and scale.min()>0
    z=r[:,None]/scale
    idx=[]
    forecasts=[]
    for j,i in enumerate(t):
        n=np.searchsorted(t+6,i)
        if n<104:
            continue
        pos=(n-1)//10
        q=np.partition(z[:n],pos,axis=0)[pos]*scale[j]
        if j%25==0:
            for k in range(scale.shape[1]):
                assert q[k]==sorted(z[:n,k])[pos]*scale[j,k]
        idx.append(j)
        forecasts.append(q)
    return np.array(idx),np.array(forecasts)


def data(check):
    days,o,div=sv.audit.sr.mh.inputs()
    positions={d:i for i,d in enumerate(days)}
    times=[]
    scales=[]
    def observe(day,x,y,t,actual,pred):
        times.append(positions[day])
        variances=[]
        for cols in (list(range(8)),list(range(9)),[*range(8),9],list(range(10))):
            a=x[:,cols]
            b=np.linalg.lstsq(a,y,rcond=None)[0]
            lv=t[cols]@b+np.log(np.exp(y-a@b).mean())
            ref=sv.audit.estimate(a[:,1:],y,t[cols][1:])[1]
            np.testing.assert_allclose(lv,ref,atol=1e-8,rtol=0)
            variances.append(lv)
        np.testing.assert_allclose([variances[1],variances[3]],pred[:,1],atol=1e-9,rtol=0)
        scales.append([*np.sqrt(5*np.exp(variances)),1.])
    parent=sv.run(check,observe)
    if parent!=json.loads((sv.tr.HERE/'spy_vix_result.json').read_bytes()):
        raise ValueError('parent forecast drift')
    t=np.array(times)
    r=np.array([(o[i+6]-o[i+1]+sum(div[i+2:i+7]))/o[i+1] for i in t])
    idx,q=quantiles(t,np.array(scales),r)
    return np.array([days[t[i]] for i in idx]),q,r[idx]


def score(q,r,k):
    residual=r[:,None]-q
    loss=np.maximum(.1*residual,-.9*residual)
    base,joint=loss[:,k],loss[:,3]
    delta=base-joint
    n=len(delta)
    starts=np.random.default_rng(816).integers(n,size=(5000,(n+7)//8,1))
    ix=((starts+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,6*(1+int((delta[ix].mean(1)>=2*delta.mean()).sum()))/5001)
    def gain(mask):
        return float(delta[mask].sum()/base[mask].sum())
    g=gain(slice(None))
    halves=list(map(gain,np.array_split(np.arange(n),2)))
    breaches=(residual<0).mean(0)
    unscaled=float(1-joint.mean()/loss[:,4].mean())
    return dict(n=n,gain=g,halves=halves,adjusted_p=p,vs_unscaled=unscaled,
                breach=float(breaches[3]),unscaled_breach=float(breaches[4]),
                passed=bool(g>=.01 and min(halves)>0 and unscaled>0 and .07<=breaches[3]<=.13 and p<=.05))


def evaluate(days,q,r,model):
    early=days<'2016'
    periods=[score(q[a],r[a],MODELS.index(model)) for a in (early,~early)]
    return dict(early=periods[0],late=periods[1],gain=min(v['gain'] for v in periods),
                adjusted_p=max(v['adjusted_p'] for v in periods),passed=all(v['passed'] for v in periods))


def execute(key,p,ask):
    model=p['source']
    if p!=packet(model) or key!=f'N.{STAGE}.{model}':
        raise ValueError('tail drift')
    args=data(lambda:None)
    metrics=evaluate(*args,model)
    if metrics!=evaluate(*args,model):
        raise ValueError('tail score drift')
    g=metrics['gain']
    reply=ask(key,f'Does minimum loss reduction {g:+.12f} reach at least 0.010? Explain comparison.',
              ['decision','reason'],{'decision':['yes','no']})
    return dict(status='exploratory SPY lower quantile',metrics=metrics,reply=reply,
                correct=reply['decision']==('yes' if g>=.01 else 'no'),promotion=False)
