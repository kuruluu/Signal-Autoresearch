"""Audit requested holdings before the open, without executing an overlay."""
import csv
import json
from pathlib import Path
import numpy as np
import exposure3 as exp

HERE=Path(__file__).resolve().parent


def estimate(orders,fills,prices,closes,divs,rate):
    # At decision i only the completed sessions through i-1 enter actuals.
    prior=np.vstack([np.zeros(orders.shape[1]),fills[:-1].cumsum(0)])
    proceeds=(-fills*prices).sum(1)-(abs(fills)*prices).sum(1)*rate
    balance=10000+np.r_[0,(proceeds+(prior*divs).sum(1))[:-1].cumsum()]
    nav=balance+(prior*closes).sum(1)
    if nav.min()<=0:
        raise ValueError("insolvent history")
    planned=((prior+orders)*closes).sum(1)/nav
    sold=(np.maximum(-orders,0)*closes).sum(1)
    previous=np.r_[0,(np.maximum(-fills[:-1],0)*prices[:-1]).sum(1)]
    locked=-(sold+previous)*(1-rate)/nav
    return np.column_stack((planned,locked,planned-locked)),nav


def preopen(file,data,inputs,book,bp):
    symbols=data[0].SYMBOLS
    days,prices,closes=inputs[:3]
    idx={d:i for i,d in enumerate(days)}
    orders=np.zeros_like(prices)
    fills=np.zeros_like(prices)
    with file.open() as stream:
        for r in csv.DictReader(stream):
            i,j=idx[r["session"]],symbols.index(r["symbol"])
            sign=1 if r["side"]=="buy" else -1
            assert orders[i,j]==0
            orders[i,j]=sign*int(r["requested"])
            fills[i,j]=sign*int(r["filled"])
    start=data[1].index(days[0])
    previous=data[3][start-1:start-1+len(days)]
    cash=np.diff(data[6][start-1:start+len(days)],axis=0)
    forecasts,nav=estimate(orders,fills,prices,previous,cash,bp/10000)
    actual,w,_=exp.replay(file,symbols,inputs,book,bp)
    prior=np.vstack([np.zeros(9),fills[:-1].cumsum(0)])
    # First mark is capital, subsequent marks reconcile prior NAV to next open.
    np.testing.assert_allclose(nav+(prior*(prices-previous+cash)).sum(1),actual[:-1],
                               atol=1e-7,rtol=0)
    return forecasts[:-1],actual,w.sum(1)


def stats(x,y):
    scale=252*10000
    def cov(a,b):
        return float(((a-a.mean())*(b-b.mean())).mean()*scale)
    n=len(y)
    observed=cov(x,y)
    rng=np.random.default_rng(711)
    draws=[]
    for _ in range(50):
        idx=((rng.integers(n,size=(100,22,1))+np.arange(40))%n).reshape(100,-1)[:,:n]
        a,b=x[idx],y[idx]
        draws.extend(((a-a.mean(1,keepdims=True))*b).mean(1)*scale)
    p=min(1.,36*(1+int((np.array(draws)>=2*observed).sum()))/5001)
    halves=[cov(x[:n//2],y[:n//2]),cov(x[n//2:],y[n//2:])]
    return dict(annual_bp=observed,halves=halves,ci=np.quantile(draws,[.025,.975]).tolist(),
                adjusted_p=p,passes=bool(p<=.05 and min(halves)>0))


def run(check):
    check()
    a,b=sorted(exp.ledger.ROOT.glob("execution3-*"),key=lambda f:f.stat().st_mtime)[-2:]
    books=json.loads((HERE/"execution3_result.json").read_bytes())
    attribution=json.loads((HERE/"exposure3_result.json").read_bytes())
    out={}
    for cohort in ("sector","style"):
        check()
        data=exp.translation.panel.panel() if cohort=="sector" else exp.direction_transfer.cohort()[0]
        inputs=exp.market(data)
        spy=inputs[4]
        out[cohort]={}
        for case,r in books[cohort]["tests"].items():
            check()
            bp={"free":0,"base":5}.get(case,15)
            pair=[]
            for label in ("trial","control"):
                file,=b.glob(f"*-{cohort}-{case}-{label}-buffered-{bp}bp.orders.csv")
                assert file.read_bytes()==(a/file.name).read_bytes()
                pair.append(preopen(file,data,inputs,r["books"][label],bp))
            (f,t,w),(g,c,u)=pair
            delta=f-g
            link=t[:-2]*c[-1]/c[1:-1]
            dollars=delta.T@(link*spy)
            surprise=(w-u-delta[:,0])@(link*spy)
            np.testing.assert_allclose(dollars[0]+surprise,attribution[cohort][case]["invested_spy"],atol=1e-7)
            np.testing.assert_allclose(delta[:,0],delta[:,1]+delta[:,2],atol=1e-12)
            record=dict(open_surprise=float(surprise))
            for name,v,d in zip(("planned","settlement","remainder"),delta.T,dollars):
                check()
                record[name]=dict(linked=float(d),**stats(v,spy))
            out[cohort][case]=record
    return out


def controls():
    rng=np.random.default_rng(2)
    shape=(40,3)
    p=rng.uniform(30,40,shape)
    orders=rng.integers(-2,3,shape)
    fills=orders.copy()
    cash=np.zeros(shape)
    first=estimate(orders,fills,p,p.copy(),cash,.0015)[0]
    altered=p.copy()
    altered[17:]*=2
    fills[17:]=0
    cash[17:]=8
    second=estimate(orders,fills,altered,p,cash,.0015)[0]
    np.testing.assert_array_equal(first[:18],second[:18])
    assert not np.array_equal(first[18:],second[18:])
    y=rng.normal(0,.01,850)
    assert stats(y,y)["passes"] and not stats(-y,y)["passes"]


if __name__=="__main__":
    check=exp.translation.idle_check()
    check()
    controls()
    report=run(check)
    check()
    path=HERE/"exposure_timing_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("audit drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for name,r in report.items():
        print(name,r["original"])
