"""Transaction counts on the existing matched payer and nonpayer dates."""
import json
import math
from collections import defaultdict
import numpy as np
import dividend_payment as study
tr=study.tr


def measure(days,i,s,bars,structural):
    if any(days[i]<d<=days[i+5] for d,_,_ in structural.get(s,())):
        return None
    counts=[bars[s].get(day,{}).get('n') for day in days[i-24:i+6]]
    if len(counts)!=30 or any(n is None or not math.isfinite(n) or n<=0 for n in counts):
        return None
    after=math.log(4*sum(counts[25:])/sum(counts[5:25]))
    before=math.log(4*sum(counts[20:25])/sum(counts[:20]))
    return np.array([after,after-before])


def controls():
    days=list(range(31))
    bars={'a':{d:{'n':10} for d in days}}
    def value():
        return measure(days,24,'a',bars,{})
    np.testing.assert_array_equal(value(),[0,0])
    for d in range(25,30):
        bars['a'][d]['n']=20
    bars['a'][30]['n']=10000
    np.testing.assert_allclose(value(),[math.log(2)]*2)
    assert measure(days,24,'a',bars,{'a':[(29,30,'split')]}) is None
    del bars['a'][25]
    assert value() is None


def run(check,trace=None):
    check()
    controls()
    events=defaultdict(list)
    calendar=[]
    gaps=[]
    def observe(days,i,s,matches,bars,structural):
        if not calendar:
            calendar.extend(d for d in days[:-6] if d>='2023')
        def read(name):
            return measure(days,i,name,bars,structural)
        a=read(s)
        scores=[]
        for peer in matches:
            b=read(peer)
            if trace is not None:
                trace(days[i],s,peer,None if a is None or b is None else a[0]-b[0])
            if a is None or b is None:
                scores.append([[-1.,-1.],[1.,1.]])
            else:
                gaps.append(a-b)
                scores.append([np.sign(a-b)]*2)
        events[days[i]].append(np.mean(scores,axis=0))
    ref=study.run(check,observe)
    assert ref==json.loads((tr.HERE/'dividend_payment_result.json').read_bytes())
    n=len(calendar)
    daily=np.full((n,2,2),np.nan)
    for j,d in enumerate(calendar):
        if d in events:
            daily[j]=np.mean(events[d],axis=0)
    assert len(events)==ref['active'] and sum(map(len,events.values()))==ref['events']
    idx=((np.random.default_rng(926).integers(n,size=(5000,(n+19)//20,1))+np.arange(20))%n).reshape(5000,-1)[:,:n]
    cuts=np.array([d<'2023-07' for d in calendar])
    report=dict(active=len(events),issuers=ref['issuers'],missing_pairs=3*ref['events']-len(gaps))
    passed=len(events)>=100 and ref['issuers']>=200
    for k,name in enumerate(('raw','acceleration')):
        check()
        bounds=np.nanmean(daily[:,:,k],axis=0)
        d=daily[:,0,k]
        halves=[float(np.nanmean(d[m])) for m in (cuts,~cuts)]
        boot=np.nanmean(d[idx],axis=1)
        assert np.isfinite(boot).all()
        p=min(1.,2*(1+int((boot>=2*bounds[0]).sum()))/5001)
        gap=float(np.mean(gaps,axis=0)[k])
        report[name]=dict(bounds=bounds.tolist(),halves=halves,adjusted_p=p,log_gap=gap)
        passed=passed and bounds[0]>=.04 and min(halves)>0 and p<=.05 and gap>=math.log(1.02)
    check()
    return dict(report,passed=bool(passed))


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_activity_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
