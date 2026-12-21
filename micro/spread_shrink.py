from spread_timing import np,rd,tr,publish,audit,prior,rows,score,json,defaultdict,fit,stats


def predict(x,y,t,s):
    beta=np.linalg.lstsq(x[~t],y[~t],rcond=None)[0]
    pred=x@beta
    history=defaultdict(list)
    for i in np.flatnonzero(~t):
        history[s[i]].append(i)
    values=[]
    for i in np.flatnonzero(t):
        ix=history[s[i]]
        n=len(ix)
        assert n>=2
        adj=(y[ix]-pred[ix]).sum()/(n+4)
        assert abs(adj-(y[ix].mean()-pred[ix].mean())*n/(n+4))<1e-10
        values.append([pred[i]+adj,y[ix].mean(),n])
    return np.array(values).T


def controls():
    x=np.ones((8,1))
    y=np.array([1.,1.,3.,3.,3.,3.,0.,0.])
    t=np.arange(8)>=6
    s=np.array([0,0,1,1,1,1,0,1])
    z,h,n=predict(x,y,t,s)
    np.testing.assert_allclose(z,[7/3-4/9,7/3+1/3])
    np.testing.assert_allclose(h,[1,3])


def study(data,source,key,check):
    panel=audit.reconstruct(check,source)
    features,complete=rows(data,panel,check)
    ref=json.loads((tr.HERE/'daily_quote_result.json').read_text())[key]['forecast']
    assert score(complete)==ref
    counts=defaultdict(int)
    valid=[]
    for (day,s),x in sorted(features.items()):
        y=panel[day,s][2]
        if y is not None:
            counts[s]+=int(day[5:]<'07-01')
            valid.append((day[5:],s,x,y))
    d,s,x,y=map(np.array,zip(*(r for r in valid if counts[r[1]]>=2)))
    t=d>='07-01'
    pooled,fixed=fit(x,y,t,s)

    z,h,n=predict(x,y,t,s)
    masked=y.copy()
    masked[t]=np.nan
    np.testing.assert_array_equal(predict(x,masked,t,s),[z,h,n])
    ref=json.loads((tr.HERE/'spread_timing_result.json').read_text())[key]
    for name,e in [('pooled',pooled),('fixed',fixed)]:
        assert stats(d[t],e)==ref[name]
    errors=dict(pooled=pooled[1],fixed=fixed[1],history=y[t]-h,partial=y[t]-z)
    def loss(e):
        _,ix=np.unique(d[t],return_inverse=True)
        return float((np.bincount(ix,e**2)/np.bincount(ix)).mean())
    out={}
    for k in ('pooled','fixed','history'):
        v=stats(d[t],[errors[k],errors['partial']])
        v['adjusted']=min(1.,1.5*v['adjusted'])
        v['passed']=v['passed'] and v['adjusted']<=.05
        out[k]=v
    parts={}
    for k,m in [('sparse',n<=3),('other',n>3)]:
        parts[k]=dict(n=int(m.sum()),loss={name:float((e[m]**2).mean()) for name,e in errors.items()})
    return dict(loss={k:loss(e) for k,e in errors.items()},comparisons=out,parts=parts)
if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    early=study(rd.rp.load(check)[0],prior,'early',check)
    later=study(rd.ac.vintage.load(check)[2],audit.src,'later',check)
    check()
    publish(tr.HERE/'spread_shrink_result.json',dict(early=early,later=later,promotion=False))
