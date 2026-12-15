"""Independent CSV order and lot reconciliation for both transfer replays."""
import csv
import json
from collections import deque,defaultdict
import math
import ledger
from interaction_transfer import HERE


def close(a,b):
    if not math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-6):
        raise ValueError("amount mismatch")


def verify(folder,prefix,book):
    with (folder/(prefix+".orders.csv")).open() as stream:
        orders=list(csv.DictReader(stream))
    with (folder/(prefix+".matches.csv")).open() as stream:
        matches=iter(list(csv.DictReader(stream)))
    fifo=defaultdict(deque)
    cash=10000.
    fees=turnover=missed=0
    last=""
    for index,r in enumerate(orders,1):
        sym=r["symbol"]
        date=r["session"]
        assert last<=date<"2024" and int(r["id"])==index
        last=date
        q=int(r["filled"])
        px=float(r["open"])
        requested=int(r["requested"])
        assert requested>0 and px>0 and r["side"] in ("buy","sell")
        buy=r["side"]=="buy"
        blocked=buy and px>=float(r["buy_limit"])
        assert q==(0 if blocked else requested)
        assert r["status"]==("limit_miss" if blocked else "filled")
        gross=q*px
        cost=gross*.0015
        close(r["notional"],gross)
        close(r["cost"],cost)
        fees+=cost
        turnover+=gross
        if blocked:
            missed+=requested
            continue
        close(r["price"],px)
        cash+=(-gross if buy else gross)-cost
        if buy:
            fifo[sym].append([r,q])
            continue
        assert r["sale_cash_lag_sessions"]=="2"
        while q:
            entry,remaining=fifo[sym][0]
            n=min(q,remaining)
            lot=next(matches)
            assert (lot["entry_id"],lot["exit_id"],lot["symbol"])==(entry["id"],r["id"],sym)
            assert int(lot["shares"])==n and lot["entry"]==entry["session"] and lot["exit"]==date
            paid=float(entry["price"])
            close(lot["buy_price"],paid)
            close(lot["sell_price"],px)
            div=float(lot["dividends"])
            assert div>=0
            cash+=div
            close(lot["cost"],n*(px+paid)*.0015)
            close(lot["net_pnl"],n*(px-paid)+div-float(lot["cost"]))
            fifo[sym][0][1]-=n
            q-=n
            if n==remaining:
                fifo[sym].popleft()
    assert next(matches,None) is None and not any(fifo.values())
    close(cash,book["ending"])
    close(turnover,book["turnover"])
    close(fees,book["fees"])
    assert missed==book["missed"]
    return len(orders)


if __name__=="__main__":
    results=json.loads((HERE/"interaction_transfer_result.json").read_bytes())
    folders=sorted(ledger.ROOT.glob("interaction-transfer-*"),key=lambda f:f.stat().st_mtime)
    a,b=folders[-2:]
    index=json.loads((b/"index.json").read_bytes())
    assert len(index["books"])==24
    total=0
    entries=iter(index["books"])
    for name,r in results.items():
        for cohort in ("sector","style"):
            for label,book in r[cohort]["books"].items():
                prefix=next(entries)["id"]
                assert prefix[4:]==f"{cohort}-{name}-{r['operator']}-{label}-buffered-15bp"
                total+=verify(b,prefix,book)
    assert len(list(b.glob("*.csv")))==48
    assert all(f.read_bytes()==(a/f.name).read_bytes() for f in b.iterdir())
    print("Two identical runs, 24 books, 48 CSVs,",total,"orders verified")
