"""Frozen diagnostics of pooled log variance errors."""
import json
import numpy as np
import sector_variance as sv
tr=sv.tr


def components(e):
    total=(e**2).mean(-1)
    common=e.mean(-1)**2
    relative=e.var(-1)
    np.testing.assert_allclose(total,common+relative,atol=1e-12,rtol=0)
    pair=sum((e[...,i]-e[...,j])**2 for i in range(9) for j in range(i))/81
    np.testing.assert_allclose(relative,pair,atol=1e-12,rtol=0)
    return np.stack([total,common,relative],axis=-1)


def summarize(base,alt,years,ix):
    d=base-alt
    def gain(mask):
        return float(d[mask].sum()/base[mask].sum())
    keep=np.ones(len(d),bool)
    top=np.argsort(-d,kind="stable")[:5]
    keep[top[d[top]>0]]=False
    halves=[gain(idx) for idx in np.array_split(np.arange(len(d)),2)]
    p=min(1.,float(3*(1+(d[ix].mean(1)>=2*d.mean()).sum())/5001))
    return dict(gain=gain(slice(None)),halves=halves,positive_days=int((d>0).sum()),
                worst_year=min(gain(years!=year) for year in np.unique(years)),
                omit_five=gain(keep),adjusted_p=p)


def run(check,cohort=None):
    np.testing.assert_allclose(components(np.ones(9)),[1,1,0])
    np.testing.assert_allclose(components(np.arange(-4,5)),[60/9,0,60/9])
    rows={}
    def observe(day,k,e):
        group=rows.setdefault(day,[])
        assert k==23+len(group)
        group.append(e)
    parent=sv.run(check,observe,cohort=cohort)
    if cohort is None:
        assert parent==json.loads((tr.HERE/"sector_variance_result.json").read_bytes())
    assert list(rows)==sorted(rows)
    errors=np.array(list(rows.values()))
    assert errors.shape==(251,3,9)
    a=components(errors)
    years=np.array([day[:4] for day in rows])
    ix=((np.random.default_rng(906).integers(251,size=(5000,32,1))+np.arange(8))%251).reshape(5000,-1)[:,:251]
    out={}
    for key,i,j in (("own",0,1),("spy_given_own",1,2),("both",0,2)):
        b,c=a[:,i],a[:,j]
        contribution=(b-c).mean(0)/b[:,0].mean()
        np.testing.assert_allclose(contribution[1:].sum(),parent[key]["gain"],atol=1e-12,rtol=0)
        total=summarize(b[:,0],c[:,0],years,ix)
        del total["adjusted_p"]
        rel=summarize(b[:,2],c[:,2],years,ix)
        out[key]=dict(common_contribution=float(contribution[1]),relative_contribution=float(contribution[2]),
                      common_gain=float(1-c[:,1].mean()/b[:,1].mean()),total=total,relative=rel,
                      lead=rel["gain"]>=.01 and min(rel["halves"]+[rel["omit_five"]])>0 and rel["adjusted_p"]<=.05)
    check()
    return out if cohort is None else dict(scores=parent,attribution=out)


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"sector_attribution_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for k,v in result.items():
        print(k,v["common_contribution"],v["relative_contribution"],v["total"]["omit_five"],v["relative"])
