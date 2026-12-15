"""Offline stock quote forecasts on the pinned matched sample."""
import hashlib
import json
from pathlib import Path
import numpy as np
import dividend_quote_source as src

STAGE='stockquote1'
RULES=('size','updates','imbalance')
TARGETS=('spread','unusable')


def packet(target,rule):
    if target not in TARGETS or rule not in RULES:
        raise ValueError('unknown test')
    h=hashlib.sha256()
    for f in (__file__,'STOCK_QUOTE_FORECAST.md','dividend_quote_source.py','quote_source.py'):
        h.update((Path(__file__).parent/f).read_bytes().replace(b'\r\n',b'\n'))
    return dict(parent='STOCK_QUOTE_FORECAST.md',stage=STAGE,source=target,rule=rule,digest=h.hexdigest())


def register(db,add):
    for rule in RULES:
        for target in TARGETS:
            p=packet(target,rule)
            key=f'N.{STAGE}.{target}.{rule}'
            add(db,key,p['parent'],STAGE,target,dict(rule=rule,digest=p['digest']))
            if json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])!=p:
                raise ValueError('registration conflict')


def rows():
    plan,quotes,digest=src.collect()
    blocks={}
    seen={}
    for d,a,b,s,t in plan['pairs']:
        if not '2023-01-01'<=a<d<b<'2024-01-01':
            raise ValueError('chronology')
        for sym in (s,t):
            if seen.setdefault((d,sym),(a,b))!=(a,b):
                raise ValueError('conflicting horizon')
    for (_,sym),(a,b) in sorted(seen.items()):
        state,x=quotes[a][sym]
        if state!='ok':
            yield b,None,None
            continue
        if a not in blocks:
            blocks[a]=json.loads((src.ROOT/(a+'.json')).read_bytes())['block']
        block=blocks[a][sym]
        top=block['last'][0]
        u,v=top['as'],top['bs']
        features=[1.,np.log((top['ap']+top['bp'])/2),np.log(x['cost']),
                  np.log(min(u,v)),np.log1p(block['count']),abs(u-v)/(u+v)]
        status,y=quotes[b][sym]
        yield b,features,np.log(y['cost']) if status=='ok' else None


def evaluate(data,target,rule):
    train,test=[],[]
    total=eligible=0
    for day,x,y in data:
        out=day>='2023-07-01'
        total+=out
        if x is None:
            continue
        eligible+=out
        if target=='unusable':
            y=float(y is None)
        if y is not None:
            (test if out else train).append((day,x[:3]+[x[3+RULES.index(rule)]],y))
    _,X,Y=map(np.asarray,zip(*train))
    dates,A,B=map(np.asarray,zip(*test))
    days,idx=np.unique(dates,return_inverse=True)
    def loss(k):
        beta=np.linalg.lstsq(X[:,:k],Y,rcond=None)[0]
        pred=A[:,:k]@beta
        if target=='unusable':
            pred=pred.clip(0,1)
        return np.bincount(idx,(B-pred)**2)/np.bincount(idx),float(beta[-1])
    base,_=loss(3)
    full,slope=loss(4)
    diff=base-full
    m=len(days)
    starts=np.random.default_rng(935).integers(m,size=(5000,(m+9)//10,1))
    ix=((starts+np.arange(10))%m).reshape(5000,-1)[:,:m]
    p=min(1.,6*(1+int((diff[ix].mean(1)>=2*diff.mean()).sum()))/5001)
    def gain(mask):
        return float(diff[mask].sum()/base[mask].sum()) if base[mask].sum()>0 else 0.
    g=gain(slice(None))
    halves=[gain(days<'2023-10-01'),gain(days>='2023-10-01')]
    coverage=[eligible/total,len(test)/eligible]
    return dict(train=len(train),test=len(test),dates=m,coverage=coverage,gain=g,
                halves=halves,adjusted_p=p,slope=slope,baseline=float(base.mean()),
                passed=bool(g>=.01 and min(halves)>0 and min(coverage)>=.8 and m>=70 and p<=.05))


def execute(key,p,ask):
    target,rule=p['source'],p['rule']
    if p!=packet(target,rule) or key!=f'N.{STAGE}.{target}.{rule}':
        raise ValueError('stock quote drift')
    metrics=evaluate(rows(),target,rule)
    if metrics!=evaluate(rows(),target,rule):
        raise ValueError('replay drift')
    g=metrics['gain']
    prompt=f'Does MSE reduction {g:+.12f} reach at least 0.010? Compare numbers in reason. Judge this condition only.'
    reply=ask(key,prompt,['decision','reason'],{'decision':['yes','no']})
    return dict(status='exploratory only',metrics=metrics,reply=reply,
                correct=reply['decision']==('yes' if g>=.01 else 'no'),promotion=False)
