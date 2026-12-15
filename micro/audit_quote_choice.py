"""Independent QR fits and pair scoring using the pinned original quote costs."""
from collections import defaultdict
from statistics import fmean
import hashlib
import json
import math
import sqlite3
import numpy as np
import quote_choice as qc
import translation


def verify(year,rule,result,check):
    source=qc.SOURCES[year]
    plan,quotes,_=source.collect(check) if year=='2022' else source.collect()
    def cost(day,s):
        state,item=quotes[day][s]
        return item['cost'] if state=='ok' else None
    blocks={}
    def inputs(day,s):
        if day not in blocks:
            check()
            blocks[day]=json.loads((source.ROOT/(day+'.json')).read_bytes())['block']
        block=blocks[day][s]
        q=block['last'][0]
        return [1., math.log((q['ap']+q['bp'])/2),math.log(cost(day,s)),math.log1p(block['count'])]
    history=defaultdict(dict)
    for d,a,b,l,r in plan['pairs']:
        if int(b[5:7])<=6:
            for s in (l,r):
                if cost(a,s) and cost(b,s):
                    history[s][b]=(inputs(a,s),math.log(cost(b,s)))
    train=[]
    means={}
    for s,obs in history.items():
        if len(obs)<2:
            continue
        means[s]=fmean(v for _,v in obs.values())
        for day,(x,y) in obs.items():
            z=fmean(v for k,(_,v) in obs.items() if k!=day)
            train.append((x[:-1]+([z] if rule=='history' else [])+[x[-1]],y))
    X,Y=map(np.asarray,zip(*train))
    def fit(a):
        q,r=np.linalg.qr(a)
        return np.linalg.solve(r,q.T@Y)
    small,big=fit(X[:,:-1]),fit(X)
    decisions=[]
    for d,a,b,l,r in plan['pairs']:
        if int(d[5:7])<=6 or any(s not in means or not cost(a,s) for s in (l,r)):
            continue
        def forecast(s):
            x=inputs(a,s)
            z=x[:-1]+([means[s]] if rule=='history' else [])
            return small@z,big@(z+[x[-1]])
        left,right=forecast(l),forecast(r)
        decisions.append([d,b,l,r,*[min((u,l),(v,r))[1] for u,v in zip(left,right)]])
    path=source.ROOT.parent/f'N.quotechoice1.{year}.{rule}.json'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==result['decisions_sha256']
    assert decisions==json.loads(path.read_bytes())
    daily=defaultdict(list)
    for d,b,_,_,l,r in decisions:
        x,y=cost(b,l),cost(b,r)
        daily[d].append(0 if l==r else x-y if x and y else None)
    savings=[fmean(v for v in row if v is not None) for row in daily.values()
             if any(v is not None for v in row)]
    stress=[fmean(-10 if v is None else v for v in row) for row in daily.values()]
    m=result['metrics']
    assert len(savings)==m['scored_dates'] and len(decisions)==m['pairs']
    np.testing.assert_allclose([fmean(savings),fmean(stress)],[m['gain'],m['stress']],atol=1e-10)


if __name__=='__main__':
    check=translation.idle_check()
    check()
    db=sqlite3.connect((translation.HERE/'state'/'lab.db').as_uri()+'?mode=ro',uri=True)
    results={}
    for year in qc.SOURCES:
        for rule in qc.RULES:
            check()
            key=f'N.quotechoice1.{year}.{rule}'
            raw,packet=db.execute("select result,packet from tasks where id=? and status='done'",(key,)).fetchone()
            assert qc.packet(year,rule)==json.loads(packet)
            result=json.loads(raw)
            verify(year,rule,result,check)
            results[key]=result['metrics']
    check()
    results['independent_test_warranted']=all(results[f'N.quotechoice1.{year}.history']['passed'] for year in qc.SOURCES)
    print(json.dumps(results,indent=2,allow_nan=False))
