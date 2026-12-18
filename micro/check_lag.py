"""Offline design tests for the lagged market transfer."""
import numpy as np
import source_lag as test

def run():
    print(test.controls())
    rng=np.random.default_rng(44)
    market=rng.normal(0,.02,50)
    lag=np.linspace(-.9,.9,100)
    returns=market[:,None]+np.roll(market,1)[:,None]*lag+rng.normal(0,.002,(50,len(lag)))
    c=np.exp(np.vstack([np.zeros(100),np.log1p(returns)]).cumsum(0)).T
    spy=np.cumprod(np.r_[1,1+market])
    days=np.arange(251)
    prices=np.array([np.interp(days,days[::5],row) for row in c])
    index=np.interp(days,days[::5],spy)
    vol=rng.lognormal(size=prices.shape)
    s,z,d=test.features(prices,vol,index,False)
    a,b,e=test.features(prices,vol,index,True)
    for u,v in zip((s,z,d),(a,b,e)):
        np.testing.assert_allclose(u,v,atol=1e-9)
    assert np.corrcoef(s,lag*np.sign(market[-1]))[0,1]>.98
    changed=prices.copy()
    changed[:,-5:]*=1.3
    np.testing.assert_array_equal(test.features(changed,vol,index,False)[0],s)
    def fixture(effect):
        return [{i:[effect,noise+effect,noise+effect,effect,0,0,0] for i in range(11)}
                for noise in np.tile([.01,-.01],24)]
    assert test.summarize(fixture(.1))['passed']
    assert not test.summarize(fixture(0.))['passed']
    print('independent projections, date perturbation and gate controls passed')

if __name__=='__main__':
    run()
