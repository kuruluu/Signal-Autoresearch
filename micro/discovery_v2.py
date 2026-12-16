"""Separate hypothesis construction from evidence-based rejection."""
import json
import hashlib
from pathlib import Path
import numpy as np
import auto_discovery as v1

STAGE='discovery2'
PREFIX='N.discovery2.'
PLAN='DISCOVERY_V2.md'
ANCHORS=('high','skip','week','day','trend','jump')
CONTEXT=('volume_trend','risk','liquidity','serial','activity','volume_instability')
BUDGET='discovery2_validation'
f=v1.f


def version():
    h=hashlib.sha256(v1.version().encode())
    for name in (__file__,PLAN):
        h.update((Path(__file__).parent/name).read_bytes().replace(b'\r\n',b'\n'))
    return h.hexdigest()


def options(db,prior):
    old={r[0] for r in db.execute('select fingerprint from experiments')}
    old.update(f.identity(v1.tree('week',k)) for k in ('activity','risk'))
    old.add(f.identity(v1.tree('skip','risk')))
    for raw, in db.execute("select result from tasks where id glob 'N.discovery1.*.propose' and status='done'"):
        r=json.loads(raw)
        if r['status']=='registered':
            old.add(r['formula_hash'])
    counts=dict.fromkeys(v1.ATOMS,0)
    for p,r in prior:
        a=p['anchor']
        b=r['partner'] if r else p['menu'][0]
        if b not in p['menu']:
            raise ValueError('choice drift')
        old.add(f.identity(v1.tree(a,b)))
        counts[a]+=1
        counts[b]+=1
    k=len(prior)%len(CONTEXT)
    for a in sorted(ANCHORS,key=counts.get):
        choices=[b for b in sorted(CONTEXT[k:]+CONTEXT[:k],key=counts.get)
                 if f.identity(v1.tree(a,b)) not in old]
        if choices:
            return a,choices[:3]


def limit(db,attempts,verified):
    row=db.execute('select value from settings where name=?',(BUDGET,)).fetchone()
    if row:
        cap=json.loads(row[0])
        if attempts>=cap['attempts'] or verified>=cap['verified']:
            db.execute("update settings set value='pause' where name='mode' and value='run'")
            db.execute('delete from settings where name=?',(BUDGET,))
            return True
    return False


def refill(db,add):
    if db.execute("select 1 from tasks where status in ('queued','running') limit 1").fetchone():
        return
    evidence=[]
    for parent in v1.PARENTS:
        row=db.execute("select result from tasks where id=? and status='done'",(parent,)).fetchone()
        if not row or not json.loads(row[0]).get('reproduced'):
            return
        evidence.append([parent,json.loads(row[0])['followup']])
    pin=version()
    last=PLAN
    trials=[]
    verified=0
    feedback='Earlier ETF demand, skew and absorption screens: '+str([p[1] for p in evidence])
    step='propose'
    extra={}
    for key,raw,status,result in db.execute("select id,packet,status,result from tasks where id glob ? order by rowid",(PREFIX+'*',)):
        p=json.loads(raw)
        if p['pin']!=pin or p['parent']!=last:
            return
        last=key
        r=json.loads(result) if result else None
        step='propose'
        if p['step']=='propose':
            trials.append((p,r))
            if r and r['status']=='registered':
                step='score'
                extra=dict(registration=r,proposal=key)
        elif p['step']=='score' and r and r['status']=='tested':
            step='verify'
            extra=dict(registration=p['registration'],proposal=p['proposal'],scores=r['scores'])
        elif p['step']=='verify' and r:
            verified+=int(r['verified'])
            feedback='Last pair '+str(r['pair'])+' disposition '+r['status']
    if step=='propose':
        if limit(db,len(trials),verified):
            return
        menu=options(db,trials)
        if not menu:
            return
        a,choices=menu
        extra=dict(anchor=a,menu=choices,evidence=evidence,feedback=feedback)
    index=len(trials)+int(step=='propose')
    key=PREFIX+str(index).zfill(3)+'.'+step
    add(db,key,last,STAGE,PLAN,dict(step=step,pin=pin,**extra))
    return key


