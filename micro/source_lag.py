"""Directional market lag transfer. No use of the contemporaneous target week."""
import csv
import numpy as np
import source_impact as base
from source_intake import HERE,digest
from impact_replication import SPY

PLAN="""Viewed 2022 and 2023 separately. Pinned stock panel grid every five
sessions from Jan 3, 20:00 ET. Require 252 continuous bars, existing liquidity
filters, no known structural break across 250 sessions and >=16 peers.
Fit 45 weekly raw close returns on constant plus same-week and four lagged
SPY returns, last training week ends t-5. Predict relative catch-up using
first lag slope times latest five-session SPY return. Positive rank expected.
Within sector remove ranked current beta (also spans beta times SPY return),
lag-explanatory R2 fraction, own 5 and 20 day returns, prior 20-day volatility
and mean dollar volume. Outcome t+1 to t+6 open total return, one day delay
stress. Bound missing ranks. >=40 dates, >=10 groups per date. Each year
lower conditional IC >=.01, halves positive, best three omitted positive,
every sector deletion and delayed IC positive, centered one-sided circular
block p x2 <=.05 (4 dates, 5000 draws seed 4041). Compare average first
lag slope and compare in-sample delay fraction to reversed-series control as
diagnostics. No trading, fresh validation and net ledger required."""

def regress(stock,market,alt):
    x=np.column_stack([np.ones(45)]+[market[4-j:49-j] for j in range(5)])
    y=stock[4:49]
    def solve(a):
        if alt:
            q,r=np.linalg.qr(a)
            return np.linalg.solve(r,q.T@y)
        return np.linalg.lstsq(a,y,rcond=None)[0]
    b=solve(x)
    total=((y-y.mean(0))**2).sum(0)
    fit=total-((y-x@b)**2).sum(0)
    simple=total-((y-x[:,:2]@solve(x[:,:2]))**2).sum(0)
    return b[1],b[2],1-simple/fit

def features(c,v,spy,alt):
    weekly=c[:,::5].T
    stock=weekly[1:]/weekly[:-1]-1
    m=spy[5::5]/spy[:-5:5]-1
    b,lag,delay=regress(stock,m,alt)
    rev=regress(stock[:49][::-1],m[:49][::-1],alt)[2]
    r=c[:,1:]/c[:,:-1]-1
    cols=[b,delay,c[:,-1]/c[:,-6],c[:,-1]/c[:,-21],
          r[:,-21:-1].std(1),(c*v)[:,-21:-1].mean(1)]
    assert np.isfinite(cols).all() and np.isfinite(lag).all()
    rank=base.ranks.sr.unit_rank
    x=np.column_stack([np.ones(len(b))]+[rank(a) for a in cols if np.ptp(a)])
    score=rank(lag*m[-1]) if m[-1] else np.zeros(len(b))
    z=score-x@(np.linalg.pinv(x,rcond=1e-10)@score if alt else np.linalg.lstsq(x,score,rcond=1e-10)[0])
    return score,z/max(np.linalg.norm(z),1e-8),[lag.mean(),delay.mean(),rev.mean()]

def controls():
    rng=np.random.default_rng(4041)
    m=rng.normal(size=50)
    x=rng.normal(size=(50,100))*.2
    y=x+np.roll(m,1)[:,None]
    for alt in (False,True):
        assert abs(regress(x,m,alt)[1].mean())<.03
        assert abs(regress(y,m,alt)[1].mean()-1)<.03
    b=regress(y,m,False)
    y[-1]=100
    m[-1]=-100
    np.testing.assert_allclose(b,regress(y,m,True),atol=1e-9)
    return 'null, planted lag, training cutoff and QR passed'

def summarize(cells):
    obs=np.array([np.mean(list(row.values()),axis=0) for row in cells])
    raw,z,upper,late,lag,delay,reverse=obs.T
    n=len(z)
    assert n>=40
    worst=min(np.mean([np.mean([v[1] for g,v in row.items() if g!=omit]) for row in cells])
              for omit in set.union(*(set(row) for row in cells)))
    halves=[float(a.mean()) for a in np.array_split(z,2)]
    trim=float(np.sort(z)[:-3].mean())
    ix=(np.random.default_rng(4041).integers(n,size=(5000,(n+3)//4,1))+np.arange(4))%n
    p=min(1.,2*(1+int((z[ix.reshape(5000,-1)[:,:n]].mean(1)>=2*z.mean()).sum()))/5001)
    return dict(n=n,gain=float(z.mean()),upper=float(upper.mean()),raw=float(raw.mean()),
                halves=halves,worst=float(worst),trim=trim,late=float(late.mean()),adjusted_p=p,
                lag=float(lag.mean()),delay=float(delay.mean()),reverse=float(reverse.mean()),
                passed=bool(z.mean()>=.01 and min(*halves,worst,trim,late.mean())>0 and p<=.05))

def year_report(data,year,spy,alt,check):
    days,bars,eligible,cash,actions=data
    assert days[-1]<'2024'
    cells=[]
    total=missing=0
    for i in range(days.index(year+'-01-03'),len(days)-7,5):
        check()
        window=days[i-250:i+1]
        assert len(window)==251
        market=np.array([spy[d] for d in window])
        row={}
        for g,universe in eligible[days[i]].items():
            names=[s for s in universe if not any(window[0]<t<=days[i] and posted<=days[i]
                    for t,posted,_ in actions.get(s,()))]
            if len(names)<16:
                continue
            c,v=np.array([[(bars[s][t]['c'],bars[s][t]['v']) for t in window] for s in names]).transpose(2,0,1)
            score,z,diagnostics=features(c,v,market,alt)
            y,late=[np.array([base.ranks.sr.outcome(s,days[i+h],days[i+h+5],bars,cash,actions)[0] for s in names],float)
                    for h in (1,2)]
            total+=len(names)
            missing+=int(np.isnan(y).sum())
            row[g]=[base.ranks.bounded(score,y)[0],*base.ranks.bounded(z,y),
                    base.ranks.bounded(z,late)[0],*diagnostics]
        assert len(row)>=10
        cells.append(row)
    return dict(summarize(cells),total=total,missing=missing)

def run(alt,check):
    path=HERE.parent/'research/replication_first/p118_execution_inputs/SPY_1993_2023.csv'
    assert digest(path.read_bytes())==SPY
    with path.open() as stream:
        spy={r['date']:float(r['close']) for r in csv.DictReader(stream)}
    out={}
    for year,load in [('2022',base.range_2022_panel.load),('2023',base.stock_q4.extension)]:
        data,_=load(check)
        out[year]=year_report(data,year,spy,alt,check)
        del data
    return out
