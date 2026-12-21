from weekday_pair import np,rd,tr,rank,bounds,publish,json,unit,sr,panel_2021


def corr(a,b):
    x=a-a.mean(1,keepdims=True)
    y=b-b.mean(1,keepdims=True)
    scale=np.linalg.norm(x,axis=1)*np.linalg.norm(y,axis=1)
    return np.divide((x*y).sum(1),scale,out=np.zeros(len(x)),where=scale>1e-14)


def controls():
    rng=np.random.default_rng(819)
    x,y=rng.normal(size=(2,40,21))
    y[0]=1
    y[1]=x[1]
    y[2]=-x[2]
    np.testing.assert_allclose(corr(x,y)[:3],[0,1,-1])
    np.testing.assert_allclose(corr(x,y)[1:],[np.corrcoef(a,b)[0,1] for a,b in zip(x[1:],y[1:])])


def study(data,year,check):
    days,bars,eligible,cash,events=data
    assert days[-1]<'2024'
    cells={}
    unknown=np.zeros(2,int)
    seen=0
    def observe(i,g,names,c,vol,unused):
        nonlocal seen
        def rows(dates):
            return np.array([[[bars[s].get(d,{}).get(k,0) for d in dates] for s in names]
                             for k in ('o','c','v','n')],float)
        op,cl,v,n=rows(days[i-20:i+1])
        assert min(op.min(),cl.min(),v.min(),n.min())>0
        r=cl/op-1
        size=np.log(v/n)
        x=np.column_stack([np.ones(len(c)),rank((c[:,1:]/c[:,:-1]-1).std(1)),
            rank(rd.feature(names,bars,days,i)),rank(c[:,-1]/c[:,0]),rank(np.log(v).mean(1)),rank(corr(r,np.log(v)))])
        def residual(q):
            z=rank(corr(r,q))
            a=unit(z-x@np.linalg.lstsq(x,z,rcond=None)[0])
            assert max(abs(x.T@a))<1e-7
            return a
        a,b=residual(size),residual(np.roll(size,10,axis=1))
        op,cl,v,n=rows(days[i+1:i+6])
        ok=(np.array([op,cl,v,n])>0).all((0,2))
        ok&=np.array([not any(days[i]<t<=days[i+5] for t,_,_ in events.get(s,())) for s in names])
        future=np.full(len(c),np.nan)
        future[ok]=corr(cl[ok]/op[ok]-1,np.log(v[ok]/n[ok]))
        ret=np.array([sr.outcome(s,days[i+1],days[i+6],bars,cash,events)[0] for s in names],float)
        seen+=len(c)
        unknown[:]+=np.sum(~np.isfinite([future,ret]),axis=1)
        cells.setdefault(i,{})[g]=[[bounds(w,y) for w in (a,b,a-b)] for y in (future,ret)]
    if year==2021:
        for d,groups in eligible.items():
            check()
            i=days.index(d)
            for g,names in groups.items():
                c=np.array([[bars[s][t]['c'] for t in days[i-21:i+1]] for s in names])
                observe(i,g,names,c,None,None)
    else:
        ref=rd.audit(data,year,check,observe)
        assert ref==json.loads((tr.HERE/'range_downside_result.json').read_text())[str(year)]
    mat=np.array([[cells[i][g] for g in sorted(cells[i])] for i in sorted(cells)])
    n=len(mat)
    assert mat.shape==(50 if year==2021 else 49,11,2,3,2)
    ref=json.loads((tr.HERE/'weekday_pair_result.json').read_text())['results'][str(year)]
    assert ref['seen']==seen
    return dict(n=n,seen=seen,unknown=unknown.tolist(),persistence=score(mat[:,:,0],check),returns=score(mat[:,:,1],check))


def score(mat,check):
    n=len(mat)
    out={}
    for j,k in enumerate(('main','placebo','difference')):
        check()
        v=mat[:,:,j,0].mean(1)
        halves=[float(h.mean()) for h in np.array_split(v,2)]
        rng=np.random.default_rng(819)
        hits=0
        for _ in range(20):
            ix=((rng.integers(n,size=(1000,13,1))+np.arange(4))%n).reshape(1000,-1)[:,:n]
            hits+=int(sum(v[ix].mean(1)>=2*v.mean()-1e-12))
        p=min(1.,12*(1+hits)/20001)
        out[k]=dict(bounds=mat[:,:,j].mean((0,1)).tolist(),halves=halves,adjusted=p,
                    passed=bool(j!=1 and (v.mean()>=.02 if j==0 else v.mean()>0) and min(halves)>0 and p<=.05))
    return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    out={}
    for y,load in [(2021,lambda:panel_2021.load(check)[0]),(2022,lambda:rd.rp.load(check)[0]),(2023,lambda:rd.ac.vintage.load(check)[2])]:
        out[str(y)]=study(load(),y,check)
    check()
    publish(tr.HERE/'size_direction_result.json',dict(results=out,promotion=False))
