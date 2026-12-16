"""Idle-only autonomous proposal and evaluation. No network or order interface."""
import hashlib
import json
from itertools import combinations
from pathlib import Path
import numpy as np
import formula as f
import direction_pipeline as dp

STAGE='discovery1'
PREFIX='N.'+STAGE+'.'
PLAN='AUTONOMOUS_DISCOVERY.md'
SEED=819
DAY=f.expression('day_reversal')
PRICE=['ratio','close',['lag','close',5]]
ATOMS={
 'high':f.expression('high'),
 'activity':f.expression('volume'),
 'skip':f.expression('skip'),
 'risk':f.expression('risk'),
 'week':PRICE,
 'day':DAY,
 'liquidity':['mean','dollar',21],
 'volume_instability':['ratio',['std','volume',21],['mean','volume',21]],
 'trend':['ratio','close',['mean','close',63]],
 'jump':['max',DAY,21],
 'volume_trend':['ratio',['mean','volume',5],['lag',['mean','volume',21],5]],
 'serial':['mean',['interaction',['rank',DAY],['rank',['lag',DAY,1]]],21]}
DESCRIPTIONS=dict(zip(ATOMS,('proximity to annual high','relative dollar volume','skipped momentum',
 '20d volatility','5d return','1d return','average dollar volume','share volume variability',
 'price versus 63d mean','largest daily gain in 21d','recent versus previous volume',
 'persistence of daily peer return ranks')))
PAIRS=list(combinations(ATOMS,2))
PANELS=('sector','style')
PARENTS=['N.direction1.'+k+'.verify' for k in dp.TOPICS]


def tree(a,b):
    return f.canonical(['interaction',['rank',ATOMS[a]],['rank',ATOMS[b]]])


def version():
    h=hashlib.sha256(dp.digest().encode())
    for file in (PLAN,'auto_discovery.py','engine.py'):
        h.update((Path(__file__).parent/file).read_bytes().replace(b'\r\n',b'\n'))
    return h.hexdigest()


def menu(db,prior):
    old={r[0] for r in db.execute('select fingerprint from experiments')}
    old.update(f.identity(f.expression(k)) for k in ('pressure','liquidity','strength'))
    # Peer demeaning before ranking leaves rank unchanged.
    old.update(f.identity(tree('week',k)) for k in ('activity','risk'))
    used=set()
    counts=dict.fromkeys(ATOMS,0)
    for p,r in prior:
        a=p['anchor']
        partners=[r['partner']] if r and r.get('partner') in p['menu'] else p['menu']
        for b in partners:
            used.add(frozenset((a,b)))
            counts[a]+=1
            counts[b]+=1
    remaining=[pair for pair in PAIRS if frozenset(pair) not in used and f.identity(tree(*pair)) not in old]
    for a in sorted(ATOMS,key=counts.get):
        options=[y if x==a else x for x,y in remaining if a in (x,y)]
        if options:
            return a,options


def refill(db,add):
    if db.execute("select 1 from tasks where status in ('queued','running') limit 1").fetchone():
        return
    parents=[]
    for key in PARENTS:
        row=db.execute("select result from tasks where id=? and status='done'",(key,)).fetchone()
        if not row or not json.loads(row[0]).get('reproduced'):
            return
        parents.append((key,json.loads(row[0])['followup']))
    rows=db.execute("select id,packet,status,result from tasks where id glob ? order by rowid",(PREFIX+'*',)).fetchall()
    prior=[]
    pin=version()
    last=PLAN
    feedback='Prior direction screens (follow-up warranted): '+str(parents)
    for key,raw,status,result in rows:
        p=json.loads(raw)
        if p['pin']!=pin or p['parent']!=last:
            return
        r=json.loads(result) if result else None
        if p['step']=='propose':
            prior.append((p,r))
        last=key
        if r and p['step']=='verify':
            feedback='Last pair '+str(r['pair'])+' disposition '+r['status']+' gains '+str(r['gains'])
    step='propose'
    payload={}
    if rows and status=='done':
        if p['step']=='propose' and r['status']=='registered':
            step='score'
            payload=dict(registration=r,proposal=last)
        elif p['step']=='score' and r['status']=='tested':
            step='verify'
            payload=dict(registration=p['registration'],proposal=p['proposal'],scores=r['scores'])
    if step=='propose':
        options=menu(db,prior)
        if not options:
            return
        a,choices=options
        payload=dict(anchor=a,menu=choices,evidence=parents,feedback=feedback)
    number=len(prior)+int(step=='propose')
    key=PREFIX+str(number).zfill(3)+'.'+step
    add(db,key,last,STAGE,PLAN,dict(step=step,pin=pin,**payload))
    return key


def propose(key,p,ask):
    a=p['anchor']
    choices=p['menu']
    prompt=(f"Propose a 5-session US ETF relative return mechanism. Anchor {a}: {DESCRIPTIONS[a]}. "
            "Choose one partner or decline. Signal = product of centered peer ranks. "
            "Positive means matching extremes outperform opposite extremes. Both main effects controlled. "
            "Give a mechanism, confound and measurable falsification. No code or trading. "
            +str({k:DESCRIPTIONS[k] for k in choices})+' '+p['feedback'])
    fields=['partner','direction','mechanism','confound','falsification']
    allowed={'partner':choices+['decline'],'direction':['positive','negative']}
    r=ask(key,prompt,fields,allowed)
    if set(r)!=set(fields) or any(r[k] not in v for k,v in allowed.items()):
        raise ValueError('invalid model choice')
    b=r['partner']
    if b=='decline':
        return dict(status='declined',advice=r,promotion=False)
    expr=tree(a,b)
    sign=1 if r['direction']=='positive' else -1
    return dict(status='registered',partner=b,anchor=a,advice=r,sign=sign,formula=expr,
                formula_hash=f.identity(expr),family=STAGE,parents=PARENTS,seed=SEED,
                data_digest=f.digest([dp.panel.BARS,dp.panel.DIV,dp.dt.et.PINS,dp.dt.WARM]),
                protocol=PLAN,implementation=p['pin'],promotion=False)