def propose(key,p,ask):
    a=p['anchor']
    anchor=v1.DESCRIPTIONS[a]
    menu=p['menu']
    options={str(i+1):v1.DESCRIPTIONS[k] for i,k in enumerate(menu)}
    prompt=(f'ETF research. Which variable could most plausibly change how {anchor} predicts '
            f'next-week relative returns? Choose one number for investigation only. {options}. '
            +p['feedback'])
    selection=ask(key,prompt,['choice'],{'choice':list(options)})
    first=f.digest(prompt)
    if selection['choice'] not in options:
        raise ValueError('invalid selection')
    b=menu[int(selection['choice'])-1]
    context=v1.DESCRIPTIONS[b]
    prompt=(f'Explain a testable ETF hypothesis. Predictor X = {anchor}. Context Z = {context}. '
            'When Z is higher, how does the slope of next five-session return on X change? '
            'increases means more positive, decreases means more negative. Choose no_link only '
            'if no economic channel. In channel explain WHY using economic behavior. '
            'Name a competing explanation in confound. No calculation instructions.')
    fields=['slope','channel','confound']
    allowed=['increases','decreases','no_link']
    r=ask(key,prompt,fields,{'slope':allowed})
    if set(r)!=set(fields) or r['slope'] not in allowed:
        raise ValueError('invalid thesis')
    common=dict(anchor=a,partner=b,advice=r,selection=selection,promotion=False,
                prompt_hashes=[first,f.digest(prompt)],model='local Nemotron')
    if r['slope']=='no_link':
        return dict(status='declined',**common)
    if len(r['channel'].split())<4 or r['channel'].lower()==r['confound'].lower():
        return dict(status='incomplete',**common)
    expr=v1.tree(a,b)
    sign=1 if r['slope']=='increases' else -1
    return dict(status='registered',**common,sign=sign,formula=expr,formula_hash=f.identity(expr),
                family=STAGE,parents=v1.PARENTS,seed=v1.SEED,protocol=PLAN,implementation=p['pin'],
                hypothesis=f'Higher {context} makes the five-session slope on {anchor} more '+('positive' if sign>0 else 'negative'),
                reject='Nonpositive median signed slope or failure of incremental rank criteria in either panel',
                data_digest=f.digest([v1.dp.panel.BARS,v1.dp.panel.DIV,v1.dp.dt.et.PINS,v1.dp.dt.WARM]))


def execute(db,key,p,ask):
    if p['pin']!=version() or p['source']!=PLAN or not key.startswith(PREFIX):
        raise ValueError('version mismatch')
    if p['step']=='propose':
        return propose(key,p,ask)
    r=p['registration']
    original=db.execute("select result from tasks where id=? and status='done'",(p['proposal'],)).fetchone()
    if (not original or json.loads(original[0])!=r or r['status']!='registered'
        or r['formula']!=v1.tree(r['anchor'],r['partner']) or p['step'] not in ('score','verify')):
        raise ValueError('registration mismatch')
    verify=p['step']=='verify'
    scores={k:v1.evaluate(k,r,verify) for k in v1.PANELS}
    if None in scores.values():
        if verify:
            raise ValueError('verification alias')
        return dict(status='duplicate',promotion=False)
    if not verify:
        return dict(status='tested',scores=scores,promotion=False)
    for k in v1.PANELS:
        for name,value in scores[k].items():
            np.testing.assert_allclose(value,p['scores'][k][name],atol=1e-10,rtol=1e-9)
    return dict(status='promising' if all(m['passed'] for m in scores.values()) else 'unsupported',
                pair=[r['anchor'],r['partner']],gains=[round(m['gain'],6) for m in scores.values()],
                verified=True,promotion=False)
