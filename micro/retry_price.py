"""Delayed buy price differences on existing simulation ledger only."""
import csv,json
from bisect import bisect_right
from fill_attribution import ROOT,POLICIES

def summarize(rows):
    matched=[(q,p,o) for q,p,o,_ in rows if o is not None]
    actual=sum(q*p for q,p,_ in matched)
    reference=sum(q*o for q,_,o in matched)
    missing=sum(q*p for q,p,o,_ in rows if o is None)
    diff=actual-reference
    return dict(count=len(rows),matched=len(matched),coverage=round(actual/(actual+missing),6) if rows else None,
        usd=round(diff,2),bp=round(1e4*diff/reference,2) if reference else None,
        unmatched_usd=round(missing,2),offset_bp=round(-1e4*diff/missing,2) if missing else None)

def read(folder):
    archive=json.loads((ROOT/'retry_breadth_result.json').read_text())
    files={p.name[4:-11]:p for p in folder.glob('*.orders.csv') if p.name[4:-11] in archive}
    assert len(files)==len(archive)==32
    schedules={'2020-07-22'}
    prices={}
    books={}
    for k,path in files.items():
        with path.open() as f:
            books[k]=list(csv.DictReader(f))
        for row in books[k]:
            d,s=row['session'],row['symbol']
            assert '2020-07-22'<=d<='2023-12-06'
            if row['side']=='sell':
                schedules.add(d)
            px=float(row['open'])
            assert prices.setdefault((d,s),px)==px>0
    dates=sorted(schedules)
    assert len(dates)==171 and dates[-1]=='2023-12-06'
    result={}
    for k,orders in sorted(books.items()):
        late=[]
        missed=set()
        assert [r['session'] for r in orders]==sorted(r['session'] for r in orders)
        for r in orders:
            if r['side']!='buy':
                continue
            d,s=r['session'],r['symbol']
            scheduled=dates[bisect_right(dates,d)-1]
            key=scheduled,s
            if r['status']=='limit_miss':
                missed.add(key)
            elif scheduled<d:
                assert float(r['price'])==prices[d,s]
                late.append((int(r['filled']),float(r['price']),prices.get(key),key in missed))
        assert abs(sum(q*p for q,p,_,_ in late)-sum(archive[k]['usd'][1:]))<.03
        result[k]=dict(total=summarize(late),miss=summarize([x for x in late if x[-1]]),
                       other=summarize([x for x in late if not x[-1]]))
    return result

if __name__=='__main__':
    assert summarize([(2,101,100,False),(1,100,None,False)])['offset_bp']==-200
    assert summarize([(1,95,100,True)])['bp']==-500
    copies=[read(p) for p in sorted((ROOT/'state/ledgers').glob('translation-*'))]
    assert copies and all(v==copies[0] for v in copies)
    out=copies[0]
    dest=ROOT/'retry_price_result.json'
    if dest.exists():
        assert json.loads(dest.read_text())==out
    else:
        dest.write_text(json.dumps(out,indent=2)+'\n')
    print(min(v['total']['coverage'] for v in out.values()),sum(v['total']['usd']>0 for v in out.values()))
    for k,v in out.items():
        if 'buffered-15' in k: print(k,v['total'],v['miss']['usd'],v['other']['usd'])
