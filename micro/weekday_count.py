from baseline_panel import np,rd,tr,rank,bounds,publish,json
from continuous_momentum import unit
from datetime import date
import stock_reversal as sr
import panel_2021


def masks(days,i):
    weekdays=[date.fromisoformat(d).weekday() for d in days[i-240:i-20]]
    targets={date.fromisoformat(d).weekday() for d in days[i+1:i+3]}
    assert len(weekdays)==220 and len(targets)==2 and max(weekdays+list(targets))<5
    return [np.array([d in {(t+k)%5 for t in targets} for d in weekdays]) for k in (0,2)]


def signal(r,m):
    return r[:,m].mean(1)-r[:,~m].mean(1)


def controls():
    d=['2021-01-04','2021-01-05','2021-01-06','2021-01-07','2021-01-08']*48
    m,p=masks(d+['2021-01-15','2021-01-19','2021-01-20'],240)
    assert list(m[:5])==[False,True,True,False,False]
    r=np.vstack([m,-m.astype(float),np.ones(220)])
    np.testing.assert_allclose(signal(r,m),[1,-1,0])
    assert signal(r,p)[0]<0


def study(data,year,check):
    days,bars,eligible,cash,events=data
    assert days[-1]<'2024'
    cells={}
    unknown=0
    seen=0
    def observe(i,g,names,c,vol,unused):
        nonlocal unknown,seen
        dates=days[i-240:i-20]
        r=np.array([[bars[s][d]['n'] for d in dates] for s in names],float)
        recent=np.array([[bars[s][d]['n'] for d in days[i-19:i+1]] for s in names],float)
        assert r.min()>0 and recent.min()>0
        r=np.log(r)
        recent=np.log(recent)
        base=recent.mean(1)
        x=np.column_stack([np.ones(len(r)),rank(r.mean(1)),rank(r.std(1)),rank(base),
                           rank(recent[:,-5:].mean(1)-base)])
        scores=[]
        for m in masks(days,i):
            z=rank(signal(r,m))
            a=unit(z-x@np.linalg.lstsq(x,z,rcond=None)[0])
            assert max(abs(x.T@a))<1e-7
            scores.append(a)
        a,b=scores
        future=np.array([[bars[s].get(d,{}).get('n',0) for d in days[i+1:i+3]] for s in names],float)
        y=np.log(np.where(future>0,future,np.nan)).mean(1)-base
        unknown+=int(sum(~np.isfinite(y)))
        seen+=len(y)
        cells.setdefault(i,{})[g]=[bounds(w,y) for w in (a,b,a-b)]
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
    assert mat.shape==(50 if year==2021 else 49,11,3,2)
    ref=json.loads((tr.HERE/'weekday_pair_result.json').read_text())['results'][str(year)]
    assert ref['seen']==seen and ref['n']==n
    out=dict(n=n,seen=seen,unknown=unknown)
    for j,k in enumerate(('main','placebo','difference')):
        check()
        v=mat[:,:,j,0].mean(1)
        halves=[float(h.mean()) for h in np.array_split(v,2)]
        rng=np.random.default_rng(819)
        hits=0
        for _ in range(20):
            ix=((rng.integers(n,size=(1000,13,1))+np.arange(4))%n).reshape(1000,-1)[:,:n]
            hits+=int(sum(v[ix].mean(1)>=2*v.mean()-1e-12))
        p=min(1.,6*(1+hits)/20001)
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
    publish(tr.HERE/'weekday_count_result.json',dict(results=out,promotion=False))
