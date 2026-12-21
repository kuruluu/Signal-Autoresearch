from continuity_2021 import adapter,tr,json,publish,prior,names,Counter,defaultdict
import re
from decimal import Decimal


def canonical(s):
    return re.sub(r'(incorporated|inc|corporation|corp|plc|limited|ltd|company|cos|co)$','',s)


def classify(rows):
    rates={Decimal(str(r['rate'])) for r in rows}
    dates={r.get('payable_date') for r in rows}
    if not all(dates):
        return 'missing_payment'
    return ('same' if len(rates)==1 else 'different')+'_rate_'+('same' if len(dates)==1 else 'different')+'_payment'


def controls():
    a=dict(rate='0.10',payable_date='2021-01-12')
    assert classify([a,dict(a,rate=.1)])=='same_rate_same_payment'
    assert classify([a,dict(a,rate=.2)])=='different_rate_same_payment'
    assert classify([a,dict(a,payable_date=None)])=='missing_payment'


def run():
    check=tr.idle_check()
    check()
    mod=adapter()
    sectors,days,bars,events,pin=mod.load(check)
    ref=json.loads((tr.HERE/'continuity_2021_result.json').read_text())
    assert pin==ref['pins'][0]
    prior.roster(False)
    old,new=names(mod.src.ROOT),names(prior.src.ROOT)
    aliases={r['new_symbol']:(r['old_symbol'],r['process_date']) for (k,_),r in events.items()
             if k=='name_changes' and r['old_symbol'] in sectors and mod.src.ASOF<r['process_date']<=days[-1]}
    known=set()
    cash=defaultdict(list)
    for (k,_),r in events.items():
        d=r.get('ex_date') or r.get('effective_date')
        if k=='name_changes' or not d or not mod.src.ASOF<=d<=days[-1]:
            continue
        s=r.get('symbol') or r.get('acquiree_symbol') or r.get('source_symbol')
        if s in aliases and d>=aliases[s][1]:
            s=aliases[s][0]
        if s not in sectors:
            continue
        if r.get('cusip') or r.get('acquiree_cusip') or r.get('source_cusip'):
            known.add(s)
        if k=='cash_dividends':
            cash[s,d].append(r)
    missing=set(sectors)-known
    assert len(missing)==96
    labels=Counter()
    for s in sorted(missing):
        if s not in new:
            print('absent',s)
            labels['absent']+=1
        elif old[s]==new[s]:
            labels['same']+=1
        elif canonical(old[s])==canonical(new[s]):
            labels['suffix']+=1
        else:
            labels['other']+=1
            print(s,old[s],new[s])
    dup={k:v for k,v in cash.items() if len(v)>1}
    assert all(len({r['id'] for r in v})==len(v) for v in dup.values())
    counts=Counter(classify(v) for v in dup.values())
    print(labels,counts)
    check()
    publish(tr.HERE/'cash_check_2021_result.json',dict(source=pin,names=dict(labels),cash_groups=len(cash),
        duplicate_groups=len(dup),affected=len({s for s,d in dup}),classes=dict(counts),
        during_2021=sum(d.startswith('2021') for s,d in dup),promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    run()
