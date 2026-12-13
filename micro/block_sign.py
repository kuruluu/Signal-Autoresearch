"""Supplement to selection.py. No modification of archived bootstrap outcomes."""
import selection
import hashlib
import itertools
import json
import numpy as np

FROZEN="9e598a975f85c92a4d4d6e6b5bc08f80b49b8d98ac5c93c68aa0c1e663439022"


def pvalues(blocks,signs):
    if not np.isfinite(blocks).all() or blocks.ndim!=2:
        raise ValueError("invalid contrast")
    scale=np.linalg.norm(blocks,axis=0)
    active=scale>1e-12
    if not active.any():
        return np.ones(len(scale))
    z=blocks[:,active]/scale[active]
    peak=(signs@z).max(1)
    p=np.ones(len(scale))
    p[active]=(1+(peak[:,None]>=z.sum(0)-1e-12).sum(0))/(len(signs)+1)
    return p


def test(contrasts):
    if len(contrasts)!=112:
        raise ValueError("family size changed")
    x=np.column_stack(list(contrasts.values()))
    rng=np.random.default_rng(41373)
    signs=rng.choice([-1.,1.],size=(9999,17))
    p=pvalues(x.reshape(17,10,-1).sum(1),signs)
    old=json.loads((selection.HERE/"selection_results.json").read_text())["contrasts"]
    if set(old)!=set(contrasts):
        raise ValueError("family changed")
    for i,k in enumerate(contrasts):
        np.testing.assert_allclose(x[:,i].mean(),old[k]["estimate"],atol=1e-12)
    return dict(zip(contrasts,p.tolist()))


def calibration():
    signs=np.array(list(itertools.product([-1.,1.],repeat=4))[:-1])
    np.testing.assert_allclose(pvalues(np.ones((4,1)),signs),[1/16])
    np.testing.assert_allclose(pvalues(np.array([[1.,1.,0.]]*4),signs),[1/16,1/16,1])
    rng=np.random.default_rng(57298)
    result={}
    for serial in (0.,.25):
        counts=[0,0,0]
        for _ in range(1000):
            shocks=.65*rng.normal(size=(171,1))+rng.normal(size=(171,12))
            x=shocks[1:]+serial*shocks[:-1]
            signs=rng.choice([-1.,1.],size=(999,17))
            for i,shift in enumerate([0.,.45,.06]):
                blocks=x.reshape(17,10,12).sum(1)
                blocks[:,0]+=shift*10
                p=pvalues(blocks,signs)
                counts[i]+=int((p.min() if not shift else p[0])<=.05)
        result[str(serial)]=dict(null=counts[0],strong=counts[1],weak=counts[2],flag=counts[0]>65)
    return result


if __name__=="__main__":
    here=selection.HERE
    if hashlib.sha256((here/"SELECTION_V2.md").read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=FROZEN:
        raise ValueError("protocol drift")
    controls=calibration()
    report=selection.calculate(test)
    old=json.loads((here/"selection_results.json").read_text())
    if report["models"]!=old["models"]:
        raise ValueError("changed paths")
    out=dict(registration=FROZEN,controls=controls,p=report["contrasts"])
    path=here/"sign_results.json"
    if path.exists():
        if out!=json.loads(path.read_text()):
            raise ValueError("results changed")
    else:
        path.write_text(json.dumps(out,indent=2)+"\n")
    print(controls, min(out["p"].values()))
