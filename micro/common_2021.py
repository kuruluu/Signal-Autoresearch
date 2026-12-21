from baseline_2021 import np,tr,json,KEYS,factors,rank,bounds,panel_2021,sr,rd,publish
import month_history as mh


def omit(v,n):
    a,b=np.split(v,2)
    return np.sort(a[:,1])[n:].mean(),np.sort(b[:,0])[:len(b)-n].mean()


def structure(c):
    eigen=np.linalg.eigvalsh(c)
    assert eigen.min()>-1e-10
    return dict(first=float(eigen[-1]/eigen.sum()),matrix=c.tolist())


def controls():
    v=np.column_stack([np.arange(10.),np.arange(10.)+1])
    assert omit(v,1)==(3.5,6.5)
    assert abs(structure(np.ones((6,6)))['first']-1)<1e-10


def run():
    check=tr.idle_check()
    check()
    (days,bars,eligible,cash,struct),report=panel_2021.load(check)
    assert report==json.loads((tr.HERE/'panel_2021_result.json').read_text())
    ref=json.loads((tr.HERE/'baseline_2021_result.json').read_text())['results']
    dates,o,div=mh.inputs()
    scores,gram,spy=[],[],[]
    for d,groups in sorted(eligible.items()):
        check()
        i=days.index(d)
        j=dates.index(d)
        assert dates[j:j+7]==days[i:i+7]
        spy.append((o[j+6]+sum(div[j+2:j+7]))/o[j+1]-1)
        block=[]
        for names in groups.values():
            c=np.array([[bars[s][t]['c'] for t in days[i-21:i+1]] for s in names])
            r=np.diff(c,axis=1)/c[:,:-1]
            w=np.array([rank(v) for v in factors(c,r.std(1),rd.feature(names,bars,days,i))])
            gram.append(w@w.T)
            y=np.array([sr.outcome(s,days[i+1],days[i+6],bars,cash,struct)[0] for s in names],float)
            block.append([bounds(z,y) for z in w])
        scores.append(np.mean(block,axis=0))
    a=np.array(scores)
    mid=a.mean(2)
    x=np.column_stack([np.ones(50),spy,np.abs(spy)])
    resid=mid-x@np.linalg.lstsq(x,mid,rcond=None)[0]
    assert abs(x.T@resid).max()<1e-9
    out={}
    for k,key in enumerate(KEYS):
        v=a[:,k,:]
        np.testing.assert_allclose(v.mean(0),ref[key]['bounds'],atol=1e-12,rtol=0)
        diff=lambda t: float(t[25:].mean()-t[:25].mean())
        out[key]=dict(omit={str(n):list(map(float,omit(v,n))) for n in [0,1,3]},
                      shift=diff(mid[:,k]),residual=diff(resid[:,k]),
                      r2=float(1-resid[:,k].var()/mid[:,k].var()))
    check()
    publish(tr.HERE/'common_2021_result.json',dict(results=out,keys=KEYS,
        weights=structure(np.mean(gram,axis=0)),scores=structure(np.corrcoef(mid.T)),promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    run()
