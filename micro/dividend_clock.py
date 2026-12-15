"""Metadata-only audit of cash timing on previously pinned stock panels."""
import json
from bisect import bisect_right
from collections import Counter
import stock_q4 as q
import translation as tr


def decision(days,i,posted):
    return max(i,bisect_right(days,posted))


def run(check):
    check()
    assert [decision(['a','b','c'],1,k) for k in 'abc']==[1,2,3]
    (days,_,eligible,cash,_),meta=q.extension(check)
    assert meta['prior_added']==85 and days[-1]<'2024'
    roster=q.source.original.roster()
    _,_,_,events,_=q.sr.coverage.load()
    events,_=q.sr.reconcile(events)
    check()
    _,late,h=q.source.fetch()
    assert h==q.PIN and not events.keys()&late.keys()
    events.update(late)
    rows=[r for (kind,_),r in events.items() if kind=='cash_dividends'
          and '2023-01-01'<=r['ex_date']<='2023-11-30']
    counts=Counter((r['symbol'],r['ex_date']) for r in rows)
    reasons=Counter()
    lag=Counter()
    names=set()
    dates=Counter()
    for r in rows:
        s,d=r['symbol'],r['ex_date']
        if s not in roster:
            reasons['alias']+=1
        elif r['special'] or r['foreign']:
            reasons['nonstandard']+=1
        elif counts[s,d]!=1 or cash.get(s,{}).get(d)!=float(r['rate']) or d not in days:
            reasons['unmatched']+=1
        else:
            i=days.index(d)
            j=decision(days,i,r['process_date'])
            lag[str(j-i) if j-i<=5 else 'over_five']+=1
            if j-i>5 or j+6>=len(days):
                reasons['late']+=1
            elif s not in eligible[days[j]][roster[s]]:
                reasons['ineligible']+=1
            else:
                assert days[j]>=d and days[j]>r['process_date']
                reasons['usable']+=1
                dates[days[j]]+=1
                names.add(s)
    assert sum(reasons.values())==len(rows) and sum(lag.values())>0
    timely=1-lag['over_five']/sum(lag.values())
    check()
    return dict(records=len(rows),counts=dict(reasons),lag=dict(lag),timely=timely,
                issuers=len(names),dates=len(dates),peak=max(dates.values(),default=0),
                feasible=len(names)>=200 and len(dates)>=100 and timely>=.8)


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_clock_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
