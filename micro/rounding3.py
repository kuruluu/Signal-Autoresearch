"""Counterfactual lots and order priority on the frozen exposure study."""
import json
import numpy as np
import settlement3 as s

HERE=s.HERE


def scaled(data,n):
    p,days,o,c,events=data[:5]
    actions={d:[(j,pay,amount/n) for j,pay,amount in rows] for d,rows in events.items()}
    return p,days,o/n,c/n,actions


def policy(n,reverse):
    def reserve(prev,held,target,cash):
        limits=np.floor(prev*n*102+1e-9)/100/n
        orders=[None]*len(prev)
        for j in (reversed(range(len(prev))) if reverse else range(len(prev))):
            unit=limits[j]*(1+s.preopen.COST)
            qty=min(int(target[j]-held[j]),int(cash//unit))
            cash-=max(qty,0)*unit
            orders[j]=(qty,float(limits[j]))
        if cash< -1e-8:
            raise ValueError("over-reserved")
        return orders
    return reserve


def restore(book,n):
    for row in book.tables["orders"]:
        for k in ("requested","filled"):
            row[k]/=n
        for k in ("open","price","buy_limit"):
            if row[k]!="":
                row[k]*=n
    for row in book.tables["matches"]:
        row["shares"]/=n
        row["buy_price"]*=n
        row["sell_price"]*=n
    book.summary["missed_shares"]/=n
    book.summary["units_per_share"]=n


def replay(book,n,symbols,market,stats,lag):
    days,o,c,ret,spy,beta=market
    index={d:i for i,d in enumerate(days)}
    changes=np.zeros(o.shape,dtype=int)
    fees=np.zeros(len(days))
    turnover=missed=0
    for r in book.tables["orders"]:
        i,j=index[r["session"]],symbols.index(r["symbol"])
        buy=r["side"]=="buy"
        qty=round(n*r["filled"])
        assert abs(qty-n*r["filled"])<1e-7
        if i>0 and buy:
            assert abs(r["buy_limit"]-np.floor(c[i-1,j]*102+1e-9)/100)<1e-7
        if not buy:
            assert r["sale_cash_lag_sessions"]==lag
        blocked=buy and o[i,j]>=round(r["buy_limit"],2)
        assert qty==(0 if blocked else round(r["requested"]*n))
        changes[i,j]+=qty if buy else -qty
        missed+=r["requested"]-r["filled"]
        gross=qty*o[i,j]/n
        fees[i]+=gross*.0015
        turnover+=gross
    shares=changes.cumsum(0)/n
    assert shares.min()>=0 and not shares[-1].any()
    gross=shares*o
    pnl=-fees.copy()
    pnl[:-1]+=(gross[:-1]*ret).sum(1)
    nav=10000+np.r_[0.,pnl.cumsum()]
    marks=np.r_[10000,nav[:-1]-fees+(shares*(c-o)).sum(1)]
    dd=max(1-marks/np.maximum.accumulate(marks))
    np.testing.assert_allclose([nav[-1],dd,missed,turnover,fees.sum()],
        [stats[k] for k in ("ending","drawdown","missed","turnover","fees")],rtol=1e-11,atol=1e-7)
    return nav,gross[:-1]/nav[:-2,None],fees/nav[:-1]


def run(check):
    check()
    t,y,x,f=s.q.wave.matrices(check)
    sector=s.q.panel.panel()
    check()
    style,u,_=s.direction_transfer.cohort()
    transfer=s.etf_transfer.inputs()
    prior=json.loads((HERE/"settlement3_result.json").read_bytes())
    out={}
    for name,data,dates,inputs in (("sector",sector,t,(x,f,abs(y))),("style",style,u,transfer)):
        check()
        base,features,target=inputs
        models=s.q.matrices(base,features["large_trades"],"liquidity")
        pred=[s.q.predictions(m,target) for m in models]
        market=s.exp.market(data)
        out[name]={}
        for n in (1,1000):
            inputs_scaled=scaled(data,n)
            for lag in (2,1):
                for reverse in (False,True):
                    key=f"T{lag}-{n}-"+("reverse" if reverse else "original")
                    books={}
                    paths=[]
                    runs=[]
                    for label,p in zip(("control","trial"),pred):
                        check()
                        b,g,book=s.simulate(inputs_scaled,dates[78:],p,lag,f"{name}-{key}-{label}",
                                            reserve_orders=policy(n,reverse))
                        restore(book,n)
                        b["missed"]/=n
                        runs.append(replay(book,n,data[0].SYMBOLS,market,b,lag))
                        books[label]=b
                        paths.append(g)
                    a,b=books["trial"],books["control"]
                    attribution=s.exp.split(runs[1],runs[0],market,data[0].SYMBOLS)
                    result=dict(books=books,gap=a["cagr"]-b["cagr"],
                        halves=[v-w for v,w in zip(a["halves"],b["halves"])],
                        interval=s.q.translation.interval(paths[1],paths[0]),attribution=attribution)
                    if n==1 and not reverse and result!=prior[name][str(lag)]:
                        ref=prior[name][str(lag)]
                        if any(result[k]!=ref[k] for k in ref if k!="attribution"):
                            raise ValueError("portfolio drift")
                        for k,v in attribution.items():
                            expected=ref["attribution"][k]
                            if isinstance(v,dict):
                                assert v.keys()==expected.keys()
                                for item in v:
                                    np.testing.assert_allclose(v[item],expected[item],atol=1e-9,rtol=0)
                            else:
                                np.testing.assert_allclose(v,expected,atol=1e-9,rtol=0)
                    out[name][key]=result
    check()
    return out


if __name__=="__main__":
    check=s.q.translation.idle_check()
    with s.ledger.capture("rounding3"):
        report=run(check)
    dest=HERE/"rounding3_result.json"
    if dest.exists() and json.loads(dest.read_bytes())!=report:
        raise ValueError("drift")
    dest.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for name,rows in report.items():
        for k,v in rows.items():
            print(name,k,round(v["gap"]*100,3),round(v["attribution"]["invested_spy"],2))
