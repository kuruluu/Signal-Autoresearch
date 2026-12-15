"""ETF tracking risk only. No broker or order interface."""
import hashlib
import json
from pathlib import Path
import numpy as np
import panel
import direction_transfer as dt

STAGE='active1'
GROUPS=('sector','style')
RULES=('participation','concentration')


def packet(group,rule):
    if group not in GROUPS or rule not in RULES:
        raise ValueError('unknown test')
    h=hashlib.sha256()
    for f in (__file__,'ACTIVE_RISK.md','panel.py','direction_transfer.py','etf_transfer.py','etf_transfer_source.py'):
        h.update((Path(__file__).parent/f).read_bytes().replace(b'\r\n',b'\n'))
    return dict(stage=STAGE,parent='ACTIVE_RISK.md',source=group,rule=rule,digest=h.hexdigest())


def register(db,add):
    for rule in RULES:
        for group in GROUPS:
            p=packet(group,rule)
            key=f'N.{STAGE}.{group}.{rule}'
            add(db,key,p['parent'],STAGE,group,dict(rule=rule,digest=p['digest']))
            if json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])!=p:
                raise ValueError('registration conflict')


def logms(r):
    return np.log(np.maximum((r*r).mean(0),1e-12))


def sample(data,rule):
    days,o,volume,cash,spy=data[1],data[2],data[5]['volume'],data[6],data[-1]
    if days[-1]>'2023-12-31' or np.any(volume<=0):
        raise ValueError('invalid input')
    price=np.array([spy['opens'][d] for d in days])
    div=np.array([spy['dividends'].get(d,0.) for d in days])
    market=(np.diff(price)+div[1:])/price[:-1]
    active=(np.diff(o,axis=0)+np.diff(cash,axis=0))/o[:-1]-market[:,None]
    t=np.arange(next(i for i,d in enumerate(days) if d>='2019'),len(days)-6,5)
    assert t[0]>=63
    x=[]
    for i in t:
        cols=[np.eye(9)]
        for n in (5,21,63):
            cols.extend([logms(active[i-n:i]),np.full(9,logms(market[i-n:i]))])
        if rule=='participation':
            extra=np.log(volume[i-4:i+1].mean(0)/volume[i-25:i-4].mean(0))
            extra-=extra.mean()
        else:
            a=active[i-21:i]**2
            extra=np.divide(a.max(0),a.sum(0),out=np.zeros(9),where=a.sum(0)>0)
        x.append(np.column_stack([*cols,extra]))
    y=np.array([logms(active[i+1:i+6]) for i in t])
    start=next(k for k,i in enumerate(t) if days[i]>='2021')
    return t,np.array(x),y,start,rule


def predict(t,x,y,start):
    rows=[]
    slopes=[]
    gram=np.cumsum(x.transpose(0,2,1)@x,axis=0)
    rhs=np.cumsum(np.einsum('ijk,ij->ik',x,y),axis=0)
    for i in range(start,len(t)):
        k=np.searchsorted(t+6,t[i])-1
        if k<0:
            raise ValueError('insufficient history')
        preds=[]
        for width in (-1,None):
            b=np.linalg.solve(gram[k,:width,:width],rhs[k,:width])
            preds.append(x[i,:,:width]@b)
            if i in (start,len(t)-1):
                mask=t+6<t[i]
                direct=np.linalg.lstsq(x[mask,:,:width].reshape(-1,len(b)),y[mask].ravel(),rcond=None)[0]
                np.testing.assert_allclose(b,direct,atol=1e-7,rtol=1e-7)
        rows.append(preds)
        slopes.append(b[-1])
    return np.array(rows),slopes


def evaluate(t,x,y,start,rule):
    pred,slopes=predict(t,x,y,start)
    base,full=((pred-y[start:,None,:])**2).mean(2).T
    delta=base-full
    n=len(base)
    starts=np.random.default_rng(815).integers(n,size=(5000,(n+7)//8,1))
    ix=((starts+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,4*(1+int((delta[ix].mean(1)>=2*delta.mean()).sum()))/5001)
    def gain(i):
        return float(delta[i].sum()/base[i].sum())
    g=gain(slice(None))
    halves=list(map(gain,np.array_split(np.arange(n),2)))
    slope=float(np.median(slopes))
    signed=slope if rule=='participation' else -slope
    return dict(windows=n,gain=g,halves=halves,slope=slope,adjusted_p=p,
                passed=n>=140 and g>=.01 and min(halves)>0 and signed>0 and p<=.05)


def execute(key,p,ask):
    group,rule=p['source'],p['rule']
    if packet(group,rule)!=p or key!=f'N.{STAGE}.{group}.{rule}':
        raise ValueError('risk drift')
    data=panel.panel() if group=='sector' else dt.cohort()[0]
    if group=='sector' and panel.audit(data)['exclusions']:
        raise ValueError('sector eligibility')
    args=sample(data,rule)
    metrics=evaluate(*args)
    if metrics!=evaluate(*args):
        raise ValueError('replay drift')
    g=metrics['gain']
    reply=ask(key,f'Does tracking loss reduction {g:+.12f} reach at least 0.010? Compare numbers only.',
              ['decision','reason'],{'decision':['yes','no']})
    return dict(status='exploratory tracking risk',metrics=metrics,reply=reply,
                correct=reply['decision']==('yes' if g>=.01 else 'no'),promotion=False)
