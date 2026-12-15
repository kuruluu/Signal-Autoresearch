"""Reconstruct completed stock forecasts from raw snapshots in a guarded idle slot."""
from collections import defaultdict
import json
import math
import sqlite3
from statistics import fmean
import numpy as np
import dividend_quote_source as src
from dividend_quote_audit import parse
import translation


def reconstruct(check,source=src):
    plan,_,_=source.collect() if source is src else source.collect(check)
    year='2023' if source is src else '2022'
    cache={}
    def read(day,symbol):
        if day not in cache:
            check()
            cache[day]=json.loads((source.ROOT/(day+'.json')).read_bytes())['block']
        block=cache[day][symbol]
        status,v=parse(day,block)
        assert status==block['status']
        if v is None:
            return None
        w,m,size=v
        quote=block['last'][0]
        a,b=quote['as'],quote['bs']
        return (1.,math.log(10000/m),math.log(w*m),size,
                math.log(1+block['count']),abs(a-b)/(a+b))
    panel={}
    sessions=sorted(set(plan['slots'])|set(plan['schedule']))
    for decision,prior,outcome,left,right in plan['pairs']:
        assert year+'-01-01'<=prior<decision<outcome<=year+'-12-31'
        i=sessions.index(decision)
        assert i>=4 and sessions[i-4]==prior and sessions[i+1]==outcome
        for s in (left,right):
            x=read(prior,s)
            y=read(outcome,s)
            row=(decision,x,None if y is None else y[2])
            assert panel.setdefault((outcome,s),row)==row
    assert len(panel)=={'2023':2761,'2022':2730}[year]
    return panel


def replay(panel,target,rule,metrics):
    column={'size':3,'updates':4,'imbalance':5}[rule]
    partitions=[[],[]]
    total=valid=0
    for (day,s),(_,x,y) in sorted(panel.items()):
        test=int(day[5:7])>6
        total+=test
        if x is None:
            continue
        valid+=test
        if target=='unusable':
            y=int(y is None)
        if y is not None:
            partitions[int(test)].append((day,(*x[:3],x[column]),y))
    train,test=partitions
    assert [len(train),len(test)]==[metrics['train'],metrics['test']]
    assert [valid/total,len(test)/valid]==metrics['coverage']
    X=np.array([x for _,x,_ in train])
    Y=np.array([y for _,_,y in train])
    losses=[]
    by_stock=[]
    for k in (3,4):
        A=X[:,:k]
        q,r=np.linalg.qr(A)
        beta=np.linalg.solve(r,q.T@Y)
        grouped=defaultdict(list)
        individual=[]
        for day,x,y in test:
            pred=sum(a*b for a,b in zip(beta,x))
            if target=='unusable':
                pred=max(0.,min(1.,pred))
            grouped[day].append((pred-y)**2)
            individual.append((pred-y)**2)
        losses.append(np.array([fmean(v) for v in grouped.values()]))
        by_stock.append(np.asarray(individual))
    base,full=losses
    assert len(base)==metrics['dates']
    q3=np.array([int(d[5:7])<=9 for d in grouped])
    def gain(i):
        return 1-full[i].sum()/base[i].sum() if base[i].sum() else 0.
    np.testing.assert_allclose([beta[-1],base.mean(),gain(slice(None)),gain(q3),gain(~q3)],
        [metrics['slope'],metrics['baseline'],metrics['gain'],*metrics['halves']],atol=1e-11,rtol=1e-9)
    delta=base-full
    n=len(delta)
    rng=np.random.default_rng(935)
    hits=0
    for _ in range(50):
        starts=rng.integers(0,n,(100,-(-n//10)))
        draws=np.take(delta,starts[:,:,None]+np.arange(10),mode='wrap').reshape(100,-1)[:,:n]
        hits+=int(((draws-delta.mean()).mean(axis=1)>=delta.mean()).sum())
    assert min(1,6*(hits+1)/5001)==metrics['adjusted_p']
    gate=(gain(slice(None))>=.01 and min(gain(q3),gain(~q3))>0 and
          n>=70 and min(valid/total,len(test)/valid)>=.8 and 6*(hits+1)/5001<=.05)
    assert bool(gate)==metrics['passed']
    # Diagnostic only. Keep coefficients fixed and recompute equal-day
    # weights after removing each test stock, dropping empty dates.
    symbols=np.array([s for (day,s),(_,x,y) in sorted(panel.items())
                      if int(day[5:7])>6 and x is not None and
                      (target=='unusable' or y is not None)])
    assert len(symbols)==len(test)
    idx=np.unique([day for day,_,_ in test],return_inverse=True)[1]
    omitted=[]
    for s in np.unique(symbols):
        keep=symbols!=s
        counts=np.bincount(idx[keep])
        weights=1/counts[idx[keep]]
        b,f=[weights@v[keep] for v in by_stock]
        if b>0:
            omitted.append(1-f/b)
    months=np.array([day[:7] for day in grouped])
    monthly=[gain(months!=month) for month in np.unique(months)]
    return dict(stocks=len(set(symbols)),days=n,
                omit_stock=[float(min(omitted)),float(max(omitted))],
                omit_month=[float(min(monthly)),float(max(monthly))])


if __name__=='__main__':
    check=translation.idle_check()
    check()
    db=sqlite3.connect((src.ROOT.parent/'lab.db').as_uri()+'?mode=ro',uri=True)
    results=dict(db.execute("select id,result from tasks where id like 'N.stockquote1.%' and status='done'"))
    assert len(results)==6
    panel=reconstruct(check)
    report={}
    for key,raw in sorted(results.items()):
        check()
        result=json.loads(raw)
        assert result['promotion'] is False
        diagnostic=replay(panel,*key.split('.')[2:],result['metrics'])
        report[key]=dict(metrics=result['metrics'],diagnostic=diagnostic,
                         threshold_check_correct=result['correct'])
        print(key,'reproduced')
    check()
    (src.ROOT.parent/'stock_quote_replay.json').write_text(
        json.dumps(report,indent=2,allow_nan=False))
