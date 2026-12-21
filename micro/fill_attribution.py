"""Accounting identity on archived simulated fills, no executions or market reads."""
from pathlib import Path
import csv,json,math,hashlib

ROOT=Path(__file__).resolve().parent
POLICIES=('top3','retain4','rank','buffered')

def audit(folder,model,policy,bps,account):
    path,=folder.glob(f'???-{model}-{policy}-{bps}bp.orders.csv')
    buf=path.read_bytes()
    rows=list(csv.DictReader(buf.decode().splitlines()))
    inventory={}
    trades={}
    for r in rows:
        assert '2020-07-22'<=r['session']<='2023-12-06'
        n=int(r['filled'])
        assert r['side'] in ('buy','sell')
        assert abs(float(r['notional'])-n*float(r['price'] or 0))<1e-7
        assert abs(float(r['cost'])-float(r['notional'])*bps/10000)<1e-7
        if n:
            s=r['symbol']
            signed=n if r['side']=='buy' else -n
            inventory[s]=inventory.get(s,0)+signed
            assert inventory[s]>=0
            key=(r['session'],s,r['side'])
            trades[key]=trades.get(key,0)+n
    assert not any(inventory.values())
    lots=path.with_suffix('').with_suffix('.matches.csv').read_bytes()
    matched=list(csv.DictReader(lots.decode().splitlines()))
    assert abs(10000+math.fsum(float(r['net_pnl']) for r in matched)-account['ending'])<1e-5
    assert abs(math.fsum(float(r['cost']) for r in matched)-account['fees'])<1e-5
    for field,k in [('turnover','notional'),('fees','cost')]:
        assert abs(math.fsum(float(r[k]) for r in rows)-account[field])<1e-5
    return trades,hashlib.sha256(buf+lots).hexdigest()

def run():
    d=json.loads((ROOT/'translation_result.json').read_text())
    assert d['last']=='2023-12-06' and d['dates']==170
    books={'control':d['control'],**{k:v['full'] for k,v in d['studies'].items()}}
    paths=sorted((ROOT/'state/ledgers').glob('translation-*'))
    assert paths
    out={}
    for p in POLICIES:
        parts={}
        for m,book in books.items():
            lo,hi=[book[p][b] for b in ('5','15')]
            trades=[]
            for b,acct in [(5,lo),(15,hi)]:
                checked=[audit(folder,m,p,b,acct) for folder in paths]
                assert all(v==checked[0] for v in checked)
                trades.append(checked[0][0])
            a,b=trades
            direct=-.001*(lo['turnover']+hi['turnover'])/2
            gross_change=(hi['ending']+hi['fees'])-(lo['ending']+lo['fees'])
            path=gross_change-.001*(hi['turnover']-lo['turnover'])
            assert abs(hi['ending']-lo['ending']-direct-path)<1e-5
            parts[m]=dict(low=lo['ending'],high=hi['ending'],direct=direct,path=path,
                          changed_fills=sum(a.get(k)!=b.get(k) for k in a.keys()|b.keys()))
        ctrl=parts.pop('control')
        out[p]={m:{k:round(v[k]-ctrl[k],4) for k in ('low','high','direct','path')}
                for m,v in parts.items()}
        out[p]['changed_fill_keys']={m:v['changed_fills'] for m,v in dict(control=ctrl,**parts).items()}
    return dict(usd_vs_control=out,promotion=False)

if __name__=='__main__':
    out=run()
    path=ROOT/'fill_attribution_result.json'
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        path.write_text(json.dumps(out,indent=2)+'\n')
    for p,v in out['usd_vs_control'].items():
        print(p,v)
