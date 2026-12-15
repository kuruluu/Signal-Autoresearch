"""Conditional ETF risk only. No broker or order interface."""
import hashlib
import json
from pathlib import Path
import numpy as np
import panel
import direction_transfer as dt

STAGE='downbeta1'
GROUPS=('sector','style')
RULES=('asymmetry','recency')


def packet(group,rule):
    if group not in GROUPS or rule not in RULES:
        raise ValueError('unknown test')
    h=hashlib.sha256()
    for f in (__file__,'DOWN_BETA.md','panel.py','direction_transfer.py','etf_transfer.py','etf_transfer_source.py'):
        h.update((Path(__file__).parent/f).read_bytes().replace(b'\r\n',b'\n'))
    return dict(stage=STAGE,parent='DOWN_BETA.md',source=group,rule=rule,digest=h.hexdigest())


def register(db,add):
    for rule in RULES:
        for group in GROUPS:
            p=packet(group,rule)
            key=f'N.{STAGE}.{group}.{rule}'
            add(db,key,p['parent'],STAGE,group,dict(rule=rule,digest=p['digest']))
            if json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])!=p:
                raise ValueError('registration conflict')


def features(r,m,rule):
    def beta(i):
        return m[i]@r[i]/(m[i]@m[i])
    def vol(n):
        return .5*np.log((r[-n:]**2).sum(0)/(m[-n:]@m[-n:]))
    b=beta(slice(-21,None))
    extra=beta(m<0)-beta(m>0) if rule=='asymmetry' else beta(slice(-5,None))-b
    x=np.column_stack([b,beta(slice(None)),vol(21),vol(126),extra])
    return np.column_stack([np.eye(r.shape[1]),x-x.mean(0)])


def sample(data,rule):
    days,o,cash,spy=data[1],data[2],data[6],data[-1]
    if days[-1]>'2023-12-31':
        raise ValueError('calendar')
    s=np.array([spy['opens'][d] for d in days])
    div=np.array([spy['dividends'].get(d,0.) for d in days])
    r=(o[1:]-o[:-1]+np.diff(cash,axis=0))/o[:-1]
    m=(np.diff(s)+div[1:])/s[:-1]
    start=next(i for i,d in enumerate(days) if d>='2019')
    assert start>=126
    t=np.arange(start,len(days)-6,5)
    x=np.array([features(r[i-126:i],m[i-126:i],rule) for i in t])
    j=t[:,None]+np.arange(1,6)
    y=r[j]
    return t,x,np.minimum(m[j],0),y-y.mean(2,keepdims=True),next(k for k,i in enumerate(t) if days[i]>='2021')


def predict(t,x,m,y,start):
    # Each window contributes X'X scaled by down-market energy and
    # X'y by the down-market cross-product. No division for flat windows.
    energy=(m*m).sum(1)
    cross=np.einsum('ij,ijk->ik',m,y)
    gram=np.cumsum((x.transpose(0,2,1)@x)*energy[:,None,None],axis=0)
    rhs=np.cumsum(np.einsum('ijk,ij->ik',x,cross),axis=0)
    pred=[]
    slopes=[]
    for i in range(start,len(t)):
        k=np.searchsorted(t+6,t[i])-1
        if k<0:
            raise ValueError('no mature train data')
        b=np.linalg.solve(gram[k],rhs[k])
        a=np.linalg.solve(gram[k,:-1,:-1],rhs[k,:-1])
        pred.append([x[i,:,:-1]@a,x[i]@b])
        slopes.append(b[-1])
    return np.array(pred),slopes


def evaluate(t,x,m,y,start):
    pred,slopes=predict(t,x,m,y,start)
    err=pred[:,:,None,:]*m[start:,None,:,None]-y[start:,None,:,:]*(m[start:,None,:,None]<0)
    base,full=(err**2).sum((2,3)).T
    delta=base-full
    n=len(base)
    idx=np.random.default_rng(763).integers(n,size=(5000,(n+7)//8,1))
    ix=((idx+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,4*(1+int((delta[ix].mean(1)>=2*delta.mean()).sum()))/5001)
    def gain(i):
        return float(delta[i].sum()/base[i].sum())
    g=gain(slice(None))
    halves=list(map(gain,np.array_split(np.arange(n),2)))
    slope=float(np.median(slopes))
    return dict(windows=n,down_days=int((m[start:]<0).sum()),gain=g,halves=halves,
                adjusted_p=p,slope=slope,passed=n>=140 and g>=.01 and min(halves)>0 and slope>0 and p<=.05)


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
    reply=ask(key,f'Does conditional loss reduction {g:+.12f} reach at least 0.010? Compare numbers only.',
              ['decision','reason'],{'decision':['yes','no']})
    return dict(status='exploratory relative downside exposure',metrics=metrics,reply=reply,
                correct=reply['decision']==('yes' if g>=.01 else 'no'),promotion=False)
