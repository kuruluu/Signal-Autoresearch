"""Fixed sector-relative range forecast and component tests."""
import math
import json
import numpy as np
import attention_combination as ac


def measure(x):
    o,h,l,c=x.transpose(2,0,1)
    if not np.isfinite(x).all() or l.min()<=0 or np.any(h<np.maximum(o,c)) or np.any(l>np.minimum(o,c)):
        raise ValueError("invalid OHLC")
    return (np.log(h/l)**2).mean(1)


def feature(names,bars,days,i):
    data=np.array([[[bars[s][d][k] for k in ("o","h","l","c")]
                    for d in days[i-20:i+1]] for s in names],float)
    assert data.shape==(len(names),21,4)
    v=measure(data)
    ref=[sum(math.log(h/l)**2 for _,h,l,_ in rows)/21 for rows in data]
    np.testing.assert_allclose(v,ref,rtol=1e-12,atol=1e-15)
    return ac.ef.percentile(v)


def run(check):
    x=np.array([[[10,10,10,10]],[[10,12,9,10]]],float)
    assert measure(x)[0]==0 and measure(x)[1]>0
    np.testing.assert_allclose(measure(x),measure(11*x))
    try:
        measure(x[:,:,[0,2,1,3]])
    except ValueError:
        pass
    else:
        raise AssertionError("invalid prices accepted")
    return ac.run(check,feature,"range",ac.PAIRS+(("base","count"),))


if __name__=="__main__":
    report=run(ac.tr.idle_check())
    path=ac.tr.HERE/"range_risk_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for key,r in report.items():
        print(key,[r[g]["gain_bounds"][0] for g in ("development","q4","lag")],r["adjusted_p"],r["passes"])
