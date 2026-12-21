"""Exercise every exclusion through the real ledger with invented prices."""
from etf_omission import engine,reconcile,tr,np
from pathlib import Path
from types import SimpleNamespace
import tempfile,csv,json,math

def check():
    names=['TEST'+str(i) for i in range(9)]
    t=np.arange(2,32,5)
    days=list(range(40))
    close=np.full((40,9),100.)
    op=close.copy()
    op[3,:]=103.  # entire first bid misses the 102 limit
    op[18,:]=99.
    op[33,:]=101.
    op[28:33,:]=105.  # last cycle cannot fill any new bids
    scores=np.random.default_rng(819).normal(size=(len(t),8))
    with tempfile.TemporaryDirectory() as root:
        dest=Path(root)
        for j,name in enumerate(names):
            keep=np.flatnonzero(np.arange(9)!=j)
            _,sim=engine(keep)
            # Every held share earns 25 cents. An excluded holding would
            # incorrectly collect the sentinel dividend.
            events={9:[(k,11,1000. if k==j else .25) for k in range(9)]}
            data=(SimpleNamespace(SYMBOLS=names),days,op,close,events)
            with tr.ledger.capture(name,root=dest) as records:
                for p in tr.POLICIES:
                    for b in (5,15):
                        result=sim(data,t,scores,p,b,oracle_days=None,returns=None,model=name)
                        reconcile(records[-1],result,name)
                        with tr.ledger.capture('plain',root=dest/'plain') as plain:
                            baseline=sim.__wrapped__(data,t,scores,p,b,oracle_days=None,returns=None,model=name)
                            assert baseline==result
                            for table in ('orders','matches'):
                                assert plain[0].tables[table]==records[-1].tables[table]
            folder,=dest.glob(name+'-*')
            index=json.loads((folder/'index.json').read_text())
            assert index['capital']==10000 and len(index['books'])==8
            for book in index['books']:
                def rows(kind):
                    with (folder/(book['id']+'.'+kind+'.csv')).open() as f:
                        return list(csv.DictReader(f))
                orders,lots=rows('orders'),rows('matches')
                intents=rows('intents')
                assert all(r['symbol']!=name for r in intents)
                assert any(int(r['cash_limited'])>0 for r in intents)
                assert book['expired']>0
                assert book['intended']==book['expired']+sum(int(r['filled']) for r in orders if r['side']=='buy')
                assert sum(int(r['rejected_at_limit']) for r in intents)==book['missed_shares']
                for r in intents:
                    day=int(r['scheduled'])
                    assert float(r['scheduled_open'])==op[day,names.index(r['symbol'])]
                    assert int(r['outstanding'])==sum(int(r[k]) for k in ('cash_limited','rejected_at_limit','filled'))
                assert all(r['symbol']!=name for r in orders+lots)
                assert all(int(r['filled'])==0 for r in orders if r['session']=='3')
                assert book['missed_shares']>0
                assert all(r['sale_cash_lag_sessions']=='2' for r in orders if r['side']=='sell')
                assert any(r['session']=='4' and int(r['filled'])>0 for r in orders)
                qty=sum(int(r['filled'])*(1 if r['side']=='buy' else -1) for r in orders if int(r['session'])<9)
                assert qty>0 and sum(float(r['dividends']) for r in lots)==.25*qty
                cash=10000+.25*qty+math.fsum((1 if r['side']=='sell' else -1)*float(r['notional'])-float(r['cost']) for r in orders)
                assert abs(cash-book['ending'])<1e-6
        assert len(list(dest.glob('*/*.orders.csv')))==72
    print('72 synthetic books reconciled across nine omissions')

if __name__=='__main__':
    check()
