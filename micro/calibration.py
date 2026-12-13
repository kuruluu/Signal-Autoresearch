"""Synthetic panel calibration. Run serially while worker is stopped."""
import os
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
import json
from datetime import date,timedelta
import numpy as np
import formula as f
import panel
import diagnostics
import membership


def simulate(mode,seed,*,paths=False):
    rng=np.random.default_rng(seed)
    n=246
    t=np.arange(252,252+5*n,5)
    size=(int(t[-1])+7,9)
    noise=rng.standard_normal(size)
    c=50*np.exp(.01*noise.cumsum(0))
    v=1e6*np.exp(rng.standard_normal(size))
    inputs=dict(close=c,volume=v,dollar=c*v)
    clock=np.broadcast_to(np.arange(len(c))[:,None],size)
    def feature(k):
        return f.compute(f.expression(k),inputs,dict.fromkeys(inputs,clock))[0][t]
    x=feature("reversal" if mode!="conditional" else "liquidity")
    base=feature("momentum")
    # Correlated nuisance, same-date cross-sectional common shock and serial persistence.
    confound=.9*f.ranks(base)+.1*rng.normal(size=x.shape)
    z=f.ranks(x)*3.5
    eps=rng.normal(size=x.shape)
    eps[1:]+=.25*eps[:-1]
    y=.02*(eps+.1*confound+rng.normal(size=(n,1))+dict(null=0,weak=.06,conditional=.22)[mode]*z)
    # Independent opening path with the planted five-session total returns.
    knots=np.vstack([np.full(9,50.),50*(1+y).cumprod(0)])
    o=knots[np.searchsorted(t+6,np.arange(len(c)),side="right")]
    y=panel.labels(o,np.zeros_like(c),t,5)
    if paths:
        controls=[base]
        if mode=="conditional":
            controls.extend([feature("reversal"),feature("risk")])
        return x,y,controls
    score=panel.corr(x,y)
    diff=panel.interval(score-panel.corr(base,y))
    data=(None,[str(k) for k in range(len(c))],o,o,{},inputs,None,None)
    def net(a,b):
        return panel.portfolio(data,t,a,b)["cagr"]
    # Synthetic paths use the same ledger without the second, licensed-data replay.
    gross=net(x,0)
    stress=net(x,15)
    edge=stress-net(base,15)
    basket=panel.portfolio(data,t,x,15,basket=True)["cagr"]
    passed=diff["adjusted_p"]<=.05 and diff["gain"]>=.02 and min(diff["halves"])>0
    return [float(score.mean()>0),float(passed),float(passed and min(edge,stress-basket)>=.01),gross-stress]


def test_panels():
    days=[str(date(2022,1,1)+timedelta(days=i)) for i in range(260)]
    for kind in ("common","sector ETF"):
        rows=[dict(id=j,ticker=str(j),sector="tech",listed=days[0],delisted=None,
                   proceeds=None,mapping_verified=True,active=True,halt=False,actions_verified=True,
                   split=1,distribution=0,fund_index=j+1,leverage=1,US=True,published=d+"T18:00:00",
                   effective=d,session=d,close=50,volume=1e6,feed="sip",**{"class":kind})
              for d in days for j in range(6)]
        rows[-1]["published"]=days[-1]+"T21:00:00"
        result=membership.screen(rows,days,kind)
        assert result["eligibility"][-1][-1]==list(range(5))


def test_nested():
    rng=np.random.default_rng(175)
    a,b=rng.normal(size=(2,246,9))
    x=dict(a=a,b=b,interaction=f.ranks(a)*f.ranks(b))
    y=x["interaction"]+rng.normal(scale=.1,size=a.shape)
    scores,_=diagnostics.walk(x,y)
    assert panel.corr(scores["ridge"],y[78:]).mean()>panel.corr(scores["without_interaction"],y[78:]).mean()+.3
    y[110:]*=-1
    alt,_=diagnostics.walk(x,y)
    np.testing.assert_equal(scores["ridge"][:26],alt["ridge"][:26])


if __name__=="__main__":
    test_panels()
    test_nested()
    for mode in ("null","weak","conditional"):
        results=np.array([simulate(mode,seed) for seed in range(40)])
        print(json.dumps(dict(mode=mode,reps=len(results),sign=results[:,0].mean(),
            statistical=results[:,1].mean(),joint=results[:,2].mean(),cost_drag=results[:,3].mean())))
