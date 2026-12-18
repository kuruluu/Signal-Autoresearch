"""Leakage and power fixtures independent of market data."""
import numpy as np
import source_impact as m

def test():
    rng=np.random.default_rng(44)
    x=rng.normal(size=(150,63))*.02
    vol=rng.lognormal(size=x.shape)
    n=rng.lognormal(size=x.shape)
    for t in range(1,63):
        x[:,t]-=.006*np.sign(x[:,t-1])*vol[:,t-1]
    c=100*np.exp(x.cumsum(1))
    v=vol*1e6/c
    a,controls,b=m.features(c,v,n,False)
    assert np.median(b)<-.002
    z,other,b2=m.features(c,v,n,True)
    np.testing.assert_allclose(b,b2,atol=1e-10)
    w=m.weights(a,controls,False)
    np.testing.assert_allclose(w,m.weights(z,other,True),atol=1e-8)
    c[:,-1]*=1.2
    np.testing.assert_array_equal(b,m.features(c,v,n,False)[2])
    assert m.ranks.bounded(w,w)[0]>.8
    noise=rng.normal(0,.08,(50,11,4))
    groups=list(range(11))
    assert not m.summarize(noise,groups,b)['passed']
    noise[0,1]=np.nan
    assert m.summarize(noise+.08,groups,b)['passed']
    print('PASS slope, independent fits, chronology, planted and null',np.median(b))

if __name__=='__main__':
    test()
