from collections import defaultdict,Counter
from datetime import date
import math
from coverage_2021 import adapter,tr,json,publish


def run():
    check=tr.idle_check()
    check()
    mod=adapter()
    sectors,days,bars,events,pin=mod.load(check)
    assert pin==json.loads((tr.HERE/'coverage_2021_result.json').read_text())['pin']
    start=mod.src.ASOF
    dates=[d for d in days if d>=start]
    ids=defaultdict(set)
    owners=defaultdict(set)
    mergers=defaultdict(list)
    changes={}
    for (k,_),r in events.items():
        if k=='name_changes' and start<r['process_date']<=dates[-1] and r['old_symbol'] in sectors:
            assert r['old_cusip'] and r['old_cusip']==r['new_cusip']
            assert r['new_symbol'] not in sectors and r['new_symbol'] not in changes
            changes[r['new_symbol']]=(r['old_symbol'],r['process_date'])
    for (k,_),r in events.items():
        if k=='name_changes':
            continue
        d=r.get('ex_date') or r.get('effective_date')
        if not d or not start<=d<=dates[-1]:
            continue
        s=r.get('symbol') or r.get('acquiree_symbol') or r.get('source_symbol')
        if s in changes and d>=changes[s][1]:
            s=changes[s][0]
        if s not in sectors:
            continue
        if k.endswith('mergers'):
            mergers[s].append(d)
        ident=r.get('cusip') or r.get('acquiree_cusip') or r.get('source_cusip')
        if ident:
            ids[s].add(ident)
            owners[ident].add(s)
    client=mod.src.Alpaca()
    raw={}
    pins=[]
    for group in mod.src.groups(set(sectors)|set(changes)):
        check()
        batch,h=mod.src.batch(group,'literal',client)
        pins.append(h)
        for s in group:
            rows=batch.get(s,[])
            raw[s]={r['t'][:10]:r for r in rows}
            assert len(rows)==len(raw[s])
    aliases={old:(new,d) for new,(old,d) in changes.items()}
    counts=Counter()
    for s,b in bars.items():
        for r in b.values():
            if not (all(math.isfinite(r[k]) and r[k]>0 for k in ('o','h','l','c','v'))
                    and r['l']<=min(r['o'],r['c'])<=max(r['o'],r['c'])<=r['h']):
                counts['invalid_bars']+=1
        new,when=aliases.get(s,(s,start))
        diff=[d for d in dates if b.get(d)!=raw[new if d>=when else s].get(d)]
        if diff:
            counts['literal_disagreements']+=len(diff)
            counts['mismatched_names']+=1
            print('literal',s,len(diff),diff[0],diff[-1])
        gap=[d for d in dates if not mod.coverage.usable(b.get(d))]
        if gap:
            terminal=gap==dates[dates.index(gap[0]):]
            matched=any(abs((date.fromisoformat(t)-date.fromisoformat(gap[0])).days)<=3 for t in mergers[s])
            counts['terminal_merger' if terminal and matched else 'review_gap']+=1
            print('gap',s,gap[0],len(gap),terminal,mergers[s])
        if len(ids[s])>1:
            print('multiple',s,len(ids[s]))
    counts.update(with_id=len(ids)-sum(not v for v in ids.values()),multiple=sum(len(v)>1 for v in ids.values()),
                  shared=sum(len(v)>1 for v in owners.values()),renames=len(changes))
    check()
    publish(tr.HERE/'identity_2021_result.json',dict(source=pin,literal=mod.src.digest(json.dumps(pins).encode()),
            counts=dict(counts),promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
