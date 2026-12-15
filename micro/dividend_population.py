"""Unmatched stock-date volume test. No broker connection."""
import json
import math
import numpy as np
import dividend_forecast as forecast
from dividend_volume import transfer,tr
payment=transfer.act.study


def build(year,check):
    if year=='2022':
        days,bars,eligible,structural,roster,events=transfer.population(check)
    else:
        days,bars,eligible,_,structural,roster,events=payment.population(check)
    slots=[d for d in days[:-6] if d.startswith(year)]
    flags=set()
    for (kind,_),r in events.items():
        if kind!='cash_dividends' or r['special'] or r['foreign'] or float(r['rate'])<=0:
            continue
        s,p,d=r['symbol'],r['payable_date'],r['process_date']
        if s not in roster or not p or not r['ex_date']<p:
            continue
        j=payment.signal(days,p,d)
        if j is not None and days[j] in slots:
            assert days[j-1]<=max(p,d)<days[j]
            flags.add((j,s))
    for i,s,peers in payment.matched(days,bars,eligible,roster,events,check):
        assert (i,s) in flags and all((i,u) not in flags for u in peers)
    counts=np.zeros((2,3),int)
    x,y,dates=[],[],[]
    for i,d in enumerate(days[:-6]):
        if d not in slots:
            continue
        if i%6==0:
            check()
        names=[s for group in eligible[d].values() for s in group]
        assert len(names)==len(set(names)) and days[i+5][:4]==year
        for s in names:
            flag=int((i,s) in flags)
            b=bars[s]
            past=days[i-24:i+1]
            if not all(b[t].get('n',0)>0 for t in past):
                counts[flag,0]+=1
                continue
            future=[b.get(t,{}).get('v',0) for t in days[i+1:i+6]]
            if not all(math.isfinite(v) and v>0 for v in future) or any(
                    d<t<=days[i+5] for t,_,_ in structural.get(s,())):
                counts[flag,1]+=1
                continue
            feat=forecast.features(days,i,b)
            label=math.log(4*sum(future)/sum(b[t]['v'] for t in past[-20:]))
            if len(x)%1000==0:
                assert forecast.features(days[:i+1],i,{t:b[t] for t in past})==feat
                assert abs(label-(math.log(np.mean(future))-feat[3]))<1e-10
            counts[flag,2]+=1
            x.append(feat+[flag])
            y.append(label)
            dates.append(d)
    report={k:dict(input_missing=int(a),outcome_missing=int(b),observed=int(c),coverage=float(c/(a+b+c)))
            for k,(a,b,c) in zip(('other','payment'),counts)}
    return np.asarray(x),np.asarray(y),np.array(dates),slots,report


def run(check):
    check()
    previous=forecast.run(check)
    assert previous==json.loads((tr.HERE/'dividend_forecast_result.json').read_bytes())
    x,y,train,_,a=build('2022',check)
    z,target,dates,slots,b=build('2023',check)
    assert max(train.tolist())<min(dates.tolist())
    for effect in (0.,-.03):
        assert abs(forecast.fit(x,x[:,1]+effect*x[:,-1])[-1]-effect)<1e-10
    result=forecast.evaluate(check,x,y,z,target,dates,slots)
    del result['training_pairs'],result['test_pairs']
    result['other']=result.pop('peer')
    result['passed'] &= all(row['coverage']>=.99 for group in (a,b) for row in group.values())
    return dict(training=a,test=b,forecast=result)


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_population_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
