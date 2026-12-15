"""Freeze only the 2022 retrospective transfer universe, without quote requests."""
from collections import defaultdict
import json
import dividend_transfer as transfer
import quote_source as q

ROOT=q.CACHE.parent/'stock_quote_transfer_2022'


def plan(check):
    days,bars,eligible,_,roster,events=transfer.population(check)
    pairs=[]
    schedule=defaultdict(set)
    for i,s,peers in transfer.act.study.matched(days,bars,eligible,roster,events,check):
        a,d,b=days[i-4],days[i],days[i+1]
        if a<'2022-01-03':
            continue
        assert '2022-01-03'<=a<d<b<='2022-12-30' and s!=peers[0]
        pairs.append([d,a,b,s,peers[0]])
        for day in (a,b):
            schedule[day].update((s,peers[0]))
    assert pairs and len({(d,s) for d,_,_,s,_ in pairs})==len(pairs)
    return dict(pairs=pairs,schedule={k:sorted(v) for k,v in schedule.items()},
                slots=[d for d in days if '2022-01-03'<=d<='2022-12-30'])


if __name__=='__main__':
    check=transfer.tr.idle_check()
    check()
    p=plan(check)
    check()
    raw=json.dumps(p,sort_keys=True).encode()
    ROOT.mkdir(exist_ok=True)
    path=ROOT/'plan.json'
    if path.exists():
        assert path.read_bytes()==raw
    else:
        q.src.store(path,raw)
    print(q.src.digest(raw),len(p['pairs']),len(p['schedule']),max(map(len,p['schedule'].values())))
