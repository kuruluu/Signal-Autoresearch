"""Independent arithmetic and resampling controls. No market inputs."""
from statistics import mean,stdev
from math import sqrt
import numpy as np
import common_spreads as s

def reference(x):
    def ratio(values):
        return sqrt(12)*mean(values)/stdev(values)
    all_names=ratio([mean(row) for row in x])
    return np.array([all_names-ratio([mean([v for j,v in enumerate(row) if i!=j]) for row in x])
                     for i in range(5)])

def run():
    rng=np.random.default_rng(614)
    x=rng.normal(0,.03,(116,5))
    x[:,1]+=.05
    np.testing.assert_allclose(s.effects(x),reference(x.tolist()),atol=1e-12)
    assert s.effects(x)[1]>0
    duplicates=np.repeat(x[:,0:1],5,axis=1)
    np.testing.assert_allclose(s.effects(duplicates),0,atol=1e-12)
    for b in (3,12,24):
        g=np.random.default_rng(813000+b)
        resets=g.random((20,116))<1/b
        draws=g.integers(0,116,(20,116))
        paths=[]
        for r,u in zip(resets,draws):
            ix=[]
            for i in range(116):
                ix.append(u[i] if i==0 or r[i] else (ix[-1]+1)%116)
            paths.append(s.effects(x[ix]))
        center=s.effects(x)
        radius=np.quantile(abs(paths-center).max(axis=1),.95)
        np.testing.assert_allclose(s.band(x,b,20),np.column_stack([center-radius,center+radius]),atol=1e-12)
    try:
        s.calculate(x[:-1])
    except ValueError:
        print("Five omissions, duplicate control, calendar rejection and paired resampling passed")
        return
    raise AssertionError("incomplete panel accepted")

if __name__=="__main__":
    run()
