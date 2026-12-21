"""Audit scheduled-open differences on fully observed existing omission ledgers."""
from pathlib import Path
import csv,json,math
from publish_result import publish
ROOT=Path(__file__).resolve().parent

def audit(path):
    index=json.loads((path/'index.json').read_text())
    assert len(index['books'])==32
    result={}
    for book in index['books']:
        def rows(k):
            with (path/(book['id']+'.'+k+'.csv')).open() as f:
                return list(csv.DictReader(f))
        intents=rows('intents')
        buys=[r for r in rows('orders') if r['side']=='buy' and int(r['filled'])]
        def trades(records):
            return sorted((r['symbol'],r['session'],int(r['filled']),float(r['price'])) for r in records if int(r['filled']))
        assert trades(intents)==trades(buys)
        assert all('2020-07-22'<=x['scheduled']<=x['session']<='2023-12-06' for x in intents)
        assert book['intended']==sum(int(x['filled']) for x in buys)+book['expired']
        late=[x for x in intents if int(x['lag']) and int(x['filled'])]
        diff=math.fsum(int(x['filled'])*(float(x['price'])-float(x['scheduled_open'])) for x in late)
        ref=math.fsum(int(x['filled'])*float(x['scheduled_open']) for x in late)
        result[book['id'].split('-',2)[2]]=dict(diff=round(diff,2),bp=round(diff/ref*10000,2),
            expired=book['expired'],intended=book['intended'])
    assert len(result)==32
    return result

if __name__=='__main__':
    out={}
    for path in sorted((ROOT/'state/ledgers').glob('etf_omission_*-*')):
        label=path.name.split('-')[0].split('_')[-1]
        new=audit(path)
        assert out.setdefault(label,new)==new
    assert len(out)==10
    publish(ROOT/'omission_timing_result.json',dict(books=out,promotion=False))
    for k,v in out['all'].items():
        if 'buffered-15bp' in k: print(k,v)
