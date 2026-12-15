"""Direct within-sector advisory check, bounded missing magnitudes."""
import json
import numpy as np
import range_downside as rd
from extreme_forecast import percentile
tr=rd.tr


def coefficient(r,y):
    up,down=r.max(1),-r.min(1)
    keep=up!=down
    sign=(up[keep]>down[keep]).astype(float)
    if min(sign.sum(),len(sign)-sign.sum())<2:
        return None
    controls=np.column_stack([np.ones(len(sign)),percentile(r[keep].std(1)),
                              percentile(np.maximum(up,down)[keep])])
    residual=sign-controls@np.linalg.lstsq(controls,sign,rcond=None)[0]
    scale=residual@residual
    if scale<1e-8:
        return None
    weights=residual/scale
    target=np.minimum(abs(y[keep]),.2)
    bounds=[]
    for extreme in (weights<0,weights>0):
        z=np.where(np.isfinite(target),target,.2*extreme)
        ref=np.linalg.lstsq(np.column_stack([controls,sign]),z,rcond=None)[0][-1]
        assert abs(weights@z-ref)<1e-9
        bounds.append(float(weights@z))
    return bounds


def study(data,year,check):
    dates={}
    counts=[0,0,0]
    def observe(i,g,names,c,vol,y):
        r=c[:,1:]/c[:,:-1]-1
        counts[0]+=1
        counts[1]+=int((r.max(1)==-r.min(1)).sum())
        result=coefficient(r,y)
        if result is None:
            counts[2]+=1
        else:
            dates.setdefault(i,[]).append(result)
    parent=rd.audit(data,year,check,observe)
    assert parent==json.loads((tr.HERE/"range_downside_result.json").read_bytes())[str(year)]
    assert len(dates)==49
    a=np.array([np.mean(dates[i],axis=0) for i in sorted(dates)])
    mature=[rd.ac.vintage.mature(data[0][i+6],data[0][-1]) for i in sorted(dates)]
    ix=((np.random.default_rng(891).integers(49,size=(5000,13,1))+np.arange(4))%49).reshape(5000,-1)[:,:49]
    v=a[:,0]
    p=min(1.,float(2*(1+(v[ix].mean(1)>=2*v.mean()).sum())/5001))
    halves=[float(x.mean()) for x in np.array_split(v,2)]
    lag=float(v[mature].mean())
    return dict(cells=counts[0],ties=counts[1],excluded=counts[2],bounds=a.mean(0).tolist(),
                halves=halves,lag=lag,adjusted_p=p,passes=min(halves+[lag])>0 and p<=.05)


def run(check):
    check()
    rng=np.random.default_rng(892)
    r=rng.normal(size=(100,21))
    y=.01+.02*(r.max(1)>-r.min(1))
    np.testing.assert_allclose(coefficient(r,y),[.02,.02])
    y[:3]=np.nan
    a,b=coefficient(r,y)
    assert a<=.02<=b
    early=study(rd.rp.load(check)[0],2022,check)
    late=study(rd.ac.vintage.load(check)[2],2023,check)
    check()
    return {"2022":early,"2023":late}


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"shock_contrast_result.json"
    if path.exists() and json.loads(path.read_bytes())!=result:
        raise ValueError("replay drift")
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
