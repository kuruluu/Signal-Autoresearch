"""Post-hoc conditional slope audit. No model search."""
import json
import numpy as np
import spy_comovement as sc


def run(check):
    rows=[]
    annual={}
    def observe(x,y,beta,day,pred,label):
        z=x[:,-1]
        slopes=[]
        for k in (1,5,6):
            a=x[:,:k]
            residual=z-a@np.linalg.lstsq(a,z,rcond=None)[0]
            slopes.append(residual@y/(residual@residual))
        assert abs(slopes[-1]-beta)<1e-9
        rows.append([*slopes,1-residual.var()/z.var()])
        u,v=(pred-label)**2
        annual.setdefault(day[:4],[]).append(float(u-v))
    ref=sc.run(check,observe)
    assert ref==json.loads((sc.tr.HERE/"spy_comovement_result.json").read_bytes())
    a=np.array(rows)
    return dict(median_slopes=np.median(a[:,:3],axis=0).tolist(),
                positive_windows=(a[:,:3]>0).sum(0).tolist(),
                median_explained=float(np.median(a[:,3])),
                annual_paired_sums={k:sum(v) for k,v in annual.items()})


if __name__=="__main__":
    result=run(sc.tr.idle_check())
    path=sc.tr.HERE/"spy_attribution_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
