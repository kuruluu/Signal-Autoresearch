"""Cash release intervention. Original simulation and registrations stay frozen."""
from bisect import bisect_right
import csv
import json
import numpy as np
import activity_queue as q
import direction_transfer
import etf_transfer
import exposure3 as exp
import ledger
import preopen

HERE=exp.HERE


def simulate(data,t,pred,lag,label,*,reserve_orders=preopen.reserve):
    if lag not in (1,2):
        raise ValueError("unsupported settlement")
    _,days,opens,closes,events=data[:5]
    first,last=t[0]+1,t[-1]+6
    assert len(t)==len(pred)==170 and np.all(np.diff(t)==5)
    book=ledger.book(data,label,preopen.COST,lag)
    cash=10000.
    release=np.zeros(len(days)+3)
    shares=np.zeros(9,dtype=int)
    curve=[cash]
    idle=[]
    boundary=[]
    for i in range(first,last+1):
        book.day(i)
        prev=closes[i-1]
        px=opens[i]
        cash+=release[i]
        for j,pay,amount in events.get(days[i],()):
            release[bisect_right(days,pay)]+=shares[j]*amount
        nav=cash+release[i+1:].sum()+shares@px
        if (i-first)%5==0 and i<last:
            boundary.append(nav)
            score=-np.maximum(pred[(i-first)//5],0)
            ranks=np.sign(score[:,None]-score).sum(1)/2+5
            w=ranks/45
            target=np.floor(curve[-1]*w/prev).astype(int)
            if i!=first:
                hold=np.abs(shares*prev/curve[-1]-w)<=.02
                target[hold]=shares[hold]
        if i==last:
            target=np.zeros(9,dtype=int)
        orders=reserve_orders(prev,shares,target,cash)
        fills=np.zeros(9,dtype=int)
        for j,(qty,limit) in enumerate(orders):
            if not qty:
                continue
            missed=qty>0 and px[j]>=limit
            book.order(i,j,qty,px[j],limit,missed)
            if not missed:
                fills[j]=qty
        cash-=np.maximum(fills,0)@px*(1+preopen.COST)
        release[i+lag]+=np.maximum(-fills,0)@px*(1-preopen.COST)
        shares+=fills
        if cash< -1e-8 or shares.min()<0:
            raise ValueError("unfunded order")
        reserve=cash+release[i+1:].sum()
        curve.append(reserve+shares@closes[i])
        if i<last:
            idle.append(reserve/curve[-1])
    book.finish(curve[-1])
    boundary.append(curve[-1])
    growth=np.diff(np.log(boundary))
    stats=dict(book.summary,cagr=float(np.expm1(growth.mean()*252/5)),
        halves=[float(np.expm1(x.mean()*252/5)) for x in np.array_split(growth,2)],
        drawdown=float(max(1-curve/np.maximum.accumulate(curve))),idle=float(np.mean(idle)))
    stats["missed"]=stats.pop("missed_shares")
    return stats,growth,book


def check_orders(book,folder,cohort,side):
    file,=folder.glob(f"*-{cohort}-original-{side}-buffered-15bp.orders.csv")
    with file.open() as stream:
        expected=list(csv.DictReader(stream))
    actual=book.tables["orders"]
    assert len(actual)==len(expected)
    for row,old in zip(actual,expected):
        for k,v in row.items():
            if isinstance(v,str):
                assert old[k]==v
            elif float(old[k])!=v:
                raise ValueError("original order mismatch "+k)


def run(check):
    check()
    t,y,x,f=q.wave.matrices(check)
    sector=q.panel.panel()
    check()
    style,u,_=direction_transfer.cohort()
    transfer=etf_transfer.inputs()
    prior=json.loads((HERE/"execution3_result.json").read_bytes())
    folder=max(ledger.ROOT.glob("execution3-*"),key=lambda d:d.stat().st_mtime)
    report={}
    for name,data,dates,inputs in (("sector",sector,t,(x,f,abs(y))),("style",style,u,transfer)):
        check()
        base,features,target=inputs
        models=q.matrices(base,features["large_trades"],"liquidity")
        pred=[q.predictions(m,target) for m in models]
        report[name]={}
        for lag in (2,1):
            check()
            books={}
            paths={}
            for label,p in zip(("control","trial"),pred):
                check()
                title=f"{name}-{label}-T{lag}"
                b,g,book=simulate(data,dates[78:],p,lag,title)
                if lag==2:
                    check_orders(book,folder,name,label)
                    ref=prior[name]["tests"]["original"]["books"][label]
                    for k in ref.keys() & b.keys():
                        np.testing.assert_allclose(b[k],ref[k],rtol=1e-11,atol=1e-8)
                books[label]=b
                paths[label]=g
            a,b=books["trial"],books["control"]
            report[name][str(lag)]=dict(books=books,gap=a["cagr"]-b["cagr"],
                halves=[v-w for v,w in zip(a["halves"],b["halves"])],
                interval=q.translation.interval(paths["trial"],paths["control"]))
    return report


def verify(report,check):
    folder=max(ledger.ROOT.glob("settlement3-*"),key=lambda d:d.stat().st_mtime)
    old=json.loads((HERE/"exposure3_result.json").read_bytes())
    for name in report:
        check()
        data=q.panel.panel() if name=="sector" else direction_transfer.cohort()[0]
        market=exp.market(data)
        for lag,r in report[name].items():
            replay=[]
            for side in ("trial","control"):
                file,=folder.glob(f"*-{name}-{side}-T{lag}.orders.csv")
                with file.open() as f:
                    assert all(row["sale_cash_lag_sessions"]==lag for row in csv.DictReader(f) if row["side"]=="sell")
                replay.append(exp.replay(file,data[0].SYMBOLS,market,r["books"][side],15))
            r["attribution"]=exp.split(*replay,market,data[0].SYMBOLS)
            if lag=="2":
                assert r["attribution"]==old[name]["original"]
    check()


if __name__=="__main__":
    check=q.translation.idle_check()
    with ledger.capture("settlement3"):
        r=run(check)
    verify(r,check)
    dest=HERE/"settlement3_result.json"
    if dest.exists() and json.loads(dest.read_bytes())!=r:
        raise ValueError("replay drift")
    dest.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    for name,arms in r.items():
        for lag,a in arms.items():
            print(name,lag,a["gap"],a["halves"],a["interval"],a["attribution"]["invested_spy"])
