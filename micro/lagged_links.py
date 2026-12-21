"""Outcome-free mechanism checks for a five-day peer transfer."""
import numpy as np

def peer(close,t):
    # Similarity window ends BEFORE the five sessions being propagated.
    if t<68 or t>=len(close):
        raise ValueError('history')
    x=np.asarray(close[t-68:t+1],dtype=float)
    if x.shape!=(69,9) or not np.isfinite(x).all() or x.min()<=0:
        raise ValueError('invalid panel')
    r=x[1:64]/x[:63]-1
    r-=r.mean(1,keepdims=True)
    if (r.std(0)<1e-12).any():
        raise ValueError('flat residual')
    corr=np.corrcoef(r.T)
    w=np.maximum(corr,0)
    np.fill_diagonal(w,0)
    total=w.sum(1,keepdims=True)
    uniform=(1-np.eye(9))/8
    weights=np.divide(w,total,out=uniform.copy(),where=total>1e-12)
    recent=x[-1]/x[-6]-1
    return (weights-uniform)@recent,weights

def check():
    rng=np.random.default_rng(819)
    x=np.exp(rng.normal(0,.01,(100,9)).cumsum(0))
    t=75
    y,w=peer(x,t)
    assert np.all(w.diagonal()==0) and w.min()>=0
    np.testing.assert_allclose(w.sum(1),1)
    z=x.copy()
    z[t+1:]=np.nan
    np.testing.assert_array_equal(peer(z,t)[0],y)
    z[t-4:t+1,0]*=2
    response,weights=peer(z,t)
    np.testing.assert_array_equal(weights,w)
    assert response[0]==y[0] and not np.allclose(response,y)
    perm=rng.permutation(9)
    np.testing.assert_allclose(peer(x[:,perm],t)[0],y[perm],atol=1e-12)
    np.testing.assert_allclose(peer(x*np.arange(1,10),t)[0],y,atol=1e-12)
    recent=x[t]/x[t-5]-1
    plain=(recent.sum()-recent)/8
    np.testing.assert_allclose(plain-plain.mean(),-(recent-recent.mean())/8)
    np.testing.assert_allclose(y,w@recent-plain,atol=1e-12)
    z=x.copy()
    z[t]=z[t-5]*1.05
    np.testing.assert_allclose(peer(z,t)[0],0,atol=1e-12)
    # Three linked clusters. Strongest within-cluster positive correlation.
    z=np.repeat(np.exp(rng.normal(0,.01,(100,3)).cumsum(0)),3,axis=1)
    z[t]=z[t-5]
    z[t,1]*=1.08
    delta,_=peer(z,t)
    np.testing.assert_allclose(delta[:3],[.03,0,.03],atol=1e-12)
    np.testing.assert_allclose(delta[3:],-.01,atol=1e-12)
    print('uniform alias, timing, permutation, scaling, common shock and planted links passed')

if __name__=='__main__':
    check()
