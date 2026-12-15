"""Selected nonoverlapping SPY execution diagnostic. No broker interface."""
import json
from pathlib import Path
import numpy as np
import ledger
import overnight_transfer as ot
import translation

HERE=Path(__file__).resolve().parent


def simulate(days,o,c,div,signals,bp,passive):
    cost=bp/10000
    events={day:[(0,None,amount)] for day,amount in zip(days,div) if amount}
    book=ledger.History(("passive" if passive else "selloff")+str(bp),cost,days,["SPY"],events)
    cash=10000.
    accrued=pending=0.
    shares=release=exit_day=0
    nav=[cash]
    weights=[]
    skipped=entries=0
    for i in range(1,len(days)):
        book.day(i)
        accrued+=shares*div[i]
        if i==release:
            cash+=pending
            pending=0.
        before=cash+pending+accrued+shares*o[i]
        if shares and i==exit_day:
            book.order(i,0,-shares,o[i])
            pending=shares*o[i]*(1-cost)
            release=i+2
            shares=0
        if (i==1 if passive else signals[i-1]):
            if shares or pending:
                skipped+=1
            else:
                limit=np.floor(c[i-1]*102+1e-9)/100
                qty=int(cash//(limit*(1+cost)))
                if qty<=0:
                    raise ValueError("insufficient capital")
                book.order(i,0,qty,o[i],limit,o[i]>=limit)
                if o[i]<limit:
                    shares=qty
                    cash-=qty*o[i]*(1+cost)
                    entries+=1
                    exit_day=len(days)-1 if passive else i+5
        if cash< -1e-8:
            raise ValueError("cash breach")
        nav.append(cash+pending+accrued+shares*c[i])
        if i<len(days)-1:
            weights.append(shares*o[i]/before)
    if shares:
        raise ValueError("unliquidated position")
    book.finish(nav[-1])
    return dict(book.summary,entries=entries,skipped=skipped,mean_exposure=float(np.mean(weights)),
                drawdown=float(max(1-nav/np.maximum.accumulate(nav))),
                cagr=translation.annual(nav[-1]/10000,len(weights)))


def run(check):
    check()
    dates,move,y,_,_=ot.observations()
    rows,_=ot.src.load()
    rows=[r for r in rows if r["t"][:10]>=dates[0]]
    times=[r["t"][:10] for r in rows]
    assert times[:-6]==dates.tolist()
    o,c=np.asarray([[r["o"],r["c"]] for r in rows],float).T
    dividend=json.loads(ot.engine.SOURCE.read_bytes())["dividends"]
    div=np.array([dividend.get(d,0.) for d in times])
    signal=np.r_[move<=-.01,np.zeros(6,dtype=bool)]
    spy=(o[2:]+div[2:])/o[1:-1]-1
    result={}
    for bp in (5,15):
        check()
        a,b=[simulate(times,o,c,div,signal,bp,passive) for passive in (False,True)]
        w=a["mean_exposure"]
        nav=10000*np.r_[1,(1+w*spy).cumprod()]
        # Diagnostic normalized path only. Exposure helper assumes a 5bp fee,
        # so provide a separate explicitly frictionless record here.
        from types import SimpleNamespace
        rows=[dict(entry=times[i+1],exit=times[i+2],weight=w,total_return=x,
                   starting_nav=nav[i],ending_nav=nav[i+1]) for i,x in enumerate(spy)]
        ledger.active.get().append(SimpleNamespace(name=f"matched-{bp}",tables=dict(exposures=rows),
            summary=dict(type="hindsight normalized SPY",bps=0,ending=float(nav[-1]))))
        result[str(bp)]=dict(selloff=a,passive=b,matched_gross_cagr=translation.annual(nav[-1]/10000,len(spy)))
    check()
    return dict(events=int(signal.sum()),start=times[1],end=times[-1],books=result,promotion=False)


if __name__=="__main__":
    with ledger.capture("selloff-book"):
        result=run(translation.idle_check())
    dest=HERE/"selloff_book_result.json"
    if dest.exists() and result!=json.loads(dest.read_bytes()):
        raise ValueError("replay drift")
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
