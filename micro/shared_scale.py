"""Synthetic diagnostic for spurious directional interpretations."""
from pc_forecast import np, Path, publish
import json


def correlation(x,y):
    a=x-x.mean(1,keepdims=True)
    b=y-y.mean(1,keepdims=True)
    return (a*b).sum(1)/np.sqrt((a*a).sum(1)*(b*b).sum(1))


def run():
    here=Path(__file__).parent
    cutoff=json.loads((here/'pc_calibration_result.json').read_text())['results']['later']['corr']
    rng=np.random.default_rng(819)
    scale=np.ones(200)
    scale[95:105]=6
    data={rho:[] for rho in (0.,.3,-.3)}
    for _ in range(100):
        x,e=rng.normal(size=(2,100,200))
        for rho,rows in data.items():
            y=rho*x+np.sqrt(1-rho*rho)*e
            a,b=x*scale,y*scale
            np.testing.assert_array_equal(a*b>0,x*y>0)
            base=correlation(x,y)
            np.testing.assert_allclose(base,correlation(a/scale,b/scale),atol=1e-12)
            balanced=.5*sum(((a*s>0)&(b*s>0)).sum(1)/(b*s>0).sum(1) for s in [-1,1])
            rows.append(np.column_stack([base,correlation(a,b),
                correlation(a[:,scale==1],b[:,scale==1]),balanced]))
    out={}
    for rho,rows in data.items():
        mat=np.vstack(rows)
        assert np.max(abs(mat.mean(0)[:3]-rho))<.015
        out[str(rho)]={'balanced_mean':float(mat[:,3].mean())}
        for name,r in zip(('constant','stress','excluded'),mat.T[:3]):
            out[str(rho)][name]=dict(mean=float(r.mean()),sd=float(r.std()),
                tail=int(sum(r<=cutoff)),joint=int(sum((r<=cutoff)&(abs(mat[:,3]-.5)<=.03))))
    return dict(results=out,paths=10000,cutoff=cutoff,promotion=False)


if __name__=='__main__':
    publish(Path(__file__).with_name('shared_scale_result.json'),run())
