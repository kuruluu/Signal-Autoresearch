"""Expand only price references. Reconstruct delay independently from FIFO lots."""
import csv,json
from fill_attribution import ROOT
from retry_price import summarize

def read(folder):
    base=json.loads((ROOT/'retry_price_result.json').read_text())
    prices={}
    scheduled={'2020-07-22'}
    books={}
    for p in folder.glob('*.orders.csv'):
        if 'SPY' in p.name:
            continue
        key=p.name[4:-11]
        if key in base:
            books[key]=p
        with p.open() as f:
            for row in csv.DictReader(f):
                d,s=row['session'],row['symbol']
                assert '2020-07-22'<=d<='2023-12-06'
                if key in base and row['side']=='sell':
                    scheduled.add(d)
                entry=prices.setdefault((d,s),{})
                px=float(row['open'])
                assert entry.setdefault('all',px)==px>0
                if key in base:
                    entry['primary']=px
    calendar=sorted(scheduled)
    assert len(calendar)==171 and len(books)==32
    result={}
    for k,p in sorted(books.items()):
        lots={}
        with p.with_suffix('').with_suffix('.matches.csv').open() as f:
            for row in csv.DictReader(f):
                session=5*calendar.index(row['exit'])-int(row['sessions'])
                if session%5:
                    d=calendar[session//5]
                    assert d<row['entry']<calendar[session//5+1]
                    key=(row['entry_id'],row['symbol'],d,float(row['buy_price']))
                    lots[key]=lots.get(key,0)+int(row['shares'])
        def assess(source):
            return summarize([(qty,px,prices.get((d,s),{}).get(source),False)
                              for (_,s,d,px),qty in lots.items()])
        original=assess('primary')
        assert original==base[k]['total']
        result[k]=assess('all')
        assert result[k]['coverage']>=original['coverage']
    return result

if __name__=='__main__':
    copies=[read(p) for p in sorted((ROOT/'state/ledgers').glob('translation-*'))]
    assert copies and all(v==copies[0] for v in copies)
    out=copies[0]
    base=json.loads((ROOT/'retry_price_result.json').read_text())
    dest=ROOT/'retry_reference_result.json'
    if dest.exists():
        assert json.loads(dest.read_text())==out
    else:
        dest.write_text(json.dumps(out,indent=2)+'\n')
    print(min(v['coverage'] for v in out.values()),sum(v['usd']>0 for v in out.values()))
    print([k for k,v in out.items() if (v['usd']>0)!=(base[k]['total']['usd']>0)])
    for k,v in out.items():
        if 'buffered-15' in k: print(k,v['coverage'],v['usd'])
