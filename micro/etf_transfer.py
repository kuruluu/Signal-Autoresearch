"""Universe transfer, frozen usable-window analysis."""
import json
from pathlib import Path
import numpy as np
import etf_transfer_source as src
import activity_queue as q

PINS=['a2330532dc00f988ed5e0f2530c52df1a71cb20a9fe5e3b2a993f73014cbac9d', '97e7b88fc58eb1ac2ede3b0190e22569ef27f13ecd9dae46abe49a9fbf25e791', 'ef8fad0b5d5d54f07ceea38399100583996ef7d726129e39f7b0af1839bb07dc', 'd94b1c63ede75076b2ed917890c3755ebaea7081e866fdf0e09617eb0bb17223']

def inputs():
    data=q.panel.panel()
    calendar=[d for d in data[1] if d>=src.FIRST]
    days=[d for d in calendar if d>="2018-10-01"]
    bars={}
    events=[]
    pins=[]
    for group in (src.SYMBOLS[:5],src.SYMBOLS[5:]):
        rows,h=src.batch(group,"bars")
        bars.update(rows)
        pins.append(h)
        actions,h=src.batch(group,"corporate_actions")
        pins.append(h)
        if set(actions)!={"cash_dividends"}:
            raise ValueError("structural event")
        events.extend(actions["cash_dividends"])
    if pins!=PINS or any([r["t"][:10] for r in bars[s]]!=calendar for s in src.SYMBOLS):
        raise ValueError("source or session mismatch")
    def field(k):
        a=np.array([[r[k] for r in bars[s][-len(days):]] for s in src.SYMBOLS],float).T
        if not np.isfinite(a).all() or a.min()<=0:
            raise ValueError(k)
        return a
    o,c,v,n=map(field,("o","c","v","n"))
    cash=np.zeros_like(o)
    seen=set()
    def quarter(d):
        return (d[:4],(int(d[5:7])-1)//3)
    required=set(map(quarter,days))
    for r in events:
        d=r["ex_date"]
        if d<days[0]:
            continue
        j=src.SYMBOLS.index(r["symbol"])
        tag=(j,d,r["special"])
        rate=float(r["rate"])
        if tag in seen or not np.isfinite(rate) or rate<=0:
            raise ValueError("ambiguous dividend")
        seen.add(tag)
        cash[days.index(d),j]+=rate
    for j in range(9):
        if {quarter(d) for k,d,_ in seen if j==k}!=required:
            raise ValueError("quarter missing")
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    avg=lambda x: np.stack([x[i-20:i].mean(0) for i in t])
    if t[0]<21 or len(t)!=248 or avg(c*v).min()<=1e6 or c[t].min()<5:
        raise ValueError("eligibility")
    y=q.panel.labels(o,cash.cumsum(0),t,5)
    # Direct check of ex-date inclusion, excluding the entry open.
    direct=np.array([(o[i+6]+cash[i+2:i+7].sum(0))/o[i+1]-1 for i in t])
    np.testing.assert_allclose(y,direct,atol=1e-12)
    r=(c[1:]+cash[1:])/c[:-1]-1
    vol=np.stack([r[i-20:i].std(0) for i in t])
    move=abs(r[t-1])
    count=np.log(n[t]/avg(n))
    volume=np.log(v[t]/avg(v))
    flag=(count>=np.log(1.5)).astype(float)
    original,_,controls,_=q.wave.matrices(lambda:None)
    assert [data[1][i] for i in original]==[days[i] for i in t]
    base=controls.copy()
    base[:,:,:3]=np.stack((vol,move,volume),axis=2)
    features=dict(burst=flag,relative_count=count-count.mean(1,keepdims=True),
        small_trades=np.maximum(count-volume,0),large_trades=np.maximum(volume-count,0),
        quiet_burst=flag*(move<vol),breadth=np.broadcast_to(flag.mean(1,keepdims=True),flag.shape))
    return base,features,abs(y)


def run(check):
    check()
    base,features,target=inputs()
    check()
    actual=target[78:]
    busy=features["burst"][78:].astype(bool)
    loss=lambda z: ((q.predictions(z,target)-actual)**2).mean(1)
    ref=loss(base)
    results={}
    for name,f in features.items():
        check()
        change=(ref-loss(np.dstack((base,f))))/ref.mean()
        stats=q.activity.describe(change)
        rng=np.random.default_rng(711)
        idx=((rng.integers(170,size=(5000,22,1))+np.arange(8))%170).reshape(5000,-1)[:,:170]
        p=min(1.,6*(1+int((change[idx].mean(1)>=2*change.mean()).sum()))/5001)
        results[name]=dict(**stats,adjusted_p=p,passes=bool(p<=.05 and min(stats["halves"])>0))
    check()
    return dict(coverage="2018Q4 onward, full cache failed 2018Q2",dates=len(actual),
                busy_n=int(busy.sum()),busy=float(actual[busy].mean()),other=float(actual[~busy].mean()),
                results=results,promotion=False)


if __name__=="__main__":
    r=run(q.translation.idle_check())
    path=Path(__file__).with_name("etf_transfer_result.json")
    if path.exists() and json.loads(path.read_bytes())!=r:
        raise ValueError("transfer drift")
    path.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(r)
