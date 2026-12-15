"""Incremental extreme-day opening versus intraday price composition."""
import json
import numpy as np
import loss_shock as ls


def contrast(c,o):
    assert o.shape==c[:,1:].shape and np.isfinite(o).all() and o.min()>0
    j=np.argmax(c[:,1:]/c[:,:-1],axis=1)
    r=np.arange(len(j))
    old,opening,last=c[r,j],o[r,j],c[r,j+1]
    overnight=np.log(opening/old)
    inside=np.log(last/opening)
    np.testing.assert_allclose(overnight+inside,np.log(last/old),atol=1e-12,rtol=0)
    return overnight-inside


def design(names,bars,days,i,c,volume,y):
    o=np.array([[bars[s][d]["o"] for d in days[i-20:i+1]] for s in names])
    value=ls.percentile(contrast(c,o))
    x=np.column_stack([ls.ac.ef.design(c,volume),ls.feature(names,bars,days,i),value])
    assert x.shape==(len(names),10)
    return x,abs(y)


def controls():
    c=np.array([[1.,2.,4.],[8.,4.,3.],[1.,2.,4.]])
    o=np.array([[2.,2.],[4.,3.],[1.,4.]])
    expected=np.log([2.,.75,.5])
    for k in (1.,17.):
        np.testing.assert_allclose(contrast(c*k,o*k),expected)
    ls.controls()


if __name__=="__main__":
    check=ls.tr.idle_check()
    check()
    controls()
    result={}
    for year,load in [(2022,lambda:ls.rd.rp.load(check)[0]),(2023,lambda:ls.ac.vintage.load(check)[2])]:
        result[str(year)]=ls.study(load(),year,check,alternative=design,seed=896,positive=False)
    check()
    path=ls.tr.HERE/"gap_shock_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
