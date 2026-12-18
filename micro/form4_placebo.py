"""Failure analysis only. Select peers before looking at later quotes."""
import json
import math
from collections import Counter,defaultdict
import numpy as np
from dividend_quote_audit import parse
import form4_placebo_source as src
from source_intake import HERE,digest

def choose(pre,names,excluded,alt):
    if names[0] in excluded or pre.get(names[0]) is None:
        return None
    a=pre[names[0]]
    best=None
    distance=math.inf
    for s in names[1:]:
        if s in excluded or pre.get(s) is None:
            continue
        b=pre[s]
        diff=max(a,b)/min(a,b) if alt else abs(math.log(a/b))
        if diff<distance and diff<=(1.25 if alt else math.log(1.25)):
            best,distance=s,diff
    return best

def point(before,after,names,excluded,alt):
    s=names[0]
    peer=choose(before,names,excluded,alt)
    if peer is None:
        return 'no baseline match',None
    if after.get(s) is None or after.get(peer) is None:
        return 'unusable post',None
    a,b,c,d=before[s],before[peer],after[s],after[peer]
    x=math.log(a/b)
    y=math.log(c/d)
    effect=math.log(a*d/(b*c)) if alt else x-y
    return 'ok',np.array([x,y,effect,(a-b)-(c-d)])

def check_fixture():
    for alt in [False,True]:
        names=['a','b','c']
        pre=dict(a=10,b=11,c=12)
        assert choose(pre,names,[],alt)=='b'
        assert point(pre,dict(a=9,c=9),names,[],alt)[1] is None
        assert choose(dict(a=10,b=13),names,[],alt) is None
        assert point(pre,pre,names,[],alt)[1][2]==0
        assert point(pre,dict(a=8,b=11),names,[],alt)[1][2]>0
    z=np.arange(20)/20
    assert abs(adjust(z,.04+.9*z,False)-.04)<1e-9
    assert abs(adjust(z,.9*z,True))<1e-9

def adjust(x,y,alt):
    if alt:
        a=np.column_stack((np.ones(len(x)),x))
        return float(np.linalg.lstsq(a,y,rcond=None)[0][0])
    xc=x-x.mean()
    return float(y.mean()-x.mean()*(xc@y)/(xc@xc))

def widths(root,snaps,alt):
    out={}
    for day,rows in snaps.items():
        if alt:
            block=json.loads((root/(day+'.json')).read_text())['block']
        out[day]={}
        for name,(status,v) in rows.items():
            if alt:
                state,vals=parse(day,block[name])
                assert state==status
                out[day][name]=None if vals is None else vals[0]*vals[1]
            else:
                out[day][name]=None if status!='ok' else v['cost']
    return out

def summary(records):
    days=defaultdict(list)
    for d,row in records:
        days[d].append(row)
    x=np.array([np.mean(day,0) for day in days.values()])
    return dict(n=len(records),dates=len(days),mean=x.mean(0).tolist()),x

def analyze(year,original,placebo,actual,prior,alt):
    windows={(d,s):(a,b) for d,s,a,b in placebo['pairs'] if d.startswith(year)}
    counts=Counter()
    pairs=[]
    events=[]
    for d,pre,post,names,excluded in original['groups']:
        if not d.startswith(year):
            continue
        status,x=point(actual[pre],actual[post],names,excluded,alt)
        counts['event '+status]+=1
        if x is not None:
            events.append((d,x))
        key=d,names[0]
        if key not in windows or x is None:
            continue
        a,b=windows[key]
        assert b<pre
        assert set(names)<=prior[a].keys() and set(names)<=prior[b].keys()
        status,y=point(prior[a],prior[b],names,excluded,alt)
        counts['placebo '+status]+=1
        if y is not None:
            pairs.append((d,np.r_[x,y,x-y]))
    event,_=summary(events)
    paired,z=summary(pairs)
    coverage=len(pairs)/len(windows)
    assert coverage<.7 and len(pairs)<60
    adj=adjust(z[:,8],z[:,10],alt)
    return dict(eligible=len(windows),coverage=coverage,counts=dict(counts),events=event,
                paired=paired,adjusted=adj,status='coverage blocked',promotion=False)

def run():
    import translation
    check=translation.idle_check()
    check()
    a,events,h=src.prior.collect(check)
    assert json.loads((HERE/'form4_liquidity_result.json').read_text())['snapshots']==h
    b,prior,pin=src.collect(check)
    out=dict(registration=digest(json.loads(src.REG.read_text())),snapshots=pin,
             columns=['pre log gap','post log gap','log improvement','bp improvement'],
             paired_order=['event','placebo','event minus placebo'])
    for alt in (False,True):
        check()
        w=widths(src.prior.ROOT,events,alt)
        v=widths(src.ROOT,prior,alt)
        for y in ('2022','2023'):
            report=analyze(y,a,b,w,v,alt)
            if alt:
                for k in ('events','paired'):
                    np.testing.assert_allclose(report[k]['mean'],out[y][k]['mean'],atol=1e-10,rtol=0)
                assert abs(report['adjusted']-out[y]['adjusted'])<1e-10 and report['counts']==out[y]['counts']
            else:
                out[y]=report
                print(y,report)
    check()
    path=HERE/'form4_placebo_result.json'
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        with path.open('x') as f:
            json.dump(out,f,indent=2)
            f.write('\n')

if __name__=='__main__':
    check_fixture()
    run()
