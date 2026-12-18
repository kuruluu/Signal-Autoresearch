"""Fixed-order deletion diagnostics. No reranking or reallocation."""
import csv
import json
from collections import Counter
from pathlib import Path
from ledger import ROOT

def report(folder):
    books=json.loads((folder/'index.json').read_text())['books']
    out={}
    for y in ('2022','2023'):
        dates=Counter()
        names=Counter()
        for b in books:
            key=b['id'].split('-')[1]
            if key not in (y+'_full_5_1',y+'_base_5_1'):
                continue
            sign=1 if 'full' in key else -1
            with (folder/(b['id']+'.matches.csv')).open() as stream:
                for row in csv.DictReader(stream):
                    value=float(row['net_pnl'])*sign
                    names[row['symbol']]+=value
                    dates[row['entry']]+=value
        ref=json.loads(Path(__file__).with_name('impact_book_result.json').read_text())[y]['books']['1_5']
        delta=sum(dates.values())
        assert abs(delta-ref['full']['ending']+ref['base']['ending'])<1e-6
        def omit(counter,n):
            return round(delta-sum(sorted(counter.values(),reverse=True)[:n]),2)
        out[y]=dict(delta=round(delta,2),positive_dates=sum(x>0 for x in dates.values()),
                    days=len(dates),omit_best_date=omit(dates,1),omit_best_three=omit(dates,3),
                    omit_best_name=omit(names,1),omit_best_three_names=omit(names,3))
    return out

if __name__=='__main__':
    a,b=[report(max(ROOT.glob(prefix+'*'),key=lambda f:f.stat().st_mtime))
         for prefix in ('impact_book-','impact_book_replay-')]
    assert a==b
    print(a)
    Path(__file__).with_name('impact_book_influence_result.json').write_text(json.dumps(a,indent=2)+'\n')
