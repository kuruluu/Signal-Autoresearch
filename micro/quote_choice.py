"""Frozen choice experiment. Outputs are quote comparisons only."""
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import audit_stock_quote as audit
import stock_quote_transfer as prior

STAGE='quotechoice1'
SOURCES={'2022':prior.src,'2023':audit.src}
RULES=('plain','history')


def packet(year,rule):
    if year not in SOURCES or rule not in RULES:
        raise ValueError('unknown comparison')
    h=hashlib.sha256()
    for name in (__file__,'QUOTE_CHOICE.md','audit_stock_quote.py','dividend_quote_audit.py',
                 'quote_source.py','stock_quote_transfer_source.py','dividend_quote_source.py'):
        h.update((Path(__file__).parent/name).read_bytes().replace(b'\r\n',b'\n'))
    h.update((SOURCES[year].ROOT/'digest.txt').read_bytes())
    return dict(stage=STAGE,parent='QUOTE_CHOICE.md',source=year,rule=rule,digest=h.hexdigest())


def register(db,add):
    for rule in RULES:
        for year in SOURCES:
            p=packet(year,rule)
            key=f'N.{STAGE}.{year}.{rule}'
            add(db,key,p['parent'],STAGE,year,dict(rule=rule,digest=p['digest']))
            if json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])!=p:
                raise ValueError('registration conflict')


def decide(year,rule,pairs,panel):
    history=defaultdict(list)
    cutoff=year+'-07-01'
    for (day,s),row in sorted(panel.items()):
        if not day.startswith(year+'-'):
            raise ValueError('wrong year')
        if day<cutoff:
            _,x,y=row
            if x is not None and y is not None:
                history[s].append((x,y))
    means={s:math.fsum(y for _,y in rows)/len(rows) for s,rows in history.items() if len(rows)>=2}
    def vector(s,x,y=None):
        z=[1,x[1],x[2]]
        if rule=='history':
            n=len(history[s])
            z.append(means[s] if y is None else (means[s]*n-y)/(n-1))
        return z+[x[4]]
    X,Y=map(np.asarray,zip(*[(vector(s,x,y),y) for s in means for x,y in history[s]]))
    def fit(a):
        b,_,rank,_=np.linalg.lstsq(a,Y,rcond=None)
        if rank!=a.shape[1]:
            raise ValueError('rank deficient')
        return b
    models=fit(X[:,:-1]),fit(X)
    choices=[]
    for d,a,b,left,right in pairs:
        if not year+'-01-01'<=a<d<b<=year+'-12-31':
            raise ValueError('invalid horizon')
        if d<cutoff:
            continue
        symbols=(left,right)
        if any(s not in means or panel[b,s][1] is None for s in symbols):
            continue
        features={s:vector(s,panel[b,s][1]) for s in symbols}
        selected=[min(symbols,key=lambda s:(beta@features[s][:len(beta)],s)) for beta in models]
        choices.append((d,b,left,right,*selected))
    return choices


def evaluate(choices,panel):
    daily=defaultdict(list)
    stress=defaultdict(list)
    valid=[0,0]
    switches=observed=0
    for d,b,_,_,s,t in choices:
        x,y=panel[b,s][2],panel[b,t][2]
        valid[0]+=x is not None
        valid[1]+=y is not None
        switches+=s!=t
        if s!=t and (x is None or y is None):
            stress[d].append(-10.)
            continue
        observed+=s!=t
        saving=0. if s==t else math.exp(x)-math.exp(y)
        daily[d].append(saving)
        stress[d].append(saving)
    n=len(daily)
    def average(group):
        return float(np.mean([np.mean(v) for v in group.values()])) if group else 0.
    gain=average(daily)
    sensitivity=average(stress)
    halves=[average({d:v for d,v in daily.items() if (d[5:7]<'10')==q3}) for q3 in (True,False)]
    p=1.
    if n:
        values=np.array([np.mean(daily[d]) for d in sorted(daily)])
        idx=np.random.default_rng(935).integers(n,size=(5000,(n+9)//10,1))
        draws=((idx+np.arange(10))%n).reshape(5000,-1)[:,:n]
        hits=int((values[draws].mean(1)>=2*gain).sum())
        p=min(1.,4*(hits+1)/5001)
    count=len(choices)
    coverage=observed/switches if switches else 0.
    return dict(pairs=count,dates=len(stress),scored_dates=n,switches=switches,
                switch_rate=switches/count if count else None,complete_switches=observed,
                coverage=coverage,usable=[v/count if count else None for v in valid],
                gain=gain,units='half spread bp',halves=halves,stress=sensitivity,adjusted_p=p,
                passed=n>=70 and coverage>=.8 and min(halves)>0 and p<=.05 and gain>=.1 and sensitivity>0)


def execute(key,p,ask):
    year,rule=p['source'],p['rule']
    if packet(year,rule)!=p or key!=f'N.{STAGE}.{year}.{rule}':
        raise ValueError('choice drift')
    source=SOURCES[year]
    if year=='2022' and (source.ROOT/'digest.txt').read_text()!=prior.VINTAGE:
        raise ValueError('vintage')
    panel=audit.reconstruct(lambda:None,source)
    pairs=source.plan()['pairs']
    choices=decide(year,rule,pairs,panel)
    raw=json.dumps(choices,sort_keys=True).encode()
    path=source.ROOT.parent/(key+'.json')
    if not path.exists():
        audit.src.q.src.store(path,raw)
    if path.read_bytes()!=raw:
        raise ValueError('decision drift')
    metrics=evaluate(choices,panel)
    if evaluate(json.loads(raw),panel)!=metrics:
        raise ValueError('replay drift')
    g=metrics['gain']
    prompt=f'Does the quoted saving {g:+.12f} bp reach at least 0.1 bp? Compare numbers only.'
    reply=ask(key,prompt,['decision','reason'],{'decision':['yes','no']})
    return dict(status='exploratory quote differences in bp',metrics=metrics,reply=reply,
                correct=reply['decision']==('yes' if g>=.1 else 'no'),promotion=False,
                decisions_sha256=hashlib.sha256(raw).hexdigest())
