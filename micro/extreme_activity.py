"""Paired next-session activity forecasts with prior shock information."""
import json
import numpy as np
import activity_forecast as af


def shocks(c):
    assert c.shape[1]==22 and np.isfinite(c).all() and c.min()>0
    r=c[:,1:]/c[:,:-1]-1
    return [af.percentile(a) for a in (r.max(1),-r.min(1),np.argmax(abs(r),axis=1))]


def controls():
    af.controls()
    c=np.random.default_rng(893).integers(80,120,size=(48,22)).astype(float)
    c[0]=100
    c[1]=[80,120,60]+[60]*19
    rows=[]
    for row in c.tolist():
        r=[b/a-1 for a,b in zip(row,row[1:])]
        rows.append((max(r),-min(r),max(range(21),key=lambda i:abs(r[i]))))
    for z,v in zip(shocks(c),zip(*rows)):
        np.testing.assert_allclose(z,[(sum(a<b for a in v)+.5*v.count(b))/len(v) for b in v])
    np.testing.assert_allclose(shocks(2*c),shocks(c))


def run(check):
    check()
    controls()
    expected=json.loads((af.tr.HERE/"activity_forecast_result.json").read_bytes())
    result={}
    for year,load in [(2022,lambda:af.rd.rp.load(check)[0]),(2023,lambda:af.rd.ac.vintage.load(check)[2])]:
        data=load()
        assert af.evaluate(data,year,check)==expected[str(year)]
        result[str(year)]=af.evaluate(data,year,check,shocks)
        del data
    check()
    return result


if __name__=="__main__":
    result=run(af.tr.idle_check())
    path=af.tr.HERE/"extreme_activity_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
