"""Nested signed-flow identification diagnostic on the frozen timing cells."""
import json
import sys
import numpy as np
import impact_timing as t
from source_intake import HERE,digest

PLAN="""Same retrospective timing sample. Test if volume adds explanatory
content beyond sign of SPY-relative return. Add sign alone to the original
raw return and intercept. Compare nested signed volume coefficient on
open-to-close excess return. Keep stock-months where identified. Require
>=95% retained each year, mean, both halves and worst month deletion negative,
one-sided circular three-month centered block p x2 <=.05 per year, 5000
draws seed 3043. Raw return-control replication and incremental sign-only
slope are diagnostics. No ex post sign changes, no return forecast."""
PATH=HERE/'impact_sign_registration.json'
OUT=HERE/'impact_sign_result.json'

def spec():
    return dict(plan=PLAN,base=digest(t.spec()),timing=digest(json.loads(t.OUT.read_text())),
                code=digest((HERE/'impact_sign.py').read_bytes().replace(b'\r\n',b'\n')))

def nested(r,f,y):
    x=np.column_stack([np.ones(len(r)),r,np.sign(f)])
    a=np.column_stack([x,f])
    if np.linalg.matrix_rank(a)<4:
        return None
    coef=np.linalg.lstsq(a,y,rcond=None)[0]
    q,_=np.linalg.qr(x)
    z=f-q@(q.T@f)
    np.testing.assert_allclose(z@y/(z@z),coef[-1],atol=1e-10,rtol=1e-7)
    return [float(coef[-1]),float(np.linalg.lstsq(x,y,rcond=None)[0][-1])]

def controls():
    rng=np.random.default_rng(3043)
    r,f=rng.normal(size=(2,100))
    y=.1*r-.03*np.sign(f)
    assert abs(nested(r,f,y)[0])<1e-10
    assert abs(nested(r,f,y-.002*f)[0]+.002)<1e-10
    assert nested(r,np.sign(f),y) is None

def run():
    assert json.loads(PATH.read_text())==spec()
    assert json.loads(t.REG.read_text())==t.spec()
    report=dict(registration=digest(spec()),promotion=False)
    def analyze(data,year,spy,baseline,check):
        days,bars,eligible,cash,actions=data
        # Identify full-month calls independently by date and stock.
        months=[]
        for m in range(1,13):
            check()
            prefix=year+'-%02d'%m
            dates=[d for d in days if d.startswith(prefix)]
            group=eligible[min(d for d in eligible if d.startswith(prefix))]
            dates=[days[days.index(dates[0])-1]]+dates
            spy_c,spy_o=np.array([spy[d] for d in dates]).T
            market=np.diff(spy_c)/spy_c[:-1]
            raw_values=[]
            vals=[]
            for s in sum((list(g) for g in group.values()),[]):
                if any(d not in bars[s] for d in dates) or any(dates[0]<d<=dates[-1] and p<=dates[-1] for d,p,_ in actions.get(s,())):
                    continue
                c,o,v=np.array([(bars[s][d]['c'],bars[s][d]['o'],bars[s][d]['v']) for d in dates]).T
                if not 5<=c[1]<=1000:
                    continue
                r=np.diff(c)/c[:-1]
                f=np.sign(r[:-1]-market[:-1])*c[1:-1]*v[1:-1]/1e6
                y=c[2:]/o[2:]-spy_c[2:]/spy_o[2:]
                b=t.old.slopes(r[:-1],f,y)
                if b is None:
                    continue
                raw_values.append(b)
                pair=nested(r[:-1],f,y)
                if pair is not None:
                    vals.append(pair)
            assert len(raw_values)==baseline[m-1][0]
            np.testing.assert_allclose(np.mean(raw_values),json.loads(t.OUT.read_text())[year]['months'][m-1][-1],atol=1e-12)
            months.append([len(vals),len(raw_values),*map(float,np.mean(vals,0))])
        a=np.array(months)
        v=a[:,2]
        ix=(np.random.default_rng(3043).integers(12,size=(5000,4,1))+np.arange(3))%12
        p=min(1.,2*(1+int((v[ix].mean((1,2))<=2*v.mean()).sum()))/5001)
        halves=[float(x.mean()) for x in np.split(v,2)]
        worst=float(((v.sum()-v)/11).max())
        coverage=float(a[:,0].sum()/a[:,1].sum())
        result=dict(months=months,coverage=coverage,mean=float(v.mean()),sign_only=float(a[:,3].mean()),
                    halves=halves,negative=int((v<0).sum()),omit_month=worst,adjusted_p=p,
                    passed=bool(max(*halves,worst)<0 and p<=.05 and coverage>=.95))
        report[year]=result
        print(year,{k:v for k,v in result.items() if k!='months'})
    check=t.old.translation.idle_check()
    check()
    path=HERE.parent/'research/replication_first/p118_execution_inputs/SPY_1993_2023.csv'
    assert digest(path.read_bytes())==t.old.SPY
    with path.open() as stream:
        spy={r['date']:(float(r['close']),float(r['open'])) for r in t.csv.DictReader(stream)}
    prev=json.loads((HERE/'impact_replication_result.json').read_text())
    for year,load in [('2022',t.old.panels.range_2022_panel.load),('2023',t.old.panels.stock_q4.extension)]:
        data,_=load(check)
        analyze(data,year,spy,prev['years'][year]['months'],check)
        del data
    check()
    if OUT.exists():
        assert json.loads(OUT.read_text())==report
    else:
        with OUT.open('x') as file:
            file.write(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    controls()
    if sys.argv[1]=='register':
        with PATH.open('x') as file:
            file.write(json.dumps(spec(),indent=2)+'\n')
    elif sys.argv[1]=='run':
        run()
