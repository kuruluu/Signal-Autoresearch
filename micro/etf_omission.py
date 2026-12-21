"""Pre-fit omission diagnostic. Never modify worker modules or submit orders."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import json,sqlite3,sys
from types import FunctionType
import numpy as np
import translation as tr
from purchase_intents import observe

def engine(keep):
    assert len(keep) in (8,9) and list(keep)==sorted(set(keep)) and min(keep)>=0 and max(keep)<9
    def allocate(row,policy,prior):
        n=len(keep)
        assert row.shape==(n,) and np.isfinite(row).all()
        out=np.zeros(9)
        if policy in ('rank','buffered'):
            out[keep]=(n*tr.formula.ranks(row)+(n+1)/2)/(n*(n+1)/2)
        else:
            order=keep[np.argsort(-row,kind='stable')].tolist()
            held=[j for j in order[:4] if prior[j]>0] if policy=='retain4' else []
            out[(held+[j for j in order if j not in held])[:3]]=1/3
        assert np.isclose(out.sum(),1) and (out>=0).all()
        return out
    # Isolate just the weight function. The caller owns ledger.capture.
    f=tr.simulate.__wrapped__
    sim=FunctionType(f.__code__,dict(f.__globals__,weights=allocate),argdefs=f.__defaults__)
    sim.__kwdefaults__=f.__kwdefaults__
    return allocate,observe(sim)

def predict(data,t,y,keep,regs,check):
    sub=list(data)
    sub[3]=data[3][:,keep]
    sub[5]={k:v[:,keep] for k,v in data[5].items()}
    out={}
    for k,reg in regs.items():
        check()
        x=tr.diagnostics.features(reg,sub,t)
        assert all(v.shape==(248,len(keep)) and np.isfinite(v).all() for v in x.values())
        scores,_=tr.diagnostics.walk(x,y[:,keep])
        control=scores['without_'+k]
        np.testing.assert_allclose(out.setdefault('control',control),control,rtol=0,atol=1e-12)
        out[k]=scores['ridge']
    return out

def reconcile(record,result,excluded):
    for field in ('ending','fees','turnover'):
        np.testing.assert_allclose(record.summary[field],result[field],rtol=0,atol=1e-6)
    assert record.summary['missed_shares']==result['missed']
    assert all(row['symbol']!=excluded for table in record.tables.values() for row in table)

def controls():
    rng=np.random.default_rng(819)
    t=np.arange(260,1500,5)
    c=np.exp(rng.normal(0,.01,(1510,9)).cumsum(0))*100
    v=rng.lognormal(size=c.shape)
    y=rng.normal(size=(248,9))
    def panel(c):
        return (None,list(range(len(c))),c,c,{},dict(close=c,volume=v,dollar=c*v))
    regs={k:dict(kind=k,sign=1,formula=tr.formula.expression(k)) for k in tr.KINDS}
    old=panel(c)
    for j in range(10):
        keep=np.flatnonzero(np.arange(9)!=j)
        alloc,sim=engine(keep)
        for p in tr.POLICIES:
            row=rng.normal(size=len(keep))
            w=alloc(row,p,np.zeros(9))
            if j==9:
                np.testing.assert_allclose(w,tr.weights(row,p,np.zeros(9)))
            else:
                assert w[j]==0
    keep=np.arange(1,9)
    a=predict(old,t,y,keep,regs,lambda:None)
    changed=c.copy()
    changed[:,0]*=np.linspace(1,2,len(c))
    y[:,0]*=-100
    alt=panel(changed)
    b=predict(alt,t,y,keep,regs,lambda:None)
    alloc,sim=engine(keep)
    for k in a:
        np.testing.assert_array_equal(a[k],b[k])
        for p in tr.POLICIES:
            def book(d):
                return sim(d,t[78:],a[k],p,15,oracle_days=None,returns=None,model=k)
            assert book(old)==book(alt)
    print('omitted input, label, allocation and account checks passed')

def run():
    check=tr.idle_check()
    check()
    db=sqlite3.connect((tr.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    frozen=json.loads((tr.HERE/'translation_result.json').read_text())
    regs={}
    for k in tr.KINDS:
        trial=frozen['studies'][k]['trial']
        reg=json.loads(db.execute('select registration from experiments where id=?',(trial,)).fetchone()[0])
        assert reg['kind']==k and reg['protocol']==tr.panel.PROTOCOL
        regs[k]=reg
    data=tr.panel.panel()
    assert not tr.panel.audit(data)['exclusions']
    days=data[1]
    assert days[-1]<'2024'
    t=np.arange(next(i for i,d in enumerate(days) if d>='2019'),len(days)-21,5)
    assert len(t)==248 and days[t[78]+1]=='2020-07-22' and days[t[-1]+6]=='2023-12-06'
    y=tr.panel.labels(data[2],data[6],t,5)
    names=list(data[0].SYMBOLS)
    assert len(set(names))==len(names)==9
    gaps={}
    for j in [9,*range(9)]:
        check()
        keep=np.flatnonzero(np.arange(9)!=j)
        preds=predict(data,t,y,keep,regs,check)
        _,sim=engine(keep)
        label='all' if j==9 else names[j]
        books={}
        with tr.ledger.capture('etf_omission_'+label) as records:
            for k,x in preds.items():
                for p in tr.POLICIES:
                    for b in (5,15):
                        check()
                        r=sim(data,t[78:],x,p,b,oracle_days=None,returns=None,model=label+'-'+k)
                        reconcile(records[-1],r,None if j==9 else names[j])
                        books[k,p,b]=r['ending']
                        if j==9:
                            ref=frozen['control'] if k=='control' else frozen['studies'][k]['full']
                            for field in ('ending','drawdown','fees','turnover','missed','cagr'):
                                np.testing.assert_allclose(r[field],ref[p][str(b)][field],rtol=1e-10,atol=1e-10)
            assert len(records)==32
        if j<9:
            for (k,p,b),v in books.items():
                if k=='control':
                    continue
                for tag,q in [('matched',p),('challenger','retain4')]:
                    gaps.setdefault(f'{k}-{p}-{b}-{tag}',{})[label]=v-books['control',q,b]
    result={k:dict(gaps=d,worst=min(d,key=d.get),positive=sum(v>0 for v in d.values())) for k,d in gaps.items()}
    robust=[(k,p) for k in tr.KINDS for p in tr.POLICIES if all(
        result[f'{k}-{p}-{b}-{a}']['positive']==9 for b in (5,15) for a in ('matched','challenger'))]
    check()
    dest=tr.HERE/'etf_omission_result.json'
    out=json.dumps(dict(results=result,robust=robust,promotion=False),indent=2,allow_nan=False)+'\n'
    if dest.exists():
        assert dest.read_text()==out
    else:
        dest.write_text(out)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    if sys.argv[1:]==['--historical']:
        run()
    elif not sys.argv[1:]:
        controls()
    else:
        raise ValueError('unknown mode')
