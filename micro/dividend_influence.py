"""Aggregate concentration diagnostics, leaving all parent gates intact."""
from collections import defaultdict
import json
import numpy as np
import dividend_transfer as transfer
tr=transfer.tr


def describe(rows):
    dates=defaultdict(list)
    months=defaultdict(list)
    symbols=defaultdict(list)
    seen=set()
    for day,s,p,gap in rows:
        assert (day,s,p) not in seen and s!=p
        seen.add((day,s,p))
        dates[day].append(np.nan if gap is None else gap)
        if gap is not None:
            months[day[:7]].append(gap)
            symbols[s].append(gap)
            symbols[p].append(gap)
    assert all(len(x)%3==0 for x in dates.values())
    all_gaps=np.concatenate(list(dates.values()))
    x=np.sort(all_gaps[np.isfinite(all_gaps)])
    n=len(x)
    total=x.sum()
    def drop(days):
        cut=np.concatenate([dates[d] for d in days])
        return float((total-np.nansum(cut))/(n-np.isfinite(cut).sum()))
    def largest(groups):
        return float(max((total-sum(v))/(n-len(v)) for v in groups.values()))
    busy=sorted(dates,key=lambda d:(-len(dates[d]),d))[:5]
    worst=sorted(dates,key=lambda d:(np.nansum(dates[d]),d))[:5]
    def sign(fill):
        return float(np.mean([np.nan_to_num(np.sign(v),nan=fill).mean() for v in dates.values()]))
    neg=x[x<0]
    pos=x[x>0]
    assert abs((neg.sum()+pos.sum())/n-x.mean())<1e-12
    return dict(observed=n,missing=len(rows)-n,days=len(dates),mean=float(x.mean()),
        median=float(np.median(x)),trimmed=float(x[n//20:-(n//20)].mean()),
        omit_lowest=float(x[n//100:].mean()),negative_fraction=len(neg)/n,
        positive_fraction=len(pos)/n,negative_mean=float(neg.mean()),positive_mean=float(pos.mean()),
        pair_sign=float(np.sign(x).mean()),date_sign_bounds=[sign(-1.),sign(1.)],
        date_mean=float(np.mean([np.nanmean(v) for v in dates.values() if np.isfinite(v).any()])),
        omit_busy=drop(busy),omit_worst=drop(worst),max_month_omission=largest(months),
        max_symbol_omission=largest(symbols))


def run(check):
    rows={'2022':[],'2023':[]}
    def trace(day,s,p,gap):
        rows[day[:4]].append((day,s,p,gap))
    old=transfer.run(check,trace)
    assert old==json.loads((tr.HERE/'dividend_transfer_result.json').read_bytes())
    new=json.loads((tr.HERE/'dividend_activity_result.json').read_bytes())
    check()
    result={k:describe(v) for k,v in rows.items()}
    for year,n,m,d,g,b in [('2022',old['observed'],old['missing'],old['dates'],old['log_gap'],old['upper']),
                           ('2023',4366,new['missing_pairs'],new['active'],new['raw']['log_gap'],new['raw']['bounds'][1])]:
        r=result[year]
        assert (r['observed'],r['missing'],r['days'])==(n,m,d)
        np.testing.assert_allclose([r['mean'],r['date_sign_bounds'][1]],[g,b],rtol=0,atol=1e-12)
    check()
    return result


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_influence_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
