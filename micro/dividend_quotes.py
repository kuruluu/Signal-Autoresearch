"""Pre-registered difference of quoted half-spread changes, offline only."""
from collections import Counter,defaultdict
from datetime import datetime,timezone
import json
import math
import numpy as np
import dividend_quote_source as src
import translation as tr


def change(values):
    if any(v is None for v in values):
        return None
    earlier,later,before,after=values
    result=(later-earlier)-(after-before)
    assert abs(result-math.fsum([later,before,-earlier,-after]))<1e-10
    return result


def audit(quotes,check):
    for j,(day,rows) in enumerate(quotes.items()):
        if j%30==0:
            check()
        raw=json.loads((src.ROOT/(day+'.json')).read_bytes())
        end=datetime.fromisoformat(day+'T09:35:00').replace(tzinfo=src.q.ZONE).astimezone(timezone.utc)
        for symbol,(state,obs) in rows.items():
            if state!='ok':
                assert obs is None
                continue
            r=raw['block'][symbol]['last'][0]
            stamp=r['t']
            sec=datetime.fromisoformat(stamp[:19]+'+00:00')
            ns=int(stamp[:-1].partition('.')[2].ljust(9,'0'))
            age=int((end-sec).total_seconds())*10**9-ns
            assert age==obs['age_ns'] and 0<age<=5*10**9
            mid=(r['ap']+r['bp'])/2
            assert abs((r['ap']-mid)/mid*1e4-obs['cost'])<1e-9


def run(check):
    check()
    assert change([1,2,3,4])==0 and change([2,5,3,4])==2
    assert change([1,2,None,4]) is None
    p,quotes,digest=src.collect()
    audit(quotes,check)
    reasons=defaultdict(Counter)
    by_day=defaultdict(list)
    dates=Counter()
    for day,prior,after,s,peer in p['pairs']:
        assert '2023'<=prior<day<after<'2024' and s!=peer
        dates[day]+=1
        vals=[]
        for name,sym in [('payer',s),('peer',peer)]:
            for clock,t in [('prior',prior),('after',after)]:
                state,obs=quotes[t][sym]
                reasons[name+'_'+clock][state]+=1
                vals.append(obs['cost'] if obs is not None else None)
        delta=change(vals)
        if delta is not None:
            by_day[day].append(delta)
    slots=p['slots']
    assert sorted(set(slots))==slots and set(dates)<=set(slots)
    a=np.array([math.fsum(by_day[d])/len(by_day[d]) if d in by_day else np.nan for d in slots])
    valid=np.sort(a[np.isfinite(a)])
    n=len(slots)
    idx=((np.random.default_rng(934).integers(n,size=(5000,(n+19)//20,1))+np.arange(20))%n).reshape(5000,-1)[:,:n]
    mean=float(valid.mean())
    boot=np.nanmean(a[idx],axis=1)
    assert np.isfinite(boot).all()
    pval=(1+int(np.sum(boot>=2*mean)))/5001
    h=np.array([d<'2023-07' for d in slots])
    halves=[float(np.nanmean(a[mask])) for mask in (h,~h)]
    k=len(valid)//20
    complete=sum(map(len,by_day.values()))
    coverage=complete/len(p['pairs'])
    check()
    return dict(digest=digest,events=len(p['pairs']),complete=complete,coverage=coverage,
                dates=len(valid),reasons={k:dict(v) for k,v in reasons.items()},mean_bp=mean,
                median_bp=float(np.median(valid)),trimmed_bp=float(valid[k:len(valid)-k].mean()),
                halves=halves,p=pval,passed=coverage>=.8 and len(valid)>=100 and mean>=.05 and min(halves)>0 and pval<=.025)


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_quotes_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
