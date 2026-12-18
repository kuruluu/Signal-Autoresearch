"""Paper mechanism only. Never call the declined strategy or use its forward labels."""
import csv
import json
import sqlite3
import sys
import numpy as np
import translation
import source_impact as panels
from source_intake import HERE,digest

PLAN="""w03 independent equation 1 approximation. Fixed eligible roster each month
from first grid decision that month, 2022 and 2023 separately. Daily within-month
raw close returns with SPY raw return substituted for CRSP. Require full monthly
bars and 15+ pairs, first close $5-$1000, no known structural action in month
as of month end. Next excess return on constant, raw return, signed millions of
dollars using excess-return sign. Primary diagnostic negative equal-weight mean
slope in each year and both halves, worst month deletion negative. Circular
3-month centered bootstrap, 5000 draws seed 303, one-sided p x2 <=.05 per year.
Small viewed sample. No strategy, no five-day predictions. No gate relaxation."""
PATH=HERE/'impact_registration.json'
SPY='d4284f173a1c43960b8e7ab8109a529e5ce113e015baa454548247b6018c4174'

def spec():
    return dict(plan=PLAN,spy=SPY,wave=digest(json.loads((HERE/'source_wave03.json').read_text())),
                code={k:digest((HERE/k).read_bytes().replace(b'\r\n',b'\n')) for k in
                      ('impact_replication.py','stock_q4.py','stock_reversal.py','range_2022_panel.py','range_2022_source.py')})

def slopes(r,flow,y):
    X=np.column_stack([np.ones(len(r)),r,flow])
    if np.linalg.matrix_rank(X)<3:
        return None
    coef=np.linalg.lstsq(X,y,rcond=None)[0][-1]
    u=flow-flow.mean()
    v=r-r.mean()
    z=u-v*(u@v)/(v@v)
    np.testing.assert_allclose(coef,z@(y-y.mean())/(z@z),atol=1e-10,rtol=1e-7)
    return float(coef)

def run():
    check=translation.idle_check()
    check()
    assert spec()==json.loads(PATH.read_text())
    rng=np.random.default_rng(33)
    r,f=rng.normal(size=(2,50))
    assert abs(slopes(r,f,r-.002*f)+.002)<1e-9 and abs(slopes(r,f,r))<1e-9
    path=HERE.parent/'research/replication_first/p118_execution_inputs/SPY_1993_2023.csv'
    assert digest(path.read_bytes())==SPY
    with path.open() as file:
        spy={x['date']:float(x['close']) for x in csv.DictReader(file)}
    assert max(spy)<'2024'
    report={}
    for year,load in [('2022',panels.range_2022_panel.load),('2023',panels.stock_q4.extension)]:
        (days,bars,eligible,_,actions),_=load(check)
        months=[]
        for m in range(1,13):
            check()
            prefix=year+'-%02d'%m
            dates=[d for d in days if d.startswith(prefix)]
            group=eligible[min(d for d in eligible if d.startswith(prefix))]
            dates=[days[days.index(dates[0])-1]]+dates
            assert dates[0]<dates[1] and dates[-1]<'2024'
            market=np.array([spy[d] for d in dates])
            rm=np.diff(market)/market[:-1]
            values=[]
            for s in sum((list(g) for g in group.values()),[]):
                if any(d not in bars[s] for d in dates) or any(dates[0]<d<=dates[-1] and p<=dates[-1] for d,p,_ in actions.get(s,())):
                    continue
                c,v=np.array([(bars[s][d]['c'],bars[s][d]['v']) for d in dates]).T
                if not 5<=c[1]<=1000:
                    continue
                r=np.diff(c)/c[:-1]
                assert len(r)>15
                signed=np.sign(r-rm)*c[1:]*v[1:]/1e6
                g=slopes(r[:-1],signed[:-1],(r-rm)[1:])
                if g is not None:
                    values.append(g)
            months.append([len(values),float(np.mean(values)),float(np.median(values))])
        a=np.array(months)[:,1]
        assert np.isfinite(a).all()
        ix=(np.random.default_rng(303).integers(12,size=(5000,4,1))+np.arange(3))%12
        p=min(1.,2*(1+int((a[ix].mean((1,2))<=2*a.mean()).sum()))/5001)
        worst=float(((a.sum()-a)/11).max())
        halves=[float(x.mean()) for x in np.split(a,2)]
        report[year]=dict(months=months,mean=float(a.mean()),negative=int((a<0).sum()),halves=halves,
                          worst=worst,adjusted_p=p,passed=bool(max(worst,*halves)<0 and p<=.05))
        del bars
    check()
    return dict(registration=digest(spec()),years=report,promotion=False)

if __name__=='__main__':
    if sys.argv[1]=='register':
        if not PATH.exists():
            with PATH.open('x') as file:
                file.write(json.dumps(spec(),indent=2)+'\n')
        assert json.loads(PATH.read_text())==spec()
    elif sys.argv[1]=='run':
        result=run()
        p=HERE/'impact_replication_result.json'
        if p.exists():
            assert json.loads(p.read_text())==result
        else:
            p.write_text(json.dumps(result,indent=2)+'\n')
        for y,v in result['years'].items():
            print(y,{k:x for k,x in v.items() if k!='months'})
