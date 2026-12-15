"""Retrospective shift of the fixed dividend activity matcher to 2022."""
import json
import math
from collections import defaultdict
import numpy as np
import dividend_activity as act
import range_2022_panel as rp
tr=act.tr


def population(check):
    (days,bars,_,_,structural),_=rp.load(check)
    roster,dates,_,events,pin=rp.src.load(check)
    assert days==dates and pin==rp.PIN and days[-1]=='2022-12-30'
    eligible={}
    for i in range(252,len(days)-6):
        if i%15==0:
            check()
        g=defaultdict(list)
        for s,sector in roster.items():
            b=bars[s]
            if all(t in b for t in days[i-251:i+1]) and b[days[i]]['c']>=5 and sum(
                    b[t]['c']*b[t]['v'] for t in days[i-20:i])>=20e6:
                g[sector].append(s)
        eligible[days[i]]={k:v for k,v in g.items() if len(v)>=5}
    return days,bars,eligible,structural,roster,events


def run(check,trace=None):
    check()
    prior=act.run(check,trace)
    assert prior==json.loads((tr.HERE/'dividend_activity_result.json').read_bytes())
    days,bars,eligible,structural,roster,events=population(check)
    slots=list(eligible)
    totals=np.zeros((len(slots),2))
    events_by_day=defaultdict(list)
    names=set()
    count=0
    for i,s,peers in act.study.matched(days,bars,eligible,roster,events,check):
        a=act.measure(days,i,s,bars,structural)
        names.add(s)
        count+=1
        upper=[]
        for peer in peers:
            b=act.measure(days,i,peer,bars,structural)
            if trace is not None:
                trace(days[i],s,peer,None if a is None or b is None else a[0]-b[0])
            if a is None or b is None:
                upper.append(1.)
                continue
            gap=a[0]-b[0]
            totals[i-252]+=[gap,1]
            upper.append(np.sign(gap))
        events_by_day[i].append(np.mean(upper))
    check()
    upper=float(np.mean([np.mean(v) for v in events_by_day.values()]))
    def mean(t):
        x,n=t.sum(0)
        return float(x/n)
    n=len(slots)
    first=np.array([d<'2022-07' for d in slots])
    halves=[mean(totals[m]) for m in (first,~first)]
    avg=mean(totals)
    observed=int(totals[:,1].sum())
    idx=((np.random.default_rng(928).integers(n,size=(5000,(n+19)//20,1))+np.arange(20))%n).reshape(5000,-1)[:,:n]
    draws=totals[idx].sum(1)
    ratios=draws[:,0]/draws[:,1]
    assert np.isfinite(ratios).all()
    np.testing.assert_allclose(ratios[:10],[mean(totals[r]) for r in idx[:10]])
    p=(1+int((ratios<=2*avg).sum()))/5001
    check()
    return dict(events=count,dates=len(events_by_day),issuers=len(names),observed=observed,
                missing=3*count-observed,log_gap=avg,halves=halves,upper=upper,p=p,
                passed=bool(len(events_by_day)>=100 and len(names)>=200 and observed>=.99*3*count
                            and avg<=math.log(.99) and max(halves)<0 and upper<0 and p<=.025))


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_transfer_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
