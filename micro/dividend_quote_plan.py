"""Freeze literal symbols and dates locally before accessing quote data."""
from collections import defaultdict
import json
import dividend_payment as study
import quote_source as q
tr=study.tr
ROOT=q.CACHE.parent/'dividend_quotes'


def run(check):
    check()
    days,bars,eligible,_,_,roster,events=study.population(check)
    pairs=[]
    schedule=defaultdict(set)
    for i,s,peers in study.matched(days,bars,eligible,roster,events,check):
        prior,after=days[i-4],days[i+1]
        if prior<'2023':
            continue
        assert prior<days[i]<after<'2024'
        pairs.append([days[i],prior,after,s,peers[0]])
        for day in (prior,after):
            schedule[day].update([s,peers[0]])
    slots=[d for i,d in enumerate(days[:-6]) if days[i-4]>='2023' and d>='2023']
    assert len(pairs)==len(set((r[0],r[3]) for r in pairs))
    check()
    return dict(pairs=pairs,slots=slots,schedule={k:sorted(v) for k,v in sorted(schedule.items())})


if __name__=='__main__':
    result=run(tr.idle_check())
    ROOT.mkdir(exist_ok=True)
    path=ROOT/'plan.json'
    raw=json.dumps(result,sort_keys=True).encode()
    if path.exists():
        assert path.read_bytes()==raw
    else:
        q.src.store(path,raw)
    print(q.src.digest(raw),len(result['pairs']),len(result['schedule']),max(map(len,result['schedule'].values())))
