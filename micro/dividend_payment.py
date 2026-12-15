"""Retrospective delayed post-payment ranks. No order logic."""
from bisect import bisect_right
from collections import defaultdict
from datetime import date
import json
import numpy as np
from dividend_clock import q,tr


def age(day,payment):
    return (date.fromisoformat(day)-date.fromisoformat(payment)).days


def comparisons(a,b):
    if a is None or b is None:
        return -1,1,np.nan
    v=int(b>a)-int(b<a)
    return v,v,b-a


def signal(days,paid,posted):
    j=bisect_right(days,max(paid,posted))
    return j if j<len(days) and age(days[j],paid)<=7 else None


def matched(days,bars,eligible,roster,events,check):
    history=defaultdict(list)
    targets=defaultdict(set)
    for (kind,_),r in events.items():
        if kind!='cash_dividends' or r['special'] or r['foreign'] or float(r['rate'])<=0:
            continue
        s,p,d=r['symbol'],r['payable_date'],r['process_date']
        if s not in roster or not p or not r['ex_date']<p:
            continue
        history[s].append((p,d))
        j=signal(days,p,d)
        if j is not None and j+6<len(days) and days[j] in eligible:
            targets[j].add(s)
    for i,day in enumerate(days[:-6]):
        if i%15==0:
            check()
        if not targets.get(i):
            continue
        for group,names in eligible[day].items():
            if not targets[i].intersection(names):
                continue
            pool=[]
            recent=set()
            for s in names:
                ages=[age(day,p) for p,d in history[s] if max(d,p)<day]
                if not any(30<=a<=365 for a in ages):
                    continue
                if min(ages)<=7:
                    recent.add(s)
                pool.append(s)
            peers=sorted(set(pool)-recent)
            if len(peers)<3:
                continue
            c=np.array([[bars[s][t]['c'] for t in days[i-20:i+1]] for s in pool])
            features=np.column_stack([c[:,-1]/c[:,-6]-1,(c[:,1:]/c[:,:-1]-1).std(1)])
            ranks=((features[:,None,:]>features[None,:,:]).sum(1)+
                   .5*(features[:,None,:]==features[None,:,:]).sum(1))
            pos=dict(zip(pool,ranks))
            for s in sorted(recent & targets[i]):
                matches=sorted(peers,key=lambda u:(abs(pos[s]-pos[u]).sum(),u))[:3]
                assert s not in matches
                yield i,s,matches


def population(check):
    (days,bars,eligible,cash,structural),meta=q.extension(check)
    assert meta['prior_added']==85 and days[-1]=='2023-12-29'
    roster=q.source.original.roster()
    _,_,_,events,_=q.sr.coverage.load()
    events,_=q.sr.reconcile(events)
    check()
    _,late,h=q.source.fetch()
    assert h==q.PIN and not events.keys()&late.keys()
    events.update(late)
    return days,bars,eligible,cash,structural,roster,events


def run(check,observer=None):
    check()
    toy=['2023-01-03','2023-01-04','2023-01-05']
    assert signal(toy,toy[0],toy[1])==2 and signal(toy,'2022-12-01',toy[0]) is None
    assert comparisons(None,.1)[:2]==(-1,1) and comparisons(-.1,.2)[:2]==(1,1)
    days,bars,eligible,cash,structural,roster,events=population(check)
    selected=defaultdict(list)
    for i,s,peers in matched(days,bars,eligible,roster,events,check):
        selected[i].append((s,peers))
    daily=[]
    gaps=[]
    known=set()
    count=missing=0
    halves=[[],[]]
    for i,day in enumerate(days[:-6]):
        if day<'2023':
            continue
        if i%15==0:
            check()
        daily.append([np.nan,np.nan])
        if not selected.get(i):
            continue
        def outcome(s):
            start,end=days[i+1],days[i+6]
            a=q.sr.outcome(s,start,end,bars,cash,structural)[0]
            if a is not None:
                o=bars[s][start]['o']
                ref=(bars[s][end]['o']-o+sum(cash[s].get(t,0) for t in days[i+2:i+7]))/o
                assert abs(ref-a)<1e-10
            return a
        scores=[]
        for s,matches in selected[i]:
            if observer is not None:
                observer(days,i,s,matches,bars,structural)
            a=outcome(s)
            pairs=np.array([comparisons(a,outcome(u)) for u in matches])
            scores.append(pairs[:,:2].mean(0))
            missing+=int(np.isnan(pairs[:,2]).sum())
            gaps.extend(pairs[:,2])
            known.add(s)
            count+=1
        if scores:
            daily[-1]=np.mean(scores,axis=0)
            halves[int(day>='2023-07')].append(daily[-1][0])
    check()
    a=np.array(daily)
    n=len(a)
    bounds=np.nanmean(a,axis=0)
    active=int(np.isfinite(a[:,0]).sum())
    half=[float(np.mean(h)) for h in halves]
    idx=((np.random.default_rng(925).integers(n,size=(5000,(n+19)//20,1))+np.arange(20))%n).reshape(5000,-1)[:,:n]
    boot=np.nanmean(a[idx,0],axis=1)
    assert np.isfinite(boot).all()
    p=(1+int((boot>=2*bounds[0]).sum()))/5001
    gap=float(np.nanmean(gaps))
    check()
    return dict(events=count,issuers=len(known),active=active,missing_pairs=missing,
                bounds=bounds.tolist(),halves=half,p=p,observed_pair_gap=gap,
                passed=bool(active>=100 and len(known)>=200 and bounds[0]>=.04 and min(half)>0 and gap>0 and p<=.05))


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_payment_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
