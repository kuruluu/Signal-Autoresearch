"""Reconcile realized dollar gaps and separate signed risk from magnitude."""
import json
import numpy as np
from dispersion_book import setup, panel, ledger, tr


def sides(x):
    return np.column_stack([x,x<0,np.maximum(x,0),np.maximum(-x,0)])


def stats(x,alert,clean):
    n = len(x)
    values = sides(x)
    np.testing.assert_allclose(values[:,2]-values[:,3],x)
    def contrast(g):
        a = alert[g]
        assert a.any() and not a.all()
        return values[g[a]].mean(0)-values[g[~a]].mean(0)
    obs = np.vstack([contrast(g) for g in [np.arange(n),*np.array_split(np.arange(n),2),np.flatnonzero(clean)]])
    ix = ((np.random.default_rng(868).integers(n,size=(5000,(n+7)//8,1))
           +np.arange(8))%n).reshape(5000,-1)[:,:n]
    draws = np.array([contrast(g) for g in ix])
    p = np.minimum(1.,4*(1+(abs(draws-obs[0])>=abs(obs[0])).sum(0))/5001)
    return {k:dict(alert=float(values[alert,j].mean()),quiet=float(values[~alert,j].mean()),
                   differences=obs[:,j].tolist(),adjusted_p=float(p[j]),
                   passes=bool(p[j]<=.05 and (obs[:,j]*obs[0,j]>0).all()))
            for j,k in enumerate(("signed","underperformance","upside","downside"))}


def run(check):
    data,t,_,plans,_,replay,alert,clean = setup(check)
    ret = panel.labels(data[2],data[6],t,5)
    gross = {k:(w*ret).sum(1) for k,w in plans.items()}
    spread = gross["top"]-gross["equal"]
    prior = json.loads((tr.HERE/"dispersion_active_result.json").read_bytes())["sector"]["trailing"]
    for mask,key in [(alert,"inside"),(~alert,"outside")]:
        assert abs(abs(spread[mask]).mean()-prior[key])<1e-12
    result = stats(spread,alert,clean)
    result["basket_losses"] = {k:[float(np.maximum(-v[g],0).mean()) for g in (alert,~alert)]
                                for k,v in gross.items()}
    old = json.loads((tr.HERE/"dispersion_book_result.json").read_bytes())
    ideal = {k:float(10000*np.prod(1+v)) for k,v in gross.items()}
    result["ideal"] = ideal
    books = {}
    for bp in (0,5,15):
        check()
        books[bp] = {}
        for name in ("top","alert","constant"):
            b = replay(data,t,plans[name],"rank",bp,model=name)
            h = ledger.active.get()[-1]
            assert abs(h.summary["fees"]-b["fees"])<1e-6
            if bp:
                for key in ("ending","fees"):
                    assert b[key] == old[str(bp)][name][key]
            books[bp][name] = b
    for name in ("alert","constant"):
        start = ideal[name]-ideal["top"]
        def gap(bp,key):
            return books[bp][name][key]-books[bp]["top"][key]
        zero = gap(0,"ending")
        for bp in (5,15):
            net,fees = gap(bp,"ending"),gap(bp,"fees")
            parts = dict(allocation=start,execution=zero-start,path=net+fees-zero,direct=-fees)
            assert abs(sum(parts.values())-net)<1e-7
            result[name+str(bp)] = dict(**parts,net=net)
    check()
    return result


if __name__ == "__main__":
    with ledger.capture("dispersion-attribution"):
        result = run(tr.idle_check())
    dest = tr.HERE/"dispersion_attribution_result.json"
    if dest.exists() and json.loads(dest.read_bytes()) != result:
        raise ValueError("replay drift")
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
