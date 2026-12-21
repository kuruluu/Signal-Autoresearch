import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
import session_persistence as sp
from session_persistence import np,json,tr,rank,unit,bounds,rd
from publish_result import publish

def surprise(a):
    assert a.shape[1]==231
    return 10*a[:,-21:].sum(1)-a[:,:-21].sum(1)

def signal(o,c,vol):
    assert o.shape==c.shape and c.shape[1]==232
    up=o[:,1:]>c[:,:-1]
    down=c<o
    contrast=(np.log(o[:,-21:]/c[:,-22:-1])-np.log(c[:,-21:]/o[:,-21:])).sum(1)
    cols=[np.ones(len(c)),rank(c[:,-1]/c[:,-22]),rank(vol),rank(contrast),rank(surprise(up))]
    out=[]
    for d in (down[:,1:],down[:,:-1]):
        x=np.column_stack([*cols,rank(surprise(d))])
        y=rank(surprise(up&d))
        z=unit(y-x@np.linalg.lstsq(x,y,rcond=None)[0])
        assert max(abs(x.T@z))<1e-8
        out.append(z)
    return out

def study(data,year,check):
    days,bars=data[:2]
    assert days[-1]<'2024'
    cells={}
    def observe(i,g,names,c,vol,y):
        dates=days[i-231:i+1]
        rows=np.array([[(bars[s][d]['o'],bars[s][d]['c']) for d in dates] for s in names])
        np.testing.assert_array_equal(rows[:,-22:,1],c)
        a,b=signal(rows[:,:,0],rows[:,:,1],vol)
        cells.setdefault(i,{})[g]=[bounds(w,y) for w in (a,b,a-b)]
    audit=rd.audit(data,year,check,observe)
    assert audit==json.loads((tr.HERE/'range_downside_result.json').read_text())[str(year)]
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
    check=tr.idle_check()
    check()
    x=np.zeros((2,231),bool)
    x[0,-1]=x[1,0]=True
    assert list(surprise(x))==[10,-1]
    early=study(rd.rp.load(check)[0],2022,check)
    later=study(rd.ac.vintage.load(check)[2],2023,check)
    check()
    publish(tr.HERE/'ordered_reversal_result.json',dict(early=early,later=later,promotion=False))
