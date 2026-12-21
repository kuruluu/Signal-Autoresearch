"""Count delayed buy dollars from archived matches. No new simulation."""
import csv,json,math
from fill_attribution import ROOT,POLICIES

def read(folder):
    files=[f for f in folder.glob('*.orders.csv') if any('-'+p+'-' in f.name for p in POLICIES)
           and f.name.endswith(('-5bp.orders.csv','-15bp.orders.csv'))]
    assert len(files)==32
    books={}
    dates={'2020-07-22'}
    for path in sorted(files):
        with path.open() as f:
            orders={r['id']:r for r in csv.DictReader(f)}
        dates.update(r['session'] for r in orders.values() if r['side']=='sell')
        books[path]=orders
    dates=sorted(dates)
    assert len(dates)==171 and dates[0]=='2020-07-22' and dates[-1]=='2023-12-06'
    result={}
    for path,orders in books.items():
        buckets=[0.]*5
        with path.with_suffix('').with_suffix('.matches.csv').open() as f:
            for r in csv.DictReader(f):
                entry,exit=r['entry'],r['exit']
                assert exit in dates and entry==orders[r['entry_id']]['session']
                lag=(-int(r['sessions']))%5
                assert (lag==0)==(entry in dates)
                assert 5*dates.index(exit)-int(r['sessions'])==5*sum(d<entry for d in dates)-(5 if lag else 0)+lag
                buckets[lag]+=int(r['shares'])*float(r['buy_price'])
        total=math.fsum(float(r['notional']) for r in orders.values() if r['side']=='buy')
        assert abs(total-sum(buckets))<1e-5
        result[path.name[4:-11]]=dict(usd=[round(v,2) for v in buckets],late_fraction=round(1-buckets[0]/total,6))
    return result

if __name__=='__main__':
    copies=[read(p) for p in sorted((ROOT/'state/ledgers').glob('translation-*'))]
    assert copies and all(v==copies[0] for v in copies)
    result=copies[0]
    dest=ROOT/'retry_breadth_result.json'
    if dest.exists():
        assert json.loads(dest.read_text())==result
    else:
        dest.write_text(json.dumps(result,indent=2)+'\n')
    print(min(v['late_fraction'] for v in result.values()),max(v['late_fraction'] for v in result.values()))
    for k,v in result.items():
        if 'buffered-15' in k: print(k,v)
