"""Time attribution for the existing equation-1 replication. No strategy."""
import csv
import json
import sys
import numpy as np
import impact_replication as old
from source_intake import HERE,digest

PLAN="""Freeze before decomposing the viewed monthly signed-volume estimates.
Same cells and equal stock weights as impact_registration.json. Split close
return at next open with both terms scaled by prior close, subtract matching
SPY legs. Reconcile their sum to the previous estimate. Primary diagnostic
is next open-to-close divided by next open, net of SPY intraday return.
Require negative means, halves, leave-one-month and leave-one-stock means,
negative ex-cash-date sensitivity and centered 3-month circular block p x2
<=.05 per year, 5000 draws seed 3042. Retain only >=15 pairs when omitting
stock ex-date predictor or response days. No independent confirmation.
Month roster and complete-month filters remain retrospective. No fill model
or inference of trading profitability. Unobserved quotes leave bounce unresolved."""
REG=HERE/'impact_timing_registration.json'
OUT=HERE/'impact_timing_result.json'

def spec():
    return dict(plan=PLAN,base=digest(old.spec()),source=digest((HERE/'impact_timing.py').read_bytes().replace(b'\r\n',b'\n')),
                previous=digest(json.loads((HERE/'impact_replication_result.json').read_text())))

def legs(c,o):
    return np.column_stack([np.diff(c)/c[:-1],(o[1:]-c[:-1])/c[:-1],
                            (c[1:]-o[1:])/c[:-1],c[1:]/o[1:]-1])

def fit(x,f,Y):
    X=np.column_stack([np.ones(len(x)),x,f])
    if np.linalg.matrix_rank(X)<3:
        return None
    slopes=np.linalg.lstsq(X,Y,rcond=None)[0][-1]
    a=x-x.mean()
    b=f-f.mean()
    z=b-a*(a@b)/(a@a)
    np.testing.assert_allclose(slopes,(z@(Y-Y.mean(0)))/(z@z),rtol=1e-7,atol=1e-10)
    np.testing.assert_allclose(slopes[0],slopes[1]+slopes[2],atol=1e-10)
    return slopes

def controls():
    rng=np.random.default_rng(3042)
    x,f=rng.normal(size=(2,50))
    y=-.002*f+.3*x
    zero=np.zeros(50)
    for a,b in [(y,zero),(zero,y),(zero,zero)]:
        s=fit(x,f,np.column_stack([a+b,a,b,b]))
        np.testing.assert_allclose(s,[0 if a is b else -.002,-.002 if a is y else 0,
                                     -.002 if b is y else 0,-.002 if b is y else 0],atol=1e-10)
    c=np.exp(.01*x)
    o=np.exp(.01*f)
    z=legs(c,o)
    np.testing.assert_allclose(z[:,0],z[:,1]+z[:,2])
    np.testing.assert_allclose(z[:,3],(c[1:]-o[1:])/o[1:])

def analyze(data,year,spy,baseline,check):
    days,bars,eligible,cash,actions=data
    monthly=[]
    names=[]
    clean=[]
    for m in range(1,13):
        check()
        key=year+'-%02d'%m
        dates=[d for d in days if d.startswith(key)]
        group=eligible[min(d for d in eligible if d.startswith(key))]
        dates=[days[days.index(dates[0])-1]]+dates
        market=legs(*np.array([spy[d] for d in dates]).T)
        slopes={}
        filtered=[]
        for s in sum((list(g) for g in group.values()),[]):
            if any(d not in bars[s] for d in dates) or any(dates[0]<d<=dates[-1] and p<=dates[-1] for d,p,_ in actions.get(s,())):
                continue
            c,o,v=np.array([(bars[s][d]['c'],bars[s][d]['o'],bars[s][d]['v']) for d in dates]).T
            if not 5<=c[1]<=1000:
                continue
            r=legs(c,o)
            e=r-market
            flow=np.sign(e[:-1,0])*c[1:-1]*v[1:-1]/1e6
            x,y=r[:-1,0],e[1:]
            b=fit(x,flow,y)
            if b is None:
                continue
            slopes[s]=b
            ex=cash.get(s,{})
            mask=np.array([d not in ex and t not in ex for d,t in zip(dates[1:-1],dates[2:])])
            if mask.sum()>=15:
                alt=b if mask.all() else fit(x[mask],flow[mask],y[mask])
                if alt is not None:
                    filtered.append(alt[-1])
        arr=np.array(list(slopes.values()))
        assert len(slopes)==baseline[m-1][0]
        avg=arr.mean(0)
        np.testing.assert_allclose(avg[0],baseline[m-1][1],rtol=1e-8,atol=1e-12)
        monthly.append(avg)
        clean.append([len(filtered),float(np.mean(filtered))])
        names.append({k:float(v[-1]) for k,v in slopes.items()})
    a=np.array(monthly)
    intraday=a[:,-1]
    worst=max(np.mean([(sum(row.values())-row.get(s,0))/(len(row)-(s in row)) for row in names])
              for s in set.union(*(set(r) for r in names)))
    ix=(np.random.default_rng(3042).integers(12,size=(5000,4,1))+np.arange(3))%12
    p=min(1.,2*(1+int((intraday[ix].mean((1,2))<=2*intraday.mean()).sum()))/5001)
    halves=[float(x.mean()) for x in np.split(intraday,2)]
    omit=float(((intraday.sum()-intraday)/11).max())
    clean_mean=float(np.mean([v for _,v in clean]))
    avg=a.mean(0)
    return dict(months=a.tolist(),clean=clean,mean=avg.tolist(),overnight_fraction=float(avg[1]/avg[0]),
                negative=int((intraday<0).sum()),halves=halves,omit_stock=float(worst),omit_month=omit,
                no_cash_dates=clean_mean,adjusted_p=p,passed=bool(max(*halves,omit,worst,clean_mean)<0 and p<=.05))

def run():
    check=old.translation.idle_check()
    check()
    assert json.loads(REG.read_text())==spec() and json.loads(old.PATH.read_text())==old.spec()
    previous=json.loads((HERE/'impact_replication_result.json').read_text())
    path=HERE.parent/'research/replication_first/p118_execution_inputs/SPY_1993_2023.csv'
    assert digest(path.read_bytes())==old.SPY
    with path.open() as stream:
        spy={r['date']:(float(r['close']),float(r['open'])) for r in csv.DictReader(stream)}
    result=dict(registration=digest(spec()),columns=['close','overnight','intraday_prior_close_denominator','intraday_open_denominator'],promotion=False)
    for year,load in [('2022',old.panels.range_2022_panel.load),('2023',old.panels.stock_q4.extension)]:
        data,_=load(check)
        a=analyze(data,year,spy,previous['years'][year]['months'],check)
        print(year,{k:v for k,v in a.items() if k not in ('months','clean')})
        result[year]=a
        del data
    check()
    if OUT.exists():
        assert result==json.loads(OUT.read_text())
    else:
        with OUT.open('x') as stream:
            stream.write(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    controls()
    if sys.argv[1]=='register':
        if not REG.exists():
            with REG.open('x') as stream:
                stream.write(json.dumps(spec(),indent=2)+'\n')
        assert spec()==json.loads(REG.read_text())
    elif sys.argv[1]=='run':
        run()
