"""SPY transfer of the conditional calendar flag in four historical periods."""
import csv
import json
import math
from datetime import date
import numpy as np
import calendar_joint as joint
import month_history as mh
tr=mh.tr
cv=joint.cv


def records(days,c,v):
    rows=[]
    skipped=0
    for j,day in enumerate(days):
        if not '1999'<=day<'2019':
            continue
        d=cv.shift(date.fromisoformat(days[j-1]),1)
        assert str(np.busday_offset(days[j-1],1))==d.isoformat()
        if d.isoformat()!=day:
            skipped+=1
            continue
        assert j>=25 and min(v[j-25:j+1])>0
        flags=joint.audit.flags(d)
        assert all(flags[k]==cv.indicator(d,k) for k in cv.RULES)
        x=[1,*[int(d.weekday()==a) for a in range(1,5)],abs(c[j-1]/c[j-2]-1),
           math.log(v[j-1]/v[j-21:j-1].mean()),math.log(v[j-5:j].mean()/v[j-25:j-5].mean()),
           *[int(flags[k]) for k in cv.RULES]]
        y=math.log(v[j]/v[j-20:j].mean())
        if len(rows)%50==0:
            assert abs(y-math.log(20*v[j]/math.fsum(v[j-20:j])))<1e-12
            matrix=cv.design(np.tile(c[j-25:j,None],(1,9)),np.tile(v[j-25:j,None],(1,9)),24,d,'third')
            np.testing.assert_allclose(x[:8]+[x[-1]],matrix[0,[0,*range(9,17)]],atol=1e-12)
        rows.append((j,d.year,x,y))
    return rows,skipped


def run(check):
    check()
    days,_,cash=mh.inputs()
    with open('research/replication_first/p118_execution_inputs/SPY_1993_2023.csv') as f:
        source=list(csv.DictReader(f))
    assert [r['date'] for r in source]==days
    c,v=np.array([[r['close'],r['volume']] for r in source],float).T
    rows,skipped=records(days,c,v)
    rng=np.random.default_rng(933)
    periods={}
    scores=[]
    null=np.zeros(5000)
    for year in (1999,2004,2009,2014):
        check()
        j,yr,x,y=map(np.asarray,zip(*(r for r in rows if year<=r[1]<year+5)))
        ix=yr<year+2
        a,b=x[ix],x[~ix]
        u,w=y[ix],y[~ix]
        assert max(j[ix])<min(j[~ix]) and days[max(j)]<'2019'
        coef=cv.solve(a,u)
        short=a[:,:-1]
        flag=a[:,[-1]]
        np.testing.assert_allclose(joint.slopes(short,flag,u),coef[-1:],atol=1e-10)
        for k in (0.,.2):
            assert abs(cv.solve(a,a[:,5]+k*a[:,-1])[-1]-k)<1e-10
        base=b[:,:-1]@cv.solve(short,u)-w
        full=b@coef-w
        e=b[:,-1]>0
        ex=cash[j[~ix]]>0
        diff=base**2-full**2
        n=len(diff)
        idx=((rng.integers(n,size=(5000,(n+19)//20,1))+np.arange(20))%n).reshape(5000,-1)[:,:n]
        null+=(diff-diff.mean())[idx].sum(1)
        periods[str(year+2)]=dict(n=n,events=int(e.sum()),ex_events=int((ex&e).sum()),
            slope=float(coef[-1]),gain=float(diff.sum()/(base@base)))
        scores.append((base,full,e,ex))
    base,full,e,ex=map(np.concatenate,zip(*scores))
    diff=base**2-full**2
    def gain(m):
        return float(diff[m].sum()/(base[m]@base[m]))
    g=gain(slice(None))
    mae=float(1-abs(full).sum()/abs(base).sum())
    p=(1+int((null>=diff.sum()).sum()))/5001
    check()
    return dict(periods=periods,holidays=skipped,gain=g,mae=mae,p=p,event_gain=gain(e),
                excluding_ex=gain(~ex),events_excluding_ex=gain(e&~ex),
                passed=bool(g>=.005 and mae>0 and gain(e)>0 and p<=.025 and
                    all(min(r['slope'],r['gain'])>0 for r in periods.values())))


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'spy_calendar_transfer_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
