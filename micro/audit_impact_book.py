"""Read-only independent reconciliation of the two published local ledgers."""
import csv
import json
import math
from pathlib import Path
from ledger import ROOT

def audit(folder):
    manifest=json.loads((folder/'index.json').read_text())
    result=json.loads(Path(__file__).with_name('impact_book_result.json').read_text())
    assert len(manifest['books'])==48
    total=0
    for b in manifest['books']:
        y,k,bps,lag=b['id'].split('-')[1].split('_')
        ref=result[y]['books'][lag+'_'+bps][k]
        rate=int(bps)/10000
        assert b['ending']==ref['ending']
        def read(kind):
            with (folder/(b['id']+'.'+kind+'.csv')).open() as f:
                return list(csv.DictReader(f))
        orders=read('orders')
        matches=read('matches')
        cash=10000.
        held={}
        due=0.
        last=''
        for r in orders:
            d=r['session']
            assert r['decision']<d<'2024' and d>=last
            if d!=last:
                assert not held
                cash+=due
                due=0.
                last=d
            s=r['symbol']
            q=int(r['filled'])
            if not q:
                assert float(r['open'])>float(r['buy_limit'])
                continue
            p=float(r['price'])
            assert math.isclose(float(r['cost']),q*p*rate,abs_tol=1e-10)
            if r['side']=='buy':
                assert s not in held and p<=float(r['buy_limit']) and r['auction']=='open'
                cash-=p*q*(1+rate)
                assert cash>=-1e-7
                held[s]=q
            else:
                assert held.pop(s)==q and r['auction']=='close'
                due+=p*q*(1-rate)
        assert not held and len(matches)==ref['matches']
        assert abs(cash+due-b['ending'])<1e-6
        assert abs(10000+sum(float(m['net_pnl']) for m in matches)-b['ending'])<1e-6
        total+=len(matches)
    print(folder.name,total,'round trips reconciled')

if __name__=='__main__':
    for prefix in ('impact_book-','impact_book_replay-'):
        audit(max(ROOT.glob(prefix+'*'),key=lambda f:f.stat().st_mtime))
