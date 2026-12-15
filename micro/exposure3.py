"""Reconstruct holdings and link return contributions to terminal wealth."""
import csv
import json
from pathlib import Path
import numpy as np
import ledger
import translation
import direction_transfer

HERE=Path(__file__).resolve().parent


def market(data):
    p,days,o,c,events,_,cash,spy=data
    a=days.index("2020-07-22")
    b=days.index("2023-12-06")
    assert b-a==850 and a>61
    prices=np.array([spy["opens"][d] for d in days])
    div=np.array([spy["dividends"].get(d,0) for d in days])
    index=(np.diff(prices)+div[1:])/prices[:-1]
    ret=(np.diff(o,axis=0)+np.diff(cash,axis=0))/o[:-1]
    beta=[]
    for i in range(a,b):
        x=index[i-61:i-1]
        y=ret[i-61:i-1]
        z=x-x.mean()
        beta.append(z@y/(z@z))
    return days[a:b+1],o[a:b+1],c[a:b+1],ret[a:b],index[a:b],np.array(beta)


def replay(file,symbols,inputs,ref,bp):
    days,opens,closes,ret,index,beta=inputs
    trades=np.zeros_like(opens)
    fees=np.zeros(len(days))
    turnover=missed=0
    dates={d:i for i,d in enumerate(days)}
    with file.open() as f:
        for r in csv.DictReader(f):
            i,j=dates[r["session"]],symbols.index(r["symbol"])
            buy=r["side"]=="buy"
            px=opens[i,j]
            assert px==float(r["open"]) and r["side"] in ("buy","sell")
            q=int(r["filled"])
            blocked=buy and px>=float(r["buy_limit"])
            assert q==(0 if blocked else int(r["requested"]))
            missed+=int(r["requested"])-q
            trades[i,j]+=q if buy else -q
            fees[i]+=q*px*bp/10000
            turnover+=q*px
    shares=trades.cumsum(axis=0)
    assert shares.min()>=0 and not shares[-1].any() and missed==ref["missed"]
    positions=shares*opens
    pnl=-fees.copy()
    pnl[:-1]+=(positions[:-1]*ret).sum(1)
    nav=10000+np.r_[0.,pnl.cumsum()]
    marks=np.r_[10000,nav[:-1]-fees+(shares*(closes-opens)).sum(1)]
    dd=max(1-marks/np.maximum.accumulate(marks))
    np.testing.assert_allclose([dd,nav[-1],turnover,fees.sum()],
        [ref["drawdown"],ref["ending"],ref["turnover"],ref["fees"]],rtol=1e-11,atol=1e-8)
    return nav,positions[:-1]/nav[:-2,None],fees/nav[:-1]


def split(trial,control,inputs,symbols):
    nav,w,fee=trial
    base,u,cost=control
    ret,spy,beta=inputs[3:]
    link=nav[:-1]*(base[-1]/base[1:])
    d=w-u
    active=d.sum(1)
    exposure=link[:-1]*spy
    market_dollars=exposure@active
    market_path=exposure*active
    order=np.argsort(-market_path)
    average_market=active.mean()*exposure.sum()
    timing=exposure@(active-active.mean())
    np.testing.assert_allclose(average_market+timing,market_dollars,atol=1e-8)
    grouped=market_path.reshape(-1,5).sum(1)
    windows=np.convolve(grouped,np.ones(8),mode="valid")
    concentration=dict(average_investment=float(average_market),variable_investment=float(timing),
        strongest_day=float(market_path.max()),top_five_days=float(market_path[order[:5]].sum()),
        weakest_day=float(market_path.min()),strongest_eight_decisions=float(windows.max()),
        halves=[float(a.sum()) for a in np.array_split(grouped,2)],
        days_above_two_points=int((abs(active)>.02).sum()))
    beta_tilt=exposure@((d*(beta-1)).sum(1))
    residual=(ret-beta*spy[:,None])*link[:-1,None]
    contributions=(d*residual).sum(0)
    static=d.mean(0)@residual.sum(0)
    dynamic=((d-d.mean(0))*residual).sum()
    fees=link@(cost-fee)
    gap=nav[-1]-base[-1]
    np.testing.assert_allclose(market_dollars+beta_tilt+static+dynamic+fees,gap,rtol=0,atol=1e-7)
    np.testing.assert_allclose(contributions.sum(),static+dynamic,atol=1e-7)
    return dict(market_breakdown=concentration,gap=float(gap),invested_spy=float(market_dollars),beta_tilt=float(beta_tilt),
        fees=float(fees),average_weight_residual=float(static),varying_weight_residual=float(dynamic),
        mean_active_investment=float(active.mean()),mean_active_beta=float((d*beta).sum(1).mean()),
        residual_by_symbol=dict(zip(symbols,contributions.tolist())))


def run(check):
    check()
    folders=sorted(ledger.ROOT.glob("execution3-*"),key=lambda f:f.stat().st_mtime)
    a,b=folders[-2:]
    assert len(list(b.glob("*.csv")))==48
    assert all(f.read_bytes()==(a/f.name).read_bytes() for f in b.iterdir())
    prior=json.loads((HERE/"execution3_result.json").read_bytes())
    results={}
    for name in ("sector","style"):
        check()
        data=translation.panel.panel() if name=="sector" else direction_transfer.cohort()[0]
        symbols=data[0].SYMBOLS
        inputs=market(data)
        results[name]={}
        for case,r in prior[name]["tests"].items():
            check()
            bp={"free":0,"base":5}.get(case,15)
            books={}
            for label in ("trial","control"):
                file,=b.glob(f"*-{name}-{case}-{label}-buffered-{bp}bp.orders.csv")
                books[label]=replay(file,symbols,inputs,r["books"][label],bp)
            result=split(books["trial"],books["control"],inputs,symbols)
            np.testing.assert_allclose(result["gap"],r["ending_gap"],atol=1e-7)
            results[name][case]=result
    check()
    return results


if __name__=="__main__":
    result=run(translation.idle_check())
    dest=HERE/"exposure3_result.json"
    if dest.exists() and json.loads(dest.read_bytes())!=result:
        raise ValueError("drift")
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for k,r in result.items():
        print(k,r["original"])
        print([(case,round(v["varying_weight_residual"],2)) for case,v in r.items()])
