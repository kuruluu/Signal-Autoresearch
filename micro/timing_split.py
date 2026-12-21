"""Fixed-forecast timing diagnostic, no trading."""
import etf_omission as om
from etf_omission import tr,np,json,sqlite3
from publish_result import publish

def top(scores,y):
    ix=np.argsort(-scores,axis=1,kind='stable')[:,:3]
    return np.take_along_axis(y,ix,axis=1).mean(1)*10000

def splits(o,div,t):
    full=tr.panel.labels(o,div,t,5)
    early=tr.panel.labels(o,div,t,2)
    late=tr.panel.labels(o,div,t+2,3)
    contribution=late*o[t+3]/o[t+1]
    np.testing.assert_allclose(early+contribution,full,atol=1e-12)
    return full,early,late,contribution

def report(x,c,legs,check):
    full,early,late,contribution=legs
    gains=np.stack([tr.panel.corr(x,y)-tr.panel.corr(c,y) for y in (full,early,late)],1)
    bp=np.stack([top(x,y)-top(c,y) for y in (full,early,contribution)],1)
    np.testing.assert_allclose(bp[:,0],bp[:,1]+bp[:,2],atol=1e-9)
    n=len(gains)
    delta=gains[:,1]-gains[:,2]
    halves=np.array([v.mean(0) for v in np.array_split(gains,2)])
    rng=np.random.default_rng(819)
    draws=[]
    for i in range(40):
        if i%5==0:
            check()
        starts=rng.integers(n,size=(500,(n+7)//8,1))
        ix=((starts+np.arange(8))%n).reshape(500,-1)[:,:n]
        draws.extend(delta[ix].mean(1))
    p=min(1.,3*(1+int(sum(np.array(draws)>=2*delta.mean()-1e-12)))/20001)
    return dict(gain=gains.mean(0).tolist(),bp=bp.mean(0).tolist(),halves=halves.tolist(),
                early_minus_late=float(delta.mean()),interval=np.quantile(draws,[.025,.975]).tolist(),
                adjusted=p,passed=bool(p<=.05 and np.all(halves[:,1]>np.maximum(0,halves[:,2]))))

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
    preds=om.predict(data,t,y,np.arange(9),regs,check)
    legs=splits(data[2],data[6],t[78:])
    out={}
    for k in tr.KINDS:
        rec=report(preds[k],preds['control'],legs,check)
        np.testing.assert_allclose(rec['gain'][0],frozen['studies'][k]['ic_gain'],atol=1e-10,rtol=0)
        out[k]=rec
    check()
    publish(tr.HERE/'timing_split_result.json',dict(studies=out,promotion=False))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
