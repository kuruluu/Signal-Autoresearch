"""Conditional attribution with unchanged chronological information sets."""
import json
import numpy as np
import spy_vix as sv
tr=sv.tr


def run(check):
    scores={k:{"earlier":[],"later":[]} for k in ("range_given_vix","vix_only","joint")}
    slopes={"earlier":[],"later":[]}
    def observe(day,x,y,t,actual,pred):
        period="earlier" if day<"2016" else "later"
        losses=[]
        betas=[]
        for idx in (list(range(8)),[*range(8),9],list(range(10))):
            a=x[:,idx]
            b=np.linalg.lstsq(a,y,rcond=None)[0]
            z=t[idx]@b
            lv=z+np.log(np.exp(y-a@b).mean())
            ref=sv.audit.estimate(a[:,1:],y,t[idx][1:])
            np.testing.assert_allclose([z,lv],ref[:2],rtol=0,atol=1e-8)
            betas.append(b)
            delta=actual-lv
            losses.append(((actual-z)**2,np.expm1(delta)-delta))
        np.testing.assert_allclose([z,lv],pred[1],rtol=0,atol=1e-9)
        slopes[period].append(b[-2])
        for k,j,l,slope in (("range_given_vix",1,2,b[-2]),("vix_only",0,1,betas[1][-1]),("joint",0,2,b[-1])):
            scores[k][period].append((day,[losses[j][0],losses[l][0],losses[j][1]-losses[l][1],slope]))
    parent=sv.run(check,observe)
    assert parent==json.loads((tr.HERE/"spy_vix_result.json").read_bytes())
    report={}
    for k,periods in scores.items():
        report[k]={}
        for period,rows in periods.items():
            stats=sv.summary(rows)
            stats["adjusted_p"]=min(1.,stats["adjusted_p"]*3)
            stats["passes"]=stats["passes"] and stats["adjusted_p"]<=.05
            if k=="joint":
                stats["range_slope"]=float(np.median(slopes[period]))
                stats["passes"]=stats["passes"] and stats["range_slope"]>0
            report[k][period]=stats
    for period in slopes:
        def ratio(k):
            return 1-report[k][period]["gain"]
        assert abs(ratio("vix_only")*ratio("range_given_vix")-ratio("joint"))<1e-10
    check()
    return report


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_vix_ablation_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for key,group in result.items():
        print(key,[(row["gain"],row["adjusted_p"],row["passes"]) for row in group.values()])
