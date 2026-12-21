"""Exact centered midrank numerators for interaction replay. No production changes."""
import numpy as np

def units(x):
    x=np.asarray(x)
    if x.ndim<1 or not 1<=x.shape[-1]<=10000 or not np.isfinite(x).all():
        raise ValueError('require finite panel')
    a,b=x[..., :, None],x[..., None, :]
    return 2*(a>b).sum(-1,dtype=np.int64)+(a==b).sum(-1,dtype=np.int64)-x.shape[-1]

def interaction(x,y,sign):
    if np.shape(x)!=np.shape(y) or sign not in (-1,1):
        raise ValueError('panel or sign')
    return units(sign*units(x)*units(y))

def serial(day,t):
    day,t=np.asarray(day),np.asarray(t)
    if day.ndim!=2 or t.ndim!=1 or not len(t) or t.min()<21 or t.max()>=len(day):
        raise ValueError('insufficient serial history')
    # Only rank required rows. Earlier warmup values may be undefined.
    r=units(day[t[:,None]+np.arange(-21,1)])
    return (r[:,1:]*r[:,:-1]).sum(1)

def test():
    from fractions import Fraction
    from itertools import product
    def oracle(row):
        return [Fraction(sum(int(x>v)-int(x<v) for v in row),2*len(row)) for x in row]
    rows=list(product(range(3),repeat=4))
    x,y=map(np.asarray,zip(*product(rows,repeat=2)))
    out=interaction(x,y,1)
    assert np.array_equal(-out,interaction(x,y,-1))
    for a,b,z in zip(x.tolist(),y.tolist(),out.tolist()):
        expected=oracle([i*j for i,j in zip(oracle(a),oracle(b))])
        assert z==[v*8 for v in expected]
    day=np.random.default_rng(819).integers(0,6,(48,9)).astype(float)
    day[0]=np.nan
    t=np.array([22,30,45])
    values=serial(day,t)
    for i,row in zip(t,values):
        ranks=list(map(oracle,day[i-21:i+1].tolist()))
        assert list(row)==[324*sum(a*b for a,b in zip(col,col[1:])) for col in zip(*ranks)]
    day[31:]=0
    assert np.array_equal(values[:2],serial(day,t[:2]))
    try:
        units(day)
    except ValueError:
        pass
    else:
        raise AssertionError('nonfinite accepted')
    print(len(out),'paired panels, both signs, serial and availability checks passed')

if __name__=='__main__':
    test()