def ranks(a,verify):
    if not verify:
        return f.ranks(a)
    return np.array([[(sum(row<v)+.5*sum(row==v))/len(row)-.5 for v in row] for row in a])


def design(data,t,reg,verify):
    _,days,o,c,_,fields,_,_=data
    if days[-1]>='2024' or len(t)!=248 or not np.all(np.diff(t)==5):
        raise ValueError('calendar')
    clock=np.broadcast_to(np.arange(len(c))[:,None],c.shape)
    def calc(node):
        a,available,w=f.compute(node,fields,dict.fromkeys(fields,clock))
        if w>min(t) or np.any(available[t]>clock[t]):
            raise ValueError('timing')
        return a[t]
    x,y=reg['anchor'],reg['partner']
    a,b=[calc(['rank',ATOMS[k]]) for k in (x,y)]
    value=calc(reg['formula'])
    np.testing.assert_allclose(value,a*b,atol=1e-12)
    baseline=np.array([dp.features(o,c,fields['volume'],i)[:7] for i in t])
    controls=[]
    columns=[*baseline.transpose(1,0,2),a,b,reg['sign']*value]
    for index,col in enumerate(columns):
        z=ranks(col,verify)
        if any(np.allclose(z,s*u,atol=1e-12,rtol=0) for u in controls for s in (1,-1)):
            if index==len(columns)-1:
                return None
            continue
        controls.append(z)
    z=np.stack(controls,axis=2)
    return z/np.maximum(z.std(1,keepdims=True),1e-9)


def forecast(z,y,t,verify):
    preds=[[],[]]
    slopes=[]
    for i in range(78,len(t),26):
        assert t[i-2]+6<t[i]<=t[i-1]+6
        target=y[:i-1]
        b=(target-target.mean(1,keepdims=True)).ravel()
        for j,k in enumerate((z.shape[2]-1,z.shape[2])):
            a=z[:i-1,:,:k].reshape(-1,k)
            if verify:
                beta=np.linalg.lstsq(np.vstack([a,5*np.eye(k)]),np.r_[b,np.zeros(k)],rcond=None)[0]
            else:
                beta=np.linalg.solve(a.T@a+25*np.eye(k),a.T@b)
            preds[j].extend(z[i:i+26,:,:k]@beta)
        slopes.append(beta[-1])
    return np.array(preds),float(np.median(slopes))


def evaluate(group,reg,verify=False):
    data,t,y=dp.inputs(group)
    z=design(data,t,reg,verify)
    if z is None:
        return None
    preds,slope=forecast(z,y,t,verify)
    target=ranks(y[78:],verify)
    def corr(p):
        a=ranks(p,verify)
        return (a*target).sum(1)/(np.linalg.norm(a,axis=1)*np.linalg.norm(target,axis=1))
    base,full=map(corr,preds)
    delta=full-base
    if not np.isfinite(delta).all():
        raise ValueError('undefined ranks')
    n=len(delta)
    rng=np.random.default_rng(SEED)
    hits=0
    for _ in range(40):
        starts=rng.integers(n,size=(500,(n+7)//8,1))
        ix=((starts+np.arange(8))%n).reshape(500,-1)[:,:n]
        hits+=int((delta[ix].mean(1)>=2*delta.mean()-1e-12).sum())
    p=min(1.,4*len(PAIRS)*(hits+1)/20001)
    halves=[[float(h.mean()) for h in np.array_split(v,2)] for v in (full,delta)]
    return dict(n=n,gain=float(delta.mean()),ic=float(full.mean()),halves=halves,slope=slope,
                adjusted_p=p,passed=bool(delta.mean()>=.01 and min(sum(halves,[]))>0 and slope>0 and p<=.05))


def execute(db,key,p,ask):
    if p['pin']!=version() or p['source']!=PLAN or not key.startswith(PREFIX):
        raise ValueError('version mismatch')
    if p['step']=='propose':
        return propose(key,p,ask)
    r=p['registration']
    original=db.execute("select result from tasks where id=? and status='done'",(p['proposal'],)).fetchone()
    if not original or json.loads(original[0])!=r or r['formula']!=tree(r['anchor'],r['partner']):
        raise ValueError('registration mismatch')
    verify=p['step']=='verify'
    scores={k:evaluate(k,r,verify) for k in PANELS}
    if None in scores.values():
        if verify:
            raise ValueError('verification alias')
        return dict(status='duplicate',promotion=False)
    if not verify:
        return dict(status='tested',scores=scores,promotion=False)
    for k in PANELS:
        for name,value in scores[k].items():
            np.testing.assert_allclose(value,p['scores'][k][name],atol=1e-10,rtol=1e-9)
    return dict(status='promising' if all(m['passed'] for m in scores.values()) else 'unsupported',
                pair=[r['anchor'],r['partner']],gains=[round(m['gain'],6) for m in scores.values()],
                verified=True,promotion=False)
