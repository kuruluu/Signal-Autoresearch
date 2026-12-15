"""Fixed feature and funded transfer, no broker trading interface."""
import json
import sqlite3
import sys
import numpy as np
import activity
import diagnostics
import etf_transfer as et
import etf_transfer_source as src
import ledger
import panel
import translation as tr

WARM="6e276ce85b43ce242b4ead4a2bb9b8268807213aef11117cc132146857b79dde"
HERE=tr.HERE


def warmup(fetch=False):
    path=src.ROOT/"warmup_20171229.json"
    if fetch and not path.exists():
        r=src.Alpaca().request("/v2/stocks/bars",dict(symbols=",".join(src.SYMBOLS),
            timeframe="1Day",start="2017-12-29",end="2017-12-29",feed="sip",
            adjustment="raw",asof="-",limit=100),data=True)
        payload=json.dumps(r["bars"],sort_keys=True).encode()
        if r.get("next_page_token") or src.digest(payload)!=WARM:
            raise ValueError("warmup drift")
        src.store(path,payload)
    raw=path.read_bytes()
    if src.digest(raw)!=WARM:
        raise ValueError("warmup digest")
    return json.loads(raw)


def cohort():
    original=panel.panel()
    days=[d for d in original[1] if d>="2017-12-29"]
    rows=warmup()
    events={}
    cash=np.zeros((len(days),9))
    pins=[]
    for group in (src.SYMBOLS[:5],src.SYMBOLS[5:]):
        bars,h=src.batch(group,"bars")
        pins.append(h)
        for symbol in group:
            rows[symbol].extend(bars[symbol])
        records,h=src.batch(group,"corporate_actions")
        pins.append(h)
        for r in records["cash_dividends"]:
            d,j,rate=r["ex_date"],src.SYMBOLS.index(r["symbol"]),float(r["rate"])
            cash[days.index(d),j]+=rate
            events.setdefault(d,[]).append((j,days[-1],rate))
    if pins!=et.PINS or any([r["t"][:10] for r in rows[s]]!=days for s in src.SYMBOLS):
        raise ValueError("input drift")
    def field(k):
        return np.array([[r[k] for r in rows[s]] for s in src.SYMBOLS],float).T
    o,c,v=map(field,("o","c","v"))
    x=dict(close=c,volume=v,dollar=c*v)
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    if t[0]!=252 or len(t)!=248:
        raise ValueError("warmup or dates")
    data=(src,days,o,c,events,x,cash.cumsum(0),original[-1])
    y=panel.labels(o,data[6],t,5)
    np.testing.assert_allclose(abs(y),et.inputs()[2],atol=1e-12)
    return data,t,y


def verify(x,y,pred):
    z=diagnostics.design(list(x.values()))
    k=z.shape[2]
    result=[]
    for i in range(78,len(y),26):
        a=np.vstack((z[:i-1].reshape(-1,k),5*np.eye(k)))
        b=y[:i-1]
        target=np.r_[(b-b.mean(1,keepdims=True)).ravel(),np.zeros(k)]
        result.extend(z[i:i+26]@np.linalg.lstsq(a,target,rcond=None)[0])
    np.testing.assert_allclose(pred,result,atol=1e-12,rtol=1e-10)


def spy(data,t,bp):
    ds=data[1][t[0]+1:t[-1]+7]
    sp=data[-1]
    prices=np.array([sp["opens"][d] for d in ds])
    limit=np.floor(sp["opens"][data[1][t[0]]]*102+1e-9)/100
    cost=bp/10000
    qty=int(10000//(limit*(1+cost)))
    n=qty if prices[0]<limit else 0
    end=10000+n*(prices[-1]*(1-cost)-prices[0]*(1+cost)+sum(sp["dividends"].get(d,0) for d in ds[1:]))
    ledger.spy(ds,prices,sp,n,cost,end,qty,limit)
    return dict(ending=float(end),cagr=tr.annual(end/10000,len(ds)-1))


def run(check):
    check()
    data,t,y=cohort()
    test=t[78:]
    saved=json.loads((HERE/"translation_result.json").read_bytes())
    scores={}
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    for name in tr.KINDS:
        check()
        trial=saved["studies"][name]["trial"]
        reg=json.loads(db.execute("select registration from experiments where id=?",(trial,)).fetchone()[0])
        if reg["kind"]!=name or reg["protocol"]!=panel.PROTOCOL:
            raise ValueError("registration mismatch")
        x=diagnostics.features(reg,data,t)
        c=data[3]
        manual={"day_reversal":-c[t]/c[t-1],"intermediate12":c[t-126]/c[t-252],
                "high":c[t]/np.stack([c[i-251:i+1].max(0) for i in t])}
        np.testing.assert_allclose(x[name],manual[name],atol=1e-12)
        out,_=diagnostics.walk(x,y)
        scores[name]=out["ridge"]
        verify(x,y,scores[name])
        x.pop(name)
        reduced=out["without_"+name]
        verify(x,y,reduced)
        np.testing.assert_array_equal(scores.setdefault("control",reduced),reduced)
    books={}
    for b in (5,15):
        books[str(b)]={"spy":spy(data,test,b)}
        for name,score in scores.items():
            check()
            books[str(b)][name]=tr.simulate(data,test,score,"buffered",b,model="style-"+name)
    base=panel.corr(scores["control"],y[78:])
    stats={}
    for name in tr.KINDS:
        check()
        ic=panel.corr(scores[name],y[78:])
        diff=ic-base
        r=activity.describe(diff)
        rng=np.random.default_rng(711)
        idx=((rng.integers(170,size=(5000,22,1))+np.arange(8))%170).reshape(5000,-1)[:,:170]
        p=min(1.,3*(1+int((diff[idx].mean(1)>=2*diff.mean()).sum()))/5001)
        gaps=[v[name]["cagr"]-v["control"]["cagr"] for v in books.values()]
        a,b=books["15"][name],books["15"]["control"]
        halves=[u-v for u,v in zip(a["halves"],b["halves"])]
        stats[name]=dict(ic=float(ic.mean()),gain=r,adjusted_p=p,forecast=p<=.05 and min(r["halves"])>0,
            gap_5_15=gaps,stress_halves=halves,economic=min(gaps+halves)>0 and a["drawdown"]<=b["drawdown"])
    check()
    return dict(dates=len(test),base_ic=float(base.mean()),stats=stats,books=books,promotion=False)


if __name__=="__main__":
    if sys.argv[1:]==["--warmup"]:
        warmup(True)
    else:
        with ledger.capture("direction-transfer"):
            result=run(tr.idle_check())
        path=HERE/"direction_transfer_result.json"
        if path.exists() and json.loads(path.read_bytes())!=result:
            raise ValueError("replay drift")
        path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        print(result["stats"])
