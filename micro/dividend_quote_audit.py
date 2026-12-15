"""Offline quote decomposition with explicit missing-leg scenarios."""
from collections import defaultdict
from datetime import datetime,timezone
from statistics import fmean
import json
import math
import re
import dividend_quotes as study
tr=study.tr
src=study.src


def parse(day,block):
    if not block['last']:
        assert block['count']==0
        return 'missing',None
    assert len(block['last'])==1 and block['count']>0
    r=block['last'][0]
    match=re.fullmatch(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?Z',r['t'])
    if not match:
        raise ValueError('malformed quote time')
    end=datetime.fromisoformat(day+'T09:35:00').replace(tzinfo=src.q.ZONE)
    stamp=datetime.fromisoformat(match[1]).replace(tzinfo=timezone.utc)
    age=int((end-stamp).total_seconds())*10**9-int((match[2] or '').ljust(9,'0'))
    if not 0<age<=10**10:
        raise ValueError('outside quote interval')
    if age>5*10**9:
        return 'stale',None
    if any(not math.isfinite(r[k]) or r[k]<=0 for k in ('ap','bp','as','bs')):
        return 'invalid',None
    if r['ap']<=r['bp']:
        return 'locked_crossed',None
    return 'ok',((r['ap']-r['bp'])/2,1e4/((r['ap']+r['bp'])/2),math.log(min(r['as'],r['bs'])))


def delta(a,b):
    w,m,z=a
    v,n,t=b
    return ((v-w)*(m+n)/2,(n-m)*(v+w)/2,t-z)


def bounds(costs,cap):
    low=high=0.
    for x,k in zip(costs,(-1,1,1,-1),strict=True):
        if x is None:
            low+=min(0,k*cap)
            high+=max(0,k*cap)
        else:
            low+=k*x
            high+=k*x
    return low,high


def controls():
    def test(t,**kw):
        row=dict(t='2023-06-01T13:34:'+t,ap=101,bp=100,bs=1,**{'as':1})
        row.update(kw)
        return parse('2023-06-01',dict(last=[row],count=1))[0]
    assert test('55Z')=='ok' and test('54.999999999Z')=='stale'
    assert test('59Z',bp=101)=='locked_crossed' and test('59Z',bs=0)=='invalid'
    assert parse('2023-06-01',dict(last=[],count=0))[0]=='missing'
    for invalid in ('49Z','55','59.1234567890Z'):
        try:
            test(invalid)
        except ValueError:
            continue
        raise AssertionError('accepted bad timestamp')
    assert bounds([None,3,4,None],10)==(-13,7)
    assert delta((1,2,3),(2,3,4))==(2.5,1.5,1)


def run(check):
    controls()
    main=study.run(check)
    plan,_,digest=src.collect()
    assert main['digest']==digest
    parsed={}
    for i,d in enumerate(plan['schedule']):
        if i%30==0:
            check()
        raw=json.loads((src.ROOT/(d+'.json')).read_bytes())
        for s,b in raw['block'].items():
            state,info=parse(d,b)
            assert state==b['status']
            parsed[d,s]=info
    daily=defaultdict(list)
    stress={cap:defaultdict(list) for cap in (10,50)}
    for d,a,b,s,p in plan['pairs']:
        legs=[parsed[t,k] for k in (s,p) for t in (a,b)]
        costs=[None if r is None else r[0]*r[1] for r in legs]
        for cap,group in stress.items():
            group[d].append(bounds(costs,cap))
        if None not in legs:
            parts=[u-v for u,v in zip(delta(*legs[:2]),delta(*legs[2:]))]
            assert abs(sum(parts[:2])-study.change(costs))<1e-9
            daily[d].append(parts)
    def average(group):
        rows=[[fmean(col) for col in zip(*events)] for events in group.values()]
        return [fmean(col) for col in zip(*rows)]
    width,price,size=average(daily)
    assert abs(width+price-main['mean_bp'])<1e-9
    assert sum(map(len,daily.values()))==main['complete']
    check()
    return main,dict(width_bp=width,midpoint_bp=price,relative_size=math.expm1(size),
                     stress_bp={str(k):average(g) for k,g in stress.items()})


if __name__=='__main__':
    results=run(tr.idle_check())
    for name,result in zip(('dividend_quotes','dividend_quote_audit'),results):
        path=tr.HERE/(name+'_result.json')
        if path.exists():
            assert json.loads(path.read_bytes())==result
        path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(result)
