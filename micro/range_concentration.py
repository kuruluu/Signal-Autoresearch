"""Attribution with fixed historical alert selections, no rebalancing."""
import json
import numpy as np
import range_alert as ra


def analyze(rows,prior=None):
    names=sorted(rows)
    a=np.array([rows[s] for s in names])
    gain=a[:,0]-a[:,1]
    top=sorted((s for s,g in zip(names,gain) if g>0),key=lambda s:(rows[s][1]-rows[s][0],s))[:5]
    def remove(group):
        keep=np.array([s not in group for s in names])
        h,b,w,v=a[keep,:4].sum(0)
        assert min(w,v)>0
        return [float(h-b),float(h/w-b/v)]
    pos=gain[gain>0]
    total=float(gain.sum())
    worst=total-max(0.,float(gain.max()))
    assert abs(worst-min([total]+[remove([s])[0] for s in names]))<1e-11
    five=remove(top)
    transfer=remove(prior) if prior is not None else []
    out=dict(gain=total,positive=len(pos),repeated_positive=int(((a[:,4]>=2)&(gain>0)).sum()),
             effective=float(pos.sum()**2/(pos@pos)) if len(pos) else 0.,
             share=float((total-five[0])/pos.sum()) if len(pos) else 0.,
             worst_single=worst,worst_five=five,development_list=transfer,
             resilient=bool(min([worst]+five+transfer)>1e-12))
    return out,top


def run(check):
    check()
    fixed={str(i):[float(i==0),0.,1.,1.,int(i==0)] for i in range(10)}
    assert not analyze(fixed)[0]["resilient"]
    assert analyze({s:[1.,0.,1.,1.,2] for s in fixed})[0]["resilient"]
    cells={"development":[],"q4":[]}
    def observe(day,names,y,base,direct,aug):
        assert len(set(names))==len(names)
        assert np.isfinite(y[base+direct+aug>0]).all()
        cells["q4" if day>="2023-10-02" else "development"].append(
            (names,abs(y)>=.05,base,direct,aug))
    report=ra.run(check,named_observer=observe)
    assert report==json.loads((ra.ac.tr.HERE/"range_alert_result.json").read_bytes())
    result={}
    for label,j in (("augmented",4),("direct",3)):
        prior=None
        result[label]={}
        for period,group in cells.items():
            check()
            assert len(group)==report[period]["n"]*11
            rows={}
            for cell in group:
                for s,y,b,w in zip(*cell[:3],cell[j],strict=True):
                    if w+b>0:
                        v=rows.setdefault(s,np.zeros(5))
                        v[:4]+=np.array([w*y,b*y,w,b])/len(group)
                        v[4]+=int(y and w>b)
            out,prior=analyze(rows,prior)
            rates=report[period]["rates"]
            assert abs(out["gain"]-(rates[j-1][0]-rates[1][0]))<1e-11
            result[label][period]=out
    check()
    return result


if __name__=="__main__":
    report=run(ra.ac.tr.idle_check())
    path=ra.ac.tr.HERE/"range_concentration_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==report
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
