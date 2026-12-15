"""Time extension of the stock activity tests. No parameter changes."""
import json
from pathlib import Path
from collections import Counter
import numpy as np
import stock_activity as study
import stock_q4_source as source

sr=study.sr
PIN="a1a83b5f408b2731634757c7ff1101e8bbdad78f50fa8ba82e3421a33baae980"


def extension(check):
    check()
    old,frozen,extra=sr.inputs(True)
    days,bars,eligible,cash,structural=old
    check()
    sectors=source.original.roster()
    rows,events,h=source.fetch()
    if h!=PIN or set(sectors)-set(rows)!={"FRC","SIVB"}:
        raise ValueError("extension data drift")
    spy=sr.coverage.SPY.read_bytes()
    if source.original.digest(spy)!=sr.coverage.SPY_SHA:
        raise ValueError("benchmark drift")
    more=sorted(d for d in json.loads(spy)["opens"] if source.src.FIRST<=d<=source.src.LAST)
    if more[0]<=days[-1] or more[0]!=source.src.FIRST:
        raise ValueError("overlap")
    for symbol,records in rows.items():
        dates=[r["t"][:10] for r in records]
        if dates!=sorted(set(dates)) or set(dates)-set(more):
            raise ValueError("extension calendar")
        bars[symbol].update(zip(dates,records))
    changes={}
    for group in source.original.groups(sectors):
        original,_=source.original.batch(group,"actions")
        for r in original.get("name_changes",[]):
            if source.original.ASOF<r["process_date"]<=source.original.LAST:
                changes[r["new_symbol"]]=r
    if set(changes)!={"COR","EG","FI","RVTY"}:
        raise ValueError("prior name changes")
    successors=0
    for (kind,_),r in events.items():
        date=r.get("ex_date") or r.get("effective_date")
        if date not in days+more or kind=="name_changes":
            raise ValueError("unexpected action")
        if kind=="cash_dividends" and r["symbol"] not in sectors:
            c=changes[r["symbol"]]
            if not r["cusip"] or not r["cusip"]==c["old_cusip"]==c["new_cusip"]:
                raise ValueError("unverified successor")
            successors+=1
    events.update({("name_changes",c["id"]):c for c in changes.values()})
    new_cash,new_struct=sr.actions(sectors,events)
    prior_added=0
    for symbol,div in new_cash.items():
        prior_added+=sum(d<=days[-1] for d in div)
        if cash[symbol].keys() & div.keys():
            raise ValueError("overlapping dividends")
        cash[symbol].update(div)
    for symbol,acts in new_struct.items():
        structural[symbol].extend(acts)
    extended,_=sr.coverage.eligibility(days+more,sectors,bars)
    if {d:extended[d] for d in eligible}!=eligible:
        raise ValueError("changed original eligibility")
    check()
    report=dict(quarter_hash=h,history_hash=frozen["input_digest"],**extra,
                prior_added=prior_added,missing_symbols=2,successor_dividends=successors,
                actions=dict(Counter(k for k,_ in events if k!="name_changes")),
                earlier_formation_dates_verified=len(eligible),sessions=len(more))
    return (days+more,bars,extended,cash,structural),report


def run(check):
    data,report=extension(check)
    old_days=[d for d in data[0] if d<source.src.FIRST]
    prior,old_reasons,_=study.evaluate((old_days,*data[1:]),"2023-01-03",check)
    results,reasons,groups=study.evaluate(data,source.src.FIRST,check)
    check()
    if len(groups)!=11 or len(results)!=12:
        raise ValueError("incomplete extension")
    # Diagnostic after seeing the quarter. Allow at least 30 calendar days for
    # delayed cash actions. This does not guarantee complete coverage.
    from datetime import date
    days=data[0]
    exits=days[days.index(source.src.FIRST)+6::5]
    early=[r for r,d in zip(results,exits) if (date.fromisoformat(days[-1])-date.fromisoformat(d)).days>=30]
    return dict(**report,early_dates=len(early),early_end=exits[len(early)-1],
                early_sensitivity=study.summarize(np.array(early)),corrected_prior=study.summarize(np.array(prior)),prior_outcomes=dict(old_reasons),dates=len(results),groups=len(groups),outcomes=dict(reasons),
                studies=study.summarize(np.array(results)),promotion=False)


if __name__=="__main__":
    r=run(study.translation.idle_check())
    path=Path(__file__).with_name("stock_q4_result.json")
    old=json.loads(path.read_bytes()) if path.exists() else {}
    if any(r.get(k)!=v for k,v in old.items()):
        raise ValueError("replay drift")
    path.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(r)
