"""Decompose standalone pressure rank correlation on fixed forecast dates."""
import json
import numpy as np
import etf_close_location as parent
tr=parent.tr


def project(x,p):
    b=np.linalg.lstsq(x,p,rcond=None)[0]
    q,r=np.linalg.qr(x,mode='reduced')
    np.testing.assert_allclose(b,np.linalg.solve(r,q.T@p),atol=1e-10,rtol=0)
    return b


def attribution(z,y,ret):
    p=z[:,:,-1]
    extra=parent.dg.design([ret])
    controls=np.concatenate([z[:,:,:4],extra],axis=2)
    target=parent.dg.design([y])[78:,:,0]
    raw=(p[78:]*target).mean(1)
    np.testing.assert_allclose(raw,parent.panel.corr(p[78:],y[78:]),atol=1e-12)
    out={}
    for k,label in [(1,'momentum'),(4,'baseline'),(5,'plus_five_day')]:
        predicted=[]
        for j in range(78,len(p),26):
            x=controls[:j-1,:,:k].reshape(-1,k)
            b=project(x,p[:j-1].ravel())
            predicted.extend(controls[j:j+26,:,:k]@b)
        fitted=np.array(predicted)
        remainder=p[78:]-fitted
        shared=(fitted*target).mean(1)
        unique=(remainder*target).mean(1)
        np.testing.assert_allclose(shared+unique,raw,atol=1e-12,rtol=0)
        out[label]={}
        for name,s in [('all',slice(None)),('first',slice(85)),('second',slice(85,None))]:
            out[label][name]=dict(explained=float(1-(remainder[s]**2).sum()/(p[78:][s]**2).sum()),
                raw=float(raw[s].mean()),shared=float(shared[s].mean()),residual=float(unique[s].mean()))
    return out


def run(check):
    check()
    x=np.array([[-1.],[1.],[-1.],[1.]])
    noise=np.array([1.,1.,-1.,-1.])
    np.testing.assert_allclose(project(x,2*x[:,0]+noise),[2.])
    np.testing.assert_allclose(project(x,noise),[0.],atol=1e-12)
    results=[]
    replay=parent.run(check,lambda *args:results.append(attribution(*args)))
    assert replay==json.loads((tr.HERE/'etf_close_location_result.json').read_bytes())
    check()
    return dict(zip(('sector','style'),results,strict=True))


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'etf_pressure_overlap_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for group,models in result.items():
        for name,row in models.items():
            print(group,name,*(round(row[s]['explained'],4) for s in ['all','first','second']),
                  *(round(row[s]['residual'],4) for s in ['all','first','second']))
