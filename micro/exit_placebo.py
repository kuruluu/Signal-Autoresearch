import random,statistics
from collections import defaultdict
from exit_price import ROOT,audit,publish

def run(folder):
    books=audit(folder,'15',True)
    selected=books['select']
    by_q=defaultdict(list)
    counts=defaultdict(int)
    by_day=defaultdict(lambda:[[],[]])
    for key,(bp,_) in books['blanket'].items():
        d=key[0]
        q=d[:4],(int(d[5:7])-1)//3
        by_q[q].append(bp)
        counts[q]+=int(key in selected)
        by_day[d][int(key in selected)].append(bp)
    pairs=[statistics.mean(b)-statistics.mean(a) for a,b in by_day.values() if a and b]
    observed=statistics.mean(bp for bp,_ in selected.values())
    rng=random.Random(819)
    groups=[(xs,counts[q]) for q,xs in sorted(by_q.items())]
    draws=[sum(sum(rng.sample(xs,n)) for xs,n in groups)/len(selected) for _ in range(20000)]
    return dict(observed=observed,random_mean=statistics.mean(draws),
                tail=(1+sum(x>=observed-1e-10 for x in draws))/20001,
                movable=sum(n for xs,n in groups if n<len(xs)),
                paired_dates=len(pairs),paired_mean=statistics.mean(pairs) if pairs else None,
                promotion=False)

if __name__=='__main__':
    out=run(next((ROOT/'state/ledgers').glob('delayed_exit-*')))
    publish(ROOT/'exit_placebo_result.json',out)
    print(out)
