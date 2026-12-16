"""Fixed manifest. Only registered Python functions can score observations."""
from pathlib import Path
import hashlib
import json
import numpy as np
import direction_transfer as dt
import panel

STAGE='direction1'
PLAN='DIRECTION_PIPELINE.md'
TOPICS={'demand':'21-day correlation of returns with change in log volume predicts continuation',
        'crowding':'positive 63-day peer-relative skew predicts underperformance',
        'absorption':'lower 21-day absolute intraday move per dollar predicts outperformance'}
STEPS=('critique','sector','style','verify')


def digest():
    h=hashlib.sha256()
    for f in (__file__,PLAN,'direction_transfer.py','panel.py','formula.py','etf_transfer_source.py','etf_transfer.py'):
        h.update((Path(__file__).parent/f).read_bytes().replace(b'\r\n',b'\n'))
    return h.hexdigest()


def manifest():
    pin=digest()
    parent=PLAN
    for topic in TOPICS:
        for step in STEPS:
            key=f'N.{STAGE}.{topic}.{step}'
            yield key,dict(stage=STAGE,source=topic,parent=parent,step=step,digest=pin)
            parent=key


def refill(db,add):
    # A changed manifest must never overwrite or silently extend a prior wave.
    for key,p in manifest():
        row=db.execute('select packet,status from tasks where id=?',(key,)).fetchone()
        if row is None:
            add(db,key,p['parent'],STAGE,p['source'],dict(step=p['step'],digest=p['digest']))
            return key
        if json.loads(row[0])!=p or row[1]!='done':
            return None


def inputs(group):
    style,t,y=dt.cohort()
    if group=='style':
        return style,t,y
    data=panel.panel()
    assert not panel.audit(data)['exclusions']
    u=np.array([data[1].index(style[1][i]) for i in t])
    return data,u,panel.labels(data[2],data[6],u,5)


def features(o,c,v,i):
    assert i>=126
    r=c[i-62:i+1]/c[i-63:i]-1
    a=r[-21:]-r[-21:].mean(0)
    b=np.diff(np.log(v[i-21:i+1]),axis=0)
    b-=b.mean(0)
    den=np.linalg.norm(a,axis=0)*np.linalg.norm(b,axis=0)
    relative=r-r.mean(1,keepdims=True)
    relative-=relative.mean(0)
    sd=relative.std(0)
    sl=slice(i-20,i+1)
    dollar=c[sl]*v[sl]
    controls=[c[i]/c[i-n]-1 for n in (1,5,21,63,126)]
    controls.extend([r[-21:].std(0),np.log(dollar).mean(0)])
    return np.array([*controls,np.divide((a*b).sum(0),den,out=np.zeros(9),where=den>0),
                     np.divide(-(relative**3).mean(0),sd**3,out=np.zeros(9),where=sd>0),
                     -(abs(c[sl]/o[sl]-1)/dollar).mean(0)])


def design(raw,topic,verify):
    if not np.isfinite(raw).all():
        raise ValueError('nonfinite features')
    if verify:
        def midrank(a):
            return [(sum(a<v)+.5*sum(a==v))/len(a)-.5 for v in a]
        ranks=np.array([[midrank(a) for a in row] for row in raw])
    else:
        ranks=dt.diagnostics.f.ranks(raw)
    z=ranks/np.maximum(ranks.std(2,keepdims=True),1e-9)
    k=7+list(TOPICS).index(topic)
    for j in range(k):
        if any(np.allclose(z[:,j],sign*z[:,k],atol=1e-12,rtol=0) for sign in (1,-1)):
            raise ValueError('rank alias')
    return z[:,[*range(7),k]].transpose(0,2,1)


def fit(z,y,t,verify=False):
    target=y-y.mean(1,keepdims=True)
    preds=[[],[]]
    slopes=[]
    for i in range(78,len(y),26):
        assert t[i-2]+6<t[i]<=t[i-1]+6
        b=target[:i-1].ravel()
        for j,k in enumerate((7,8)):
            A=z[:i-1,:,:k].reshape(-1,k)
            if verify:
                beta=np.linalg.lstsq(np.vstack([A,5*np.eye(k)]),np.r_[b,np.zeros(k)],rcond=None)[0]
            else:
                beta=np.linalg.solve(A.T@A+25*np.eye(k),A.T@b)
            preds[j].extend(z[i:i+26,:,:k]@beta)
        slopes.append(beta[-1])
    return np.array(preds),float(np.median(slopes))


def evaluate(group,topic,verify=False):
    data,t,y=inputs(group)
    _,days,o,c,_,fields,cash,_=data
    assert len(t)==248 and days[-1]<'2024' and np.all(np.diff(t)==5)
    np.testing.assert_allclose(y,(o[t+6]-o[t+1]+cash[t+6]-cash[t+1])/o[t+1],atol=1e-12)
    raw=np.array([features(o,c,fields['volume'],i) for i in t])
    pred,slope=fit(design(raw,topic,verify),y,t,verify)
    if verify:
        def corr(a,b):
            def rank(x):
                return [sum(x<v)+.5*sum(x==v) for v in x]
            return np.corrcoef(rank(a),rank(b))[0,1]
        base,full=[np.array([corr(a,b) for a,b in zip(p,y[78:],strict=True)]) for p in pred]
    else:
        base,full=[panel.corr(p,y[78:]) for p in pred]
    delta=full-base
    n=len(delta)
    starts=np.random.default_rng(817).integers(n,size=(5000,(n+7)//8,1))
    ix=((starts+np.arange(8))%n).reshape(5000,-1)[:,:n]
    # Nine-name Spearman values are discrete. Count numerical ties as ties.
    hits=int((delta[ix].mean(1)>=2*delta.mean()-1e-12).sum())
    p=min(1.,6*(hits+1)/5001)
    halves=[[float(h.mean()) for h in np.array_split(a,2)] for a in (full,delta)]
    return dict(n=n,ic=float(full.mean()),gain=float(delta.mean()),halves=halves,slope=slope,
                adjusted_p=p,passed=bool(delta.mean()>=.01 and min(sum(halves,[]))>0 and slope>0 and p<=.05))


def execute(db,key,p,ask):
    if dict(manifest()).get(key)!=p:
        raise ValueError('manifest drift')
    topic,step=p['source'],p['step']
    result=dict(status=step,promotion=False)
    if step=='critique':
        prompt=f'ETF hypothesis: {TOPICS[topic]} over next five sessions. Give a confound and one measurable falsification. No dates or trading.'
        result['advice']=ask(key,prompt,['confound','falsification'])
    elif step in ('sector','style'):
        m=evaluate(step,topic)
        result['metrics']=m
        prompt=f"Does incremental rank correlation {m['gain']:+.12f} reach 0.010? Explain comparison."
        reply=ask(key,prompt,['decision','reason'],{'decision':['yes','no']})
        result.update(reply=reply,correct=reply['decision']==('yes' if m['gain']>=.01 else 'no'))
    else:
        passed=[]
        for group in ('sector','style'):
            ref=f'N.{STAGE}.{topic}.{group}'
            raw=db.execute("select result from tasks where id=? and status='done'",(ref,)).fetchone()[0]
            m=json.loads(raw)['metrics']
            for name,value in evaluate(group,topic,True).items():
                np.testing.assert_allclose(value,m[name],atol=1e-10,rtol=1e-9)
            passed.append(m['passed'])
        result.update(reproduced=True,followup=all(passed))
    return result
