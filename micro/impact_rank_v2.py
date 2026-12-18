"""Prior-only intraday transfer. No fitted future slopes."""
import numpy as np
import json
import sys
import impact_timing as t
from source_intake import HERE,digest
from stock_revisit import bounded
from stock_reversal import unit_rank

PLAN="""Exploratory one-day cross-sectional transfer. Freeze before scoring.
Same pinned panel formation rules on every fifth session from Jan 3 each
year to six sessions before year end. At 20:00 ET exclude known structural
actions in 21 preceding sessions. No month-end filter. All sectors >=16 names.
Score = minus sign of stock minus SPY daily raw return times log ratio of
dollar volume to its previous 20-day average. Positive means high volume
relative loser or low volume relative winner. Control sign, raw return,
magnitude of excess return, sign times squared excess, dollar volume ratio,
past dollar volume, risk, momentum, 5-day return and count surprise via
sector-date ranks. Primary lower conditional rank correlation vs tomorrow
open-to-close. Delay one session. Bound missing ranks. Require >=40 dates
and >=10 groups/date. Each year >=.01 mean, halves positive, worst sector
deletion and three best date deletion positive, positive delayed response,
one-sided centered circular block p x2 <=.05, 5000 draws seed 3044 length 4.
Report marginal IC separately. No trading. Viewed data and local correction.
V1 aborted before summary on zero residual. If the predictor is spanned by
controls, assign zero incremental contribution and retain the cell weight.
No economic or sample threshold changed."""
REG=HERE/'impact_rank_v2_registration.json'
OUT=HERE/'impact_rank_v2_result.json'

def spec():
    return dict(plan=PLAN,parent=digest(t.spec()),sign=digest(json.loads((HERE/'impact_sign_result.json').read_text())),
                code={f:digest((HERE/f).read_bytes().replace(b'\r\n',b'\n')) for f in
                      ('impact_rank_v2.py','stock_revisit.py','stock_reversal.py')})

def signal(c,v,n,market):
    r=c[:,1:]/c[:,:-1]-1
    excess=r[:,-1]-market
    sign=np.sign(excess)
    dv=c*v
    adv=dv[:,-21:-1].mean(1)
    shock=np.log(dv[:,-1]/adv)
    controls=[sign,r[:,-1],abs(excess),sign*excess**2,shock,adv,r[:,:-1].std(1),
              c[:,-1]/c[:,-21],c[:,-1]/c[:,-6],n[:,-1]/n[:,-21:-1].mean(1)]
    s=unit_rank(-sign*shock)
    a=np.column_stack([np.ones(len(s))]+[unit_rank(x) for x in controls if np.ptp(x)])
    z=s-a@np.linalg.lstsq(a,s,rcond=1e-10)[0]
    ref=s-a@np.linalg.pinv(a,rcond=1e-10)@s
    np.testing.assert_allclose(z,ref,atol=1e-8)
    if np.linalg.norm(z)<=1e-7:
        return s,np.zeros_like(s)
    return s,z/np.linalg.norm(z)

def controls():
    rng=np.random.default_rng(3044)
    rows=[]
    for _ in range(100):
        c,v,n=np.exp(rng.normal(size=(3,80,22)))
        s,z=signal(c,v,n,0)
        assert bounded(z,z)[0]>.65
        assert not signal(c,v,n,-2)[1].any()
        rows.append(bounded(z,rng.normal(size=80))[0])
    assert abs(np.mean(rows))<.04

def year_report(year,data,spy,check):
    days,bars,eligible,_,actions=data
    start=days.index(year+'-01-03')
    assert days[-1]<'2024'
    cells=[]
    total=unknown=spanned=0
    for i in range(start,len(days)-6,5):
        check()
        day=days[i]
        market=spy[day]/spy[days[i-1]]-1
        group={}
        for g,names in eligible[day].items():
            names=[s for s in names if not any(days[i-21]<d<=day and p<=day for d,p,_ in actions.get(s,()))]
            if len(names)<16:
                continue
            x=np.array([[(bars[s][d]['c'],bars[s][d]['v'],bars[s][d]['n']) for d in days[i-21:i+1]] for s in names])
            assert x.min()>0 and np.isfinite(x).all()
            score,z=signal(*x.transpose(2,0,1),market)
            spanned+=int(not z.any())
            def target(s,d):
                b=bars[s].get(d)
                if not b or not b['o'] or not b['c'] or any(t==d for t,_,_ in actions.get(s,())):
                    return np.nan
                return b['c']/b['o']-1
            y,late=[np.array([target(s,d) for s in names]) for d in days[i+1:i+3]]
            total+=len(names)
            unknown+=int(np.isnan(y).sum())
            group[g]=[bounded(score,y)[0],*bounded(z,y),bounded(z,late)[0]]
        assert len(group)>=10
        cells.append(group)
    a=np.array([np.mean(list(g.values()),0) for g in cells])
    marginal,lo,hi,delay=a.T
    n=len(lo)
    assert n>=40
    omissions=[np.mean([np.mean([row[1] for k,row in g.items() if k!=name]) for g in cells])
               for name in sorted(set.union(*(set(g) for g in cells)))]
    ix=(np.random.default_rng(3044).integers(n,size=(5000,(n+3)//4,1))+np.arange(4))%n
    p=min(1.,2*(1+int((lo[ix.reshape(5000,-1)[:,:n]].mean(1)>=2*lo.mean()).sum()))/5001)
    halves=[float(v.mean()) for v in np.array_split(lo,2)]
    trim=float(np.sort(lo)[:-3].mean())
    return dict(n=n,spanned=spanned,total=total,unknown=unknown,marginal=float(marginal.mean()),lower=float(lo.mean()),
                upper=float(hi.mean()),delay=float(delay.mean()),halves=halves,trim=trim,
                omit_sector=float(min(omissions)),adjusted_p=p,
                passed=bool(lo.mean()>=.01 and min(*halves,trim,min(omissions),delay.mean())>0 and p<=.05))

def run():
    check=t.old.translation.idle_check()
    check()
    assert spec()==json.loads(REG.read_text())
    path=HERE.parent/'research/replication_first/p118_execution_inputs/SPY_1993_2023.csv'
    assert digest(path.read_bytes())==t.old.SPY
    with path.open() as stream:
        spy={r['date']:float(r['close']) for r in t.csv.DictReader(stream)}
    result=dict(registration=digest(spec()),promotion=False)
    for y,load in [('2022',t.old.panels.range_2022_panel.load),('2023',t.old.panels.stock_q4.extension)]:
        data,_=load(check)
        result[y]=year_report(y,data,spy,check)
        del data
        print(y,result[y])
    check()
    if OUT.exists():
        assert json.loads(OUT.read_text())==result
    else:
        with OUT.open('x') as file:
            file.write(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    controls()
    if sys.argv[1]=='register':
        with REG.open('x') as file:
            file.write(json.dumps(spec(),indent=2)+'\n')
    elif sys.argv[1]=='run':
        run()
