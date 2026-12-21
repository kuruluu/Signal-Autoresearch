"""Descriptive price-only sale diagnostics on completed simulations."""
from pathlib import Path
from bisect import bisect_right
import csv,json,statistics
from publish_result import publish
ROOT=Path(__file__).resolve().parent

def audit(folder,b,events=False):
    ref=json.loads((ROOT/'delayed_exit_result.json').read_text())['books'][b]
    def orders(name):
        path,=folder.glob(f'???-{name}-top3-{b}bp.orders.csv')
        with path.open() as f:
            return list(csv.DictReader(f))
    normal=orders('normal')
    dates=sorted({'2020-07-22'}|{r['session'] for r in normal if r['side']=='sell'})
    for path in folder.glob('*.intents.csv'):
        with path.open() as f:
            dates=sorted(set(dates)|{r['scheduled'] for r in csv.DictReader(f)})
    assert dates[-1]=='2023-12-06'
    prices={}
    for path in folder.glob('*.orders.csv'):
        with path.open() as f:
            for r in csv.DictReader(f):
                key=(r['session'],r['symbol'])
                assert prices.setdefault(key,float(r['open']))==float(r['open'])
    output={}
    for name in ('select','blanket','miss'):
        trades={}
        for r in orders(name):
            if r['side']!='sell' or r['session'] in dates:
                continue
            d=dates[bisect_right(dates,r['session'])-1]
            key=(d,r['symbol'])
            assert key not in trades
            first=prices[key]
            quantity=int(r['filled'])
            move=float(r['price'])-first
            trades[key]=(move/first*10000,move*quantity*(1-int(b)/10000))
        assert len(trades)==ref[name]['deferred']
        output[name]=trades
    selected=output['select']
    assert selected.keys()<=output['blanket'].keys()
    assert all(output['blanket'][k][0]==v[0] for k,v in selected.items())
    output['unselected']={k:v for k,v in output['blanket'].items() if k not in selected}
    if events:
        return output
    def stats(d):
        bp,usd=zip(*d.values())
        return dict(n=len(bp),positive=sum(v>0 for v in bp),mean_bp=statistics.mean(bp),
                    median_bp=statistics.median(bp),net_sale_difference=sum(usd),
                    without_best=sum(usd)-max(usd))
    return {k:stats(v) for k,v in output.items()}

if __name__=='__main__':
    copies=[{b:audit(f,b) for b in ('5','15')} for f in sorted((ROOT/'state/ledgers').glob('delayed_exit-*'))]
    assert copies and all(v==copies[0] for v in copies)
    publish(ROOT/'exit_price_result.json',dict(books=copies[0],promotion=False))
    print(copies[0]['15'])
