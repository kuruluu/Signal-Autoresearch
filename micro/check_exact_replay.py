"""Synthetic replay integration checks. No price archives or worker mutations."""
import exact_replay as e
import numpy as np
from types import FunctionType,SimpleNamespace

def run():
    rng=np.random.default_rng(819)
    t=np.arange(260,1500,5)
    c=np.exp(rng.normal(0,.01,(1510,9)).cumsum(0))
    v=rng.lognormal(size=c.shape)
    fields=dict(close=c,volume=v,dollar=c*v)
    data=None,['2019']*len(c),c,c,None,fields,None,None
    y=rng.normal(0,.01,(248,9))
    source=e.a.evaluate
    reference=FunctionType(source.__code__,dict(source.__globals__,dp=SimpleNamespace(inputs=lambda _: (data,t,y))))
    for k in ('jump','serial'):
        r=dict(anchor=k,partner='liquidity',sign=1,formula=e.a.tree(k,'liquidity'))
        old=e.a.design(data,t,r,False)
        new=e.corrected(data,t,r)
        assert old.shape==new.shape and (abs(old-new)>1e-12).any()
        expected=reference('synthetic',r,False)
        actual=e.score(old,t,y,lambda:None)
        for key,value in expected.items():
            np.testing.assert_allclose(actual[key],value,atol=1e-10,rtol=1e-9)
        assert e.score(new,t,y,lambda:None)['n']==170
        print(k,'passed')
if __name__=='__main__':
    run()
