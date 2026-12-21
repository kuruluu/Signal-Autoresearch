"""Timing transfer for planned exits on matched ETF panels."""
import etf_omission as om
from etf_omission import tr,np,json,sqlite3
import direction_pipeline as dp
from exit_price import audit,ROOT,publish

def flags(base,full):
    def mask(x):
        out=np.zeros_like(x,bool)
        np.put_along_axis(out,np.argsort(-x,axis=1,kind='stable')[:,:3],True,axis=1)
        return out
    current=mask(base)
    exits=np.vstack([np.zeros((1,9),bool),current[:-1]]) & ~current
    return exits.any(1),(exits & mask(full)).any(1)

def stats(y,eligible,flag,check):
    w=np.stack([eligible&flag,eligible&~flag],1)
    n=len(y)
    def delta(a,b):
        x=np.divide(b,a,out=np.full(b.shape,np.nan),where=a>0)
        return x[...,0]-x[...,1]
    z=y[:,None]*w
    gap=delta(w.sum(0),z.sum(0))
    halves=[float(delta(w[ix].sum(0),z[ix].sum(0))) for ix in np.array_split(np.arange(n),2)]
    rng=np.random.default_rng(819)
    draws=[]
    for i in range(40):
        if i%5==0:
            check()
        starts=rng.integers(n,size=(500,22,1))
        ix=((starts+np.arange(8))%n).reshape(500,-1)[:,:n]
        draws.extend(delta(w[ix].sum(1),z[ix].sum(1)))
    valid=np.array([v for v in draws if np.isfinite(v)])
    p=min(1.,2*(1+int(sum(valid>=2*gap-1e-9)))/(len(valid)+1))
    return dict(counts=w.sum(0).tolist(),gap=float(gap),halves=halves,adjusted=p,
                valid=len(valid),passed=bool(w.sum(0).min()>=15 and min(halves)>0 and p<=.05 and len(valid)>=19900))

def run():
    check=tr.idle_check()
    check()
    db=sqlite3.connect((ROOT/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    k='day_reversal'
    trial=json.loads((ROOT/'translation_result.json').read_text())['studies'][k]['trial']
    reg=json.loads(db.execute('select registration from experiments where id=?',(trial,)).fetchone()[0])
    assert reg['kind']==k and reg['protocol']==tr.panel.PROTOCOL
    out={}
    for group in ('sector','style'):
        check()
        data,t,y=dp.inputs(group)
        assert data[1][-1]<'2024'
        x=om.predict(data,t,y,np.arange(9),{k:reg},check)
        eligible,flag=flags(x['control'],x[k])
        d=data[1]
        starts=t[78:]+1
        dates=[d[i] for i in starts]
        spy=data[-1]
        s=spy['opens']
        bp=np.array([10000*((s[d[i+2]]+sum(spy['dividends'].get(d[j],0.) for j in (i+1,i+2)))/s[d[i]]-1) for i in starts])
        if group=='sector':
            ref=audit(next((ROOT/'state/ledgers').glob('delayed_exit-*')),'15',True)['select']
            assert {day for day,_ in ref}==set(np.array(dates)[flag])
            prior=flag
            calendar=dates
        else:
            assert calendar==dates
            out['overlap']=int(sum(flag&prior))
            out['style_only']=stats(bp,eligible&~prior,flag,check)
        out[group]=stats(bp,eligible,flag,check)
    check()
    publish(ROOT/'exit_transfer_result.json',dict(results=out,promotion=False))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
