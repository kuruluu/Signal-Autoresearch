from ordered_reversal import np,rd,tr,rank,unit,bounds,publish,json


def score(r,market):
    s=abs(r-market)/(.1+abs(r)+abs(market))
    order=np.sign(s[:,None,:]-s[:,:,None]).sum(2)/2
    w=.7**order
    return r.mean(1)-(w*r).sum(1)/w.sum(1)


def controls():
    r=np.random.default_rng(819).integers(-6,7,(40,21))/100
    r[0]=0
    r[1]=0
    r[1,1]=.05
    assert score(r,0)[1]<0
    for m in (np.zeros(21),r.mean(0)):
        for a,b in zip(r,score(r,m)):
            s=[abs(x-y)/(.1+abs(x)+abs(y)) for x,y in zip(a,m)]
            w=[.7**(sum(t>v for t in s)+(s.count(v)-1)/2) for v in s]
            assert abs(b-(sum(a)/len(a)-sum(x*y for x,y in zip(a,w))/sum(w)))<1e-12


def study(data,year,check):
    days=data[0]
    assert days[-1]<'2024'
    groups={}
    def observe(i,g,names,c,vol,y):
        groups.setdefault(i,{})[g]=(c,vol,y)
    audit=rd.audit(data,year,check,observe)
    assert audit==json.loads((tr.HERE/'range_downside_result.json').read_text())[str(year)]
    cells={}
    for i,group in groups.items():
        check()
        prices=np.vstack([c for c,_,_ in group.values()])
        market=(prices[:,1:]/prices[:,:-1]-1).mean(0)
        for g,(c,vol,y) in group.items():
            r=c[:,1:]/c[:,:-1]-1
            x=np.column_stack([np.ones(len(c)),rank(vol),rank(c[:,-1]/c[:,0]),rank(r.max(1)),rank(r.min(1))])
            def residual(ref):
                target=rank(score(r,ref))
                z=unit(target-x@np.linalg.lstsq(x,target,rcond=None)[0])
                assert max(abs(x.T@z))<1e-7
                return z
            a,b=residual(market),residual(0)
            cells.setdefault(i,{})[g]=[bounds(w,y) for w in (a,b,a-b)]
    dates=sorted(cells)
    mat=np.array([[cells[i][g] for g in sorted(cells[i])] for i in dates])
    assert mat.shape==(49,11,3,2)
    m=[rd.ac.vintage.mature(days[i+6],days[-1]) for i in dates]
    out={}
    for j,k in enumerate(('main','placebo','difference')):
        check()
        a=mat[:,:,j,0]
        v=a.mean(1)
        halves=[float(h.mean()) for h in np.array_split(v,2)]
        worst=min(float(np.delete(a,h,axis=1).mean()) for h in range(11))
        mature=float(v[m].mean())
        rng=np.random.default_rng(819)
        hits=0
        for _ in range(20):
            ix=((rng.integers(49,size=(1000,13,1))+np.arange(4))%49).reshape(1000,-1)[:,:49]
            hits+=int(sum(v[ix].mean(1)>=2*v.mean()-1e-12))
        p=min(1.,4*(1+hits)/20001)
        out[k]=dict(bounds=mat[:,:,j].mean((0,1)).tolist(),halves=halves,worst=worst,mature=mature,
                    adjusted=p,passed=bool(k!='placebo' and (v.mean()>=.02 if j==0 else v.mean()>0)
                    and min(halves+[worst,mature])>0 and p<=.05))
    return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    early=study(rd.rp.load(check)[0],2022,check)
    later=study(rd.ac.vintage.load(check)[2],2023,check)
    check()
    publish(tr.HERE/'salience_result.json',dict(early=early,later=later,promotion=False))
