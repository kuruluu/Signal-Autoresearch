"""Two outcome-free diagnostics. No trading or inference."""
import json
import random
from pathlib import Path
import numpy as np
from formula import ranks
from source_purchase_v2 import PIN,src,digest

def recurrence(events,year):
    months={(int(d[5:7]),i) for d,_,i in events if d[:4]==year}
    hits=[(d,i) for d,_,i in events if d[:4]==year and int(d[5:7])>=3
          and any((int(d[5:7])-k,i) in months for k in (1,2))]
    n=len(hits)
    firms=len(set(i for _,i in hits))
    dates=len(set(d for d,_ in hits))
    return dict(events=n,issuers=firms,dates=dates,blocked=n<75 or firms<40 or dates<50)

def precision(n):
    rng=random.Random(1775)
    x=np.arange(n)
    y=np.array([rng.sample(range(n),n) for _ in range(5000)])
    legacy=ranks(ranks(x)*ranks(y))
    exact=ranks((2*x+1-n)*(2*y+1-n))
    changed=legacy!=exact
    # Independent tie counting on the first 100 permutations.
    for row,ref in zip(y[:100],exact):
        p=[(2*i+1-n)*(2*int(j)+1-n) for i,j in enumerate(row)]
        assert list(ref)==[(sorted(p).index(v)+p.count(v)/2)/n-.5 for v in p]
    return dict(trials=len(y),affected=int(changed.any(1).sum()),cells=int(changed.sum()),
                max_rank_shift=round(float(abs(legacy-exact).max()*n),2))

def run():
    archive=json.loads(src.CACHE.read_text())
    assert digest(archive)==PIN
    toy=[('2022-01-01','A',1),('2022-03-01','A',1),('2022-06-01','A',1),('2022-06-03','A',1)]
    assert recurrence(toy,'2022')['events']==1
    coverage={k:recurrence(archive['events'],k) for k in ('2022','2023')}
    ties={str(n):precision(n) for n in (8,9,10)}
    assert ties['8']['affected']==0 and ties['9']['affected']>0
    return dict(cycle4=coverage,digest=PIN,cycle5=ties,promotion=False)

if __name__=='__main__':
    out=run()
    dest=Path(__file__).with_name('coverage_precision_result.json')
    if dest.exists():
        assert json.loads(dest.read_text())==out
    else:
        dest.write_text(json.dumps(out,indent=2)+'\n')
    print(out)
