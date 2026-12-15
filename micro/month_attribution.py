"""Post hoc decomposition of frozen SPY calendar contrasts."""
import json
import numpy as np
import month_start as parent
tr=parent.tr


def run(check):
    ref=parent.run(check)
    assert ref==json.loads((tr.HERE/"month_start_result.json").read_bytes())
    raw=parent.engine.SOURCE.read_bytes()
    assert parent.engine.hashlib.sha256(raw).hexdigest()==parent.engine.DIGEST
    data=json.loads(raw)
    days=sorted(data["opens"])
    rows=[]
    for month in parent.decisions(days):
        dates=[d for d in days if d[:7]==month]
        def move(i):
            cash=sum(data["dividends"].get(d,0.) for d in dates[i+1:i+6])
            return 10000*((data["opens"][dates[i+5]]+cash)/data["opens"][dates[i]]-1)
        rows.append([move(1),move(11),np.mean([move(i) for i in range(6,len(dates)-5)])])
    a=np.array(rows)
    np.testing.assert_allclose(a.mean(0)[:2],ref["gross_bp"],rtol=0,atol=1e-9)
    d=a[:,0]-a[:,1]
    check()
    return dict(reference_bp=float(a[:,2].mean()),relative_bp=(a[:,:2]-a[:,2:]).mean(0).tolist(),
                positive_months=int((d>0).sum()),trimmed_bp=float(np.sort(d)[:-3].mean()),
                year_bp={str(2016+i):float(v.mean()) for i,v in enumerate(d.reshape(8,12))})


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"month_attribution_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
