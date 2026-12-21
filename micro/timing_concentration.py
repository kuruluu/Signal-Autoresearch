"""Exploratory attribution on frozen ETF choices."""
import timing_split as ts
from timing_split import np,tr,json,publish

def summarize(legs,check):
    delta=legs[:,1]-legs[:,2]
    n=len(delta)
    assert n==170
    leave=(delta.sum()-delta)/(n-1)
    rng=np.random.default_rng(1820)
    draws=[]
    for i in range(40):
        if i%5==0:
            check()
        starts=rng.integers(n,size=(500,(n+7)//8,1))
        ix=((starts+np.arange(8))%n).reshape(500,-1)[:,:n]
        draws.extend(delta[ix].mean(1))
    return dict(mean=float(delta.mean()),median=float(np.median(delta)),
                active=int(sum(abs(delta)>1e-8)),leave=[float(leave.min()),float(leave.max())],
                halves=[float(x.mean()) for x in np.array_split(delta,2)],
                trim=float(delta[np.argsort(abs(delta),kind='stable')[:-5]].mean()),
                per_session=float((legs[:,1]/2-legs[:,2]/3).mean()),
                interval=np.quantile(draws,[.025,.975]).tolist())

def run():
    check=tr.idle_check()
    check()
    frozen=json.loads((tr.HERE/'translation_result.json').read_text())
    prior=json.loads((tr.HERE/'timing_split_result.json').read_text())['studies']
    db=ts.sqlite3.connect((tr.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    regs={k:json.loads(db.execute('select registration from experiments where id=?',(v['trial'],)).fetchone()[0])
          for k,v in frozen['studies'].items()}
    data=tr.panel.panel()
    assert data[1][-1]<'2024' and not tr.panel.audit(data)['exclusions']
    t=np.arange(next(i for i,d in enumerate(data[1]) if d>='2019'),len(data[1])-21,5)
    y=tr.panel.labels(data[2],data[6],t,5)
    preds=ts.om.predict(data,t,y,np.arange(9),regs,check)
    full,early,late,part=ts.splits(data[2],data[6],t[78:])
    def selected(x):
        mask=np.zeros_like(x)
        for i,row in enumerate(x):
            mask[i,sorted(range(9),key=lambda j:-row[j])[:3]]=1/3
        return mask
    out={}
    for k in tr.KINDS:
        diff=selected(preds[k])-selected(preds['control'])
        legs=np.stack([(diff*r).sum(1)*10000 for r in (full,early,part)],axis=1)
        np.testing.assert_allclose(legs.mean(0),prior[k]['bp'],atol=1e-9)
        out[k]=summarize(legs,check)
    check()
    publish(tr.HERE/'timing_concentration_result.json',dict(studies=out,promotion=False))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
