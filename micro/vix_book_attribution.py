"""Independent five-session accounting from local order histories."""
import csv
import json
import numpy as np
import ledger
import month_history as mh
tr=mh.tr


def decompose(base,joint,market,prior):
    scale=252/5*10000
    w=joint[:,0]-base[:,0]
    cost=base[:,1]-joint[:,1]
    rb=base[:,0]*market-base[:,1]
    rj=joint[:,0]*market-joint[:,1]
    gap=np.log1p(rj)-np.log1p(rb)
    gross=w*market
    level=w.mean()*market.mean()
    timing=np.mean((w-w.mean())*(market-market.mean()))
    residual=(gap-rj+rb).mean()
    assert abs(level+timing+cost.mean()+residual-gap.mean())<1e-12
    up=market>0
    rebound=up & (prior<=-.02)
    def part(mask):
        return float(scale*gross[mask].sum()/len(w))
    return dict(log_gap_bp=float(scale*gap.mean()),level=float(scale*level),
                timing=float(scale*timing),fees=float(scale*cost.mean()),
                compounding=float(scale*residual),gross_up=part(up),gross_other=part(~up),
                rebound_gross=part(rebound),rebounds=int(rebound.sum()),
                mean_active=float(w.mean()),rebound_active=float(w[rebound].mean()) if rebound.any() else None)


def replay(path,grid,o,cash,days,ref):
    with path.open() as f:
        orders=list(csv.DictReader(f))
    assert len(orders)==len({r["session"] for r in orders})
    trades={r["session"]:r for r in orders}
    nav=10000.
    held=0
    rows=[]
    fills=0
    total=fees=0.
    for j,i in enumerate(grid):
        order=trades.pop(days[i],None)
        fee=0.
        if order:
            qty=int(order["filled"])
            assert float(order["open"])==o[i] and order["symbol"]=="SPY"
            assert order["side"] in ("buy","sell")
            held+=qty if order["side"]=="buy" else -qty
            fee=qty*o[i]*ref["bps"]/10000
            assert abs(fee-float(order["cost"]))<1e-8
            total+=qty*o[i]
            fees+=fee
            fills+=int(qty>0)
        assert held>=0
        if j==len(grid)-1:
            assert held==0
            rows[-1][1]+=fee/start
            nav-=fee
        else:
            start=nav
            rows.append([held*o[i]/nav,fee/nav])
            nav+=held*(o[i+5]-o[i]+sum(cash[i+1:i+6]))-fee
    assert not trades and fills==ref["fills"]
    np.testing.assert_allclose([nav,total,fees],[ref["ending"],ref["turnover"],ref["fees"]],atol=1e-6,rtol=0)
    assert abs((nav/10000)**(252/(grid[-1]-grid[0]))-1-ref["cagr"])<1e-10
    return np.array(rows)


def run(check):
    check()
    zero=np.zeros((2,2))
    half=zero.copy()
    half[:,0]=.5
    r=np.array([-.1,.1])
    assert decompose(zero,half,r,r)["timing"]==0
    assert decompose(zero,half,r*0,r)["log_gap_bp"]==0
    half[0,0]=0
    assert decompose(zero,half,r,r)["timing"]>0
    root=max(ledger.ROOT.glob("spy-vix-book-*"),key=lambda p:p.stat().st_mtime)
    index=json.loads((root/"index.json").read_bytes())
    assert index["task"]=="spy-vix-book" and len(index["books"])==40
    reports=json.loads((tr.HERE/"spy_vix_book_result.json").read_bytes())
    days,o,cash=mh.inputs()
    out={}
    for period,data in reports.items():
        out[period]={}
        for key,books in data["books"].items():
            check()
            delay=int(key[-1])
            grid=np.arange(days.index(data["first"])+1+delay,days.index(data["last"])+7+delay,5)
            assert len(grid)==data["n"]+1
            market=np.array([(o[i+5]+sum(cash[i+1:i+6]))/o[i]-1 for i in grid[:-1]])
            prior=np.array([(o[i]+sum(cash[i-4:i+1]))/o[i-5]-1 for i in grid[:-1]-1-delay])
            positions={}
            for name in ("history","range","vix","joint","passive"):
                path,=root.glob(f"*-vixbook-{period}-{name}-{key}.orders.csv")
                positions[name]=replay(path,grid,o,cash,days,books[name])
            result=decompose(positions["history"],positions["joint"],market,prior)
            actual=np.log1p(books["joint"]["cagr"])-np.log1p(books["history"]["cagr"])
            assert abs(result["log_gap_bp"]-10000*actual)<1e-7
            out[period][key]=result
    check()
    return out


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"vix_book_attribution_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for v in result.values():
        print(v["15bp-delay0"])
