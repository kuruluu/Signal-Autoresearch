"""Paired attribution of previously simulated orders. No new trading decisions."""
import csv
import json
from collections import defaultdict
from pathlib import Path
from ledger import ROOT
import range_2022_source as source

def read(folder,book,sector):
    def rows(kind):
        with (folder/(book['id']+'.'+kind+'.csv')).open() as stream:
            return list(csv.DictReader(stream))
    matches={m['entry_id']:m for m in rows('matches')}
    by={}
    for r in rows('orders'):
        if r['side']!='buy':
            continue
        key=r['decision'],sector[r['symbol']]
        assert key not in by
        match=matches.get(r['id'])
        assert bool(match)==bool(int(r['filled']))
        by[key]=(r['symbol'],float(match['net_pnl']) if match else 0.,bool(match))
    assert abs(sum(v[1] for v in by.values())+10000-book['ending'])<1e-6
    return by

def report(folder):
    books={v['id'].split('-',1)[1]:v for v in json.loads((folder/'index.json').read_text())['books']}
    result={}
    for year,sector in [('2022',source.roster(False)),('2023',source.original.roster())]:
        for lag in ('1','2'):
            base,full=[read(folder,books[f'{year}_{k}_5_{lag}'],sector) for k in ('base','full')]
            groups=defaultdict(list)
            dates=defaultdict(float)
            for key in sorted(set(base)|set(full)):
                old,p,a=base.get(key,(None,0,False))
                new,q,b=full.get(key,(None,0,False))
                kind='incomplete' if not old or not new else 'unchanged' if old==new else 'switch' if a and b else 'miss'
                groups[kind].append(q-p)
                if kind=='switch':
                    dates[key[0]]+=q-p
            result[year+'_'+lag]={k:dict(count=len(v),positive=sum(x>0 for x in v),delta=round(sum(v),2)) for k,v in groups.items()}
            result[year+'_'+lag]['switch_dates']=[len(dates),sum(x>0 for x in dates.values())]
    return result

if __name__=='__main__':
    a,b=[report(ROOT/f) for f in ('impact_book-tmptxd0ockm','impact_book_replay-tmp7h1tcqf3')]
    assert a==b
    print(a)
    Path(__file__).with_name('impact_switch_result.json').write_text(json.dumps(a,indent=2)+'\n')
