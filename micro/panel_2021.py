from cash_check_2021 import adapter,tr,json,publish,Counter,defaultdict
import math


def load(check):
    check()
    mod=adapter()
    sectors,days,bars,events,pin=mod.load(check)
    ref=json.loads((tr.HERE/'cash_check_2021_result.json').read_text())
    assert pin==ref['source']
    aliases={r['new_symbol']:(r['old_symbol'],r['process_date']) for (k,_),r in events.items()
             if k=='name_changes' and r['old_symbol'] in sectors and mod.src.ASOF<r['process_date']<=days[-1]}
    assert len(aliases)==2
    cash=defaultdict(dict)
    structural=defaultdict(list)
    dividends=defaultdict(list)
    for (k,_),r in events.items():
        d=r.get('ex_date') or r.get('effective_date')
        if k=='name_changes' or not d or not mod.src.ASOF<=d<=days[-1]:
            continue
        s=r.get('symbol') or r.get('acquiree_symbol') or r.get('source_symbol')
        if s in aliases:
            if d<aliases[s][1]:
                continue
            s=aliases[s][0]
        if s not in sectors:
            continue
        if k=='cash_dividends':
            dividends[s,d].append(r)
        else:
            structural[s].append((d,r['process_date'],k))
    assert sum(len(v)>1 for v in dividends.values())==ref['duplicate_groups']
    for (s,d),v in dividends.items():
        rows=sorted(v,key=lambda r:r['process_date'])
        rate=float(rows[0]['rate'])
        if len(rows)==1 and math.isfinite(rate) and rate>0:
            cash[s][d]=rate
        else:
            idx=int(len(rows)>1 and math.isfinite(rate) and rate>0)
            structural[s].append((d,rows[idx]['process_date'],'ambiguous cash'))
    for s,b in bars.items():
        bars[s]={d:r for d,r in b.items() if mod.coverage.usable(r)}
    eligible={}
    counts=Counter()
    for i in range(days.index('2021-01-04'),len(days)-6,5):
        check()
        groups=defaultdict(list)
        day=days[i]
        for s,sector in sectors.items():
            b=bars[s]
            if any(d not in b for d in days[i-251:i+1]):
                counts['history']+=1
            elif b[day]['c']<5 or sum(b[d]['c']*b[d]['v'] for d in days[i-20:i])<20e6:
                counts['liquidity']+=1
            elif any(days[i-21]<d<=day and post<=day for d,post,_ in structural[s]):
                counts['structural']+=1
            else:
                groups[sector].append(s)
                if days[i+1] not in b or days[i+6] not in b:
                    counts['missing_price']+=1
                elif any(days[i+1]<d<=days[i+6] for d,_,_ in structural[s]):
                    counts['cross_event']+=1
        assert len(groups)==11 and min(map(len,groups.values()))>=5
        eligible[day]=dict(groups)
    sizes=[len(g) for v in eligible.values() for g in v.values()]
    assert sum(sizes)+sum(counts[k] for k in ['history','liquidity','structural'])==len(eligible)*505
    report=dict(dates=len(eligible),minimum_sector=min(sizes),observations=sum(sizes),counts=dict(counts),promotion=False)
    return (days,bars,eligible,cash,structural),report


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    check=tr.idle_check()
    _,report=load(check)
    check()
    publish(tr.HERE/'panel_2021_result.json',report)
