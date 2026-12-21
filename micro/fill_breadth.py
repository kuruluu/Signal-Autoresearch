"""Descriptive reconciliation of previously viewed, liquidated ETF books."""
from collections import defaultdict
import json,csv,math
from fill_attribution import ROOT,POLICIES

def read_book(folder,model,p,b,account):
    cash=defaultdict(float)
    fifo=defaultdict(float)
    path,=folder.glob(f'???-{model}-{p}-{b}bp.orders.csv')
    with path.open() as f:
        for row in csv.DictReader(f):
            assert '2020-07-22'<=row['session']<='2023-12-06'
            sign={'buy':-1,'sell':1}[row['side']]
            cash[row['symbol']]+=sign*float(row['notional'])-float(row['cost'])
    with path.with_suffix('').with_suffix('.matches.csv').open() as f:
        for row in csv.DictReader(f):
            assert '2020-07-22'<=row['entry']<=row['exit']<='2023-12-06'
            fifo[row['symbol']]+=float(row['net_pnl'])
            cash[row['symbol']]+=float(row['dividends'])
    assert len(cash)==9 and cash.keys()==fifo.keys()
    assert all(abs(cash[k]-fifo[k])<1e-6 for k in cash)
    assert abs(math.fsum(cash.values())+10000-account['ending'])<1e-6
    return cash

def compare(x,y):
    assert x.keys()==y.keys()
    diff={s:x[s]-y[s] for s in sorted(x)}
    total=math.fsum(diff.values())
    best=max(diff,key=diff.get)
    remaining=total-diff[best]
    return dict(gap=round(total,2),positive=sum(v>0 for v in diff.values()),
        largest=best,rest=round(remaining,2),fragile=bool(total>0>=remaining),
        contributions={s:round(v,2) for s,v in diff.items()})

def run():
    data=json.loads((ROOT/'translation_result.json').read_text())
    paths=sorted((ROOT/'state/ledgers').glob('translation-*'))
    assert paths
    models={'control':data['control'],**{m:v['full'] for m,v in data['studies'].items()}}
    out={}
    for b in ('5','15'):
        books={}
        for m,model in models.items():
            for p in POLICIES:
                copies=[read_book(f,m,p,b,model[p][b]) for f in paths]
                assert all(x==copies[0] for x in copies)
                books[m,p]=copies[0]
        for m in data['studies']:
            for p in POLICIES:
                out[f'{b}-{m}-{p}']={k:compare(books[m,p],books['control',q])
                    for k,q in [('matched',p),('challenger','retain4')]}
    return dict(results=out,promotion=False)

if __name__=='__main__':
    out=run()
    path=ROOT/'fill_breadth_result.json'
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')
    for key,row in out['results'].items():
        if row['matched']['gap']>0:
            print(key,*list(row['matched'].values())[:5],row['challenger']['gap'])
    print('ahead of challenger',sum(v['challenger']['gap']>0 for v in out['results'].values()))
