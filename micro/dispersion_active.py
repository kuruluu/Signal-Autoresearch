"""Test forecast transfer to deviations of concentrated ETF baskets."""
import itertools
import json
import numpy as np
import dispersion_baseline as db
from dispersion_transfer import dt, panel, translation, features, inputs


def deviations(y, selected):
    triples = np.array(list(itertools.combinations(range(9), 3)))
    assert len(triples) == 84
    bench = y.mean(1)
    active = np.take_along_axis(y, selected, axis=1).mean(1)-bench
    fixed = y[:,triples].mean(2)-bench[:,None]
    return abs(active), abs(fixed).mean(1)


def outcomes(data, days, dates):
    p,ds,o,_,_,_,div,_ = data
    assert ds[-len(days):] == days
    i = dates+len(ds)-len(days)
    gross = (o[1:]+np.diff(div,axis=0))/o[:-1]
    momentum = np.array([gross[j-126:j].prod(0) for j in i])
    chosen = np.lexsort((np.broadcast_to(p.SYMBOLS,momentum.shape),-momentum))[:,:3]
    return deviations(panel.labels(o,div,i,5),chosen)


def rank(x, ix):
    # Midranks using frequencies, including repeated observations in blocks.
    _, code = np.unique(x,return_inverse=True)
    code = code.ravel()
    n = len(x)
    pos = code[ix]+n*np.arange(len(ix))[:,None]
    counts = np.bincount(pos.ravel(),minlength=n*len(ix)).reshape(-1,n)
    mid = counts.cumsum(1)-counts*.5-ix.shape[1]*.5
    r = np.take_along_axis(mid,code[ix],axis=1)
    return r/np.sqrt((r*r).sum(1,keepdims=True))


def correlations(a,b,y,ix):
    r = rank(y,ix)
    first,second = [(rank(x,ix)*r).sum(1) for x in (a,b)]
    return np.column_stack([first,second,first-second])


def run(check):
    x = np.array([1,2,2,4])
    np.testing.assert_allclose(correlations(x,-x,x,np.arange(4)[None,:]),[[1,-1,2]])
    np.testing.assert_allclose(rank(x,np.arange(4)[None,:]),[[-2**-.5,0,0,2**-.5]])
    np.testing.assert_allclose(deviations(np.ones((2,9)),np.array([[0,1,2],[3,4,5]])),0)
    # Pairwise comparisons give an independent midrank check on tied samples.
    for g in ([1,1,0,2,3],[0,2,3,3]):
        v = x[g]
        ref = np.array([sum(v < a)+.5*sum(v == a) for a in v])
        ref -= ref.mean()
        np.testing.assert_allclose(rank(x,np.array([g]))[0],ref/np.linalg.norm(ref))
    z,market,t,test,clean,days,_,dates = inputs(check)
    n = len(test)
    ix = ((np.random.default_rng(867).integers(n,size=(5000,(n+7)//8,1))
           +np.arange(8))%n).reshape(5000,-1)[:,:n]
    out = {}
    old = json.loads((translation.HERE/"dispersion_baseline_result.json").read_bytes())
    for name,(own,y),data in zip(("sector","style"),z,(panel.panel(),dt.cohort()[0])):
        check()
        target, fixed = outcomes(data,days,dates)
        X = np.column_stack([np.ones(len(t)),own,features(market,t)])
        a = np.array([db.predict(X,y,i,i-5) for i in test])
        b = own[test,1]
        cutoff = np.array([np.quantile(y[:i-5],.75) for i in test])
        assert (a>cutoff).sum() == old[name]["alerts"]
        subsets = [np.arange(n),*np.array_split(np.arange(n),2),np.flatnonzero(clean)]
        observed = np.vstack([correlations(a,b,target,g[None,:]) for g in subsets])
        draws = []
        for k,g in enumerate(np.array_split(ix,25)):
            if k%10 == 0:
                check()
            draws.append(correlations(a,b,target,g))
        p = np.minimum(1.,6*(1+(np.vstack(draws)>=2*observed[0]).sum(0))/5001)
        r = {}
        for j,key in enumerate(("model","trailing","difference")):
            values = observed[:,j]
            r[key] = dict(rho=float(values[0]),halves=values[1:3].tolist(),ex2020=float(values[3]),
                          adjusted_p=float(p[j]),passes=bool(values[0]>=.05 and min(values)>0 and p[j]<=.05))
            if j<2:
                alert = (a,b)[j]>cutoff
                r[key].update(alerts=int(alert.sum()),inside=float(target[alert].mean()),
                              outside=float(target[~alert].mean()))
        r["fixed_average_correlations"] = correlations(a,b,fixed,subsets[0][None,:])[0].tolist()
        out[name] = r
    check()
    return out


if __name__ == "__main__":
    report = run(translation.idle_check())
    path = translation.HERE/"dispersion_active_result.json"
    if path.exists() and json.loads(path.read_bytes()) != report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
