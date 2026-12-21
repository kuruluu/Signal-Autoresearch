import csv
from collections import defaultdict,Counter
from coverage_2021 import adapter,tr,json,publish,prior


def names(root):
    with (root/'roster.csv').open(encoding='utf-8') as f:
        return {r['Symbol']:''.join(c for c in r['Name'].casefold() if c.isalnum()) for r in csv.DictReader(f)}


def run():
    check=tr.idle_check()
    check()
    mod=adapter()
    sectors,days,bars,events,pin=mod.load(check)
    assert pin==json.loads((tr.HERE/'identity_2021_result.json').read_text())['source']
    prior.roster(False)
    old,new=names(mod.src.ROOT),names(prior.src.ROOT)
    changes={r['new_symbol']:(r['old_symbol'],r['process_date']) for (k,_),r in events.items()
             if k=='name_changes' and r['old_symbol'] in sectors and mod.src.ASOF<r['process_date']<=days[-1]}
    records=defaultdict(list)
    for (k,_),r in events.items():
        d=r.get('ex_date') or r.get('effective_date')
        if k=='name_changes' or not d or not mod.src.ASOF<=d<=days[-1]:
            continue
        s=r.get('symbol') or r.get('acquiree_symbol') or r.get('source_symbol')
        if s in changes and d>=changes[s][1]:
            s=changes[s][0]
        ident=r.get('cusip') or r.get('acquiree_cusip') or r.get('source_cusip')
        if s in sectors and ident:
            records[s].append((d,k,ident))
    missing=set(sectors)-set(records)
    assert len(missing)==96
    labels=Counter('absent' if s not in new else 'same' if old[s]==new[s] else 'different' for s in missing)
    print('review',sorted(s for s in missing if old[s]!=new.get(s)))
    counts=Counter()
    for s,rows in sorted(records.items()):
        ids={}
        seq=[]
        for d,k,v in sorted(rows):
            if not seq or seq[-1][-1]!=ids.get(v):
                seq.append((d,k,ids.setdefault(v,len(ids))))
        if len(ids)>1:
            counts['reversion' if len(seq)>len(ids) else 'one_way']+=1
            print(s,seq)
    assert sum(counts.values())==7
    check()
    client=mod.src.Alpaca()
    raw,bpin=mod.src.batch(['BBWI'],'literal',client)
    actions,apin=mod.actions.batch(['BBWI','VSCO'],'actions',client)
    bb={r['t'][:10]:r for r in raw['BBWI']}
    dates=[d for d in days if d>='2021-08-03']
    assert len(dates)==106
    usable=mod.coverage.usable
    matched=sum(bool(usable(bb.get(d))) and not usable(bars['LB'].get(d)) for d in dates)
    print('successor',matched,'roster',new.get('BBWI'),list(actions))
    check()
    publish(tr.HERE/'continuity_2021_result.json',dict(names=dict(labels),transitions=dict(counts),
            successor_usable=matched,successor_in_october='BBWI' in new,pins=[pin,bpin,apin,prior.HASH],promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
