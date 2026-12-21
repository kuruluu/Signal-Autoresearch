import panel_2021
from coverage_2021 import adapter,tr,json,publish
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
import quote_source as q
from collections import Counter
from dividend_quote_audit import parse

ROOT=q.CACHE.parent/'adjacent_2021'


def schedule(check):
    data,report=panel_2021.load(check)
    assert report==json.loads((tr.HERE/'panel_2021_result.json').read_text())
    mod=adapter()
    sectors,_,_,events,_=mod.load(check)
    skip={r['old_symbol'] for (k,_),r in events.items() if k=='name_changes' and
          r['old_symbol'] in sectors and mod.src.ASOF<r['process_date']<=mod.src.LAST}
    assert len(skip)==2
    days,_,eligible=data[:3]
    plan={}
    for day,groups in sorted(eligible.items()):
        names=[]
        for group in groups.values():
            names.extend(sorted(set(group)-skip,key=lambda s:q.src.digest((day+'|'+s).encode()))[:4])
        assert len(set(names))==len(names)==44
        plan[day]=[days[days.index(day)+1],sorted(names)]
    assert len(plan)==50
    return data,plan


def params(day,names):
    if not '2021-01-04'<=day<='2021-12-31' or len(names)!=44 or names!=sorted(set(names)):
        raise ValueError('scope')
    end=datetime.fromisoformat(day+'T09:35:00').replace(tzinfo=q.ZONE).astimezone(timezone.utc)
    fmt='%Y-%m-%dT%H:%M:%SZ'
    return dict(symbols=','.join(names),feed='sip',asof='-',sort='asc',limit=10000,
                start=(end-timedelta(seconds=10)).strftime(fmt),end=end.strftime(fmt))


def collect(check,fetch=False):
    data,plan=schedule(check)
    ROOT.mkdir(exist_ok=True,parents=True)
    raw=json.dumps(plan,sort_keys=True).encode()
    path=ROOT/'plan.json'
    if fetch and not path.exists():
        q.src.store(path,raw)
    assert path.read_bytes()==raw
    client=q.src.Alpaca() if fetch else None
    pins=[]
    counts=Counter()
    blocks={}
    for day,(nextday,names) in plan.items():
        for d in (day,nextday):
            check()
            assert d not in blocks
            args=params(d,names)
            with patch.object(q,'SYMBOLS',names),patch.object(q,'CACHE',ROOT),patch.object(q,'params',return_value=args):
                _,pin=q.snapshot(d,client)
            pins.append(pin)
            blocks[d]=json.loads((ROOT/(d+'.json')).read_bytes())['block']
            for block in blocks[d].values():
                status,_=parse(d,block)
                assert status==block['status']
                counts[status]+=1
    check()
    audit=dict(plan=q.src.digest(raw),quotes=q.src.digest(''.join(pins).encode()),counts=dict(counts),promotion=False)
    return data,plan,blocks,audit


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    check=tr.idle_check()
    check()
    publish(tr.HERE/'adjacent_quote_result.json',collect(check,True)[3])
