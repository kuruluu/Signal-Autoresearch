import down_share as ds
from down_share import np,tc,mh,Path,publish,json
import csv


def bars(v,h,l,i):
    assert i>=19
    recent=slice(i-4,i+1)
    ratio=(1+v[recent].mean())/(1+v[i-19:i-4].mean())
    spread=np.log(h[recent]/l[recent]).mean()
    return np.log(ratio),np.log(max(.0001,spread)/.01)


def joint(t,x,y,check):
    rows=[]
    for i in np.flatnonzero(t>=505):
        if i%50==0:
            check()
        ix=t+6<=t[i]
        a=x[ix]
        reg=np.diag([0.]+[10.]*(a.shape[1]-1))
        coef=np.linalg.solve(a.T@a+reg,a.T@y[ix])
        if i%20==0:
            alt=np.linalg.lstsq(np.vstack([a,np.sqrt(reg)]),np.r_[y[ix],np.zeros(len(coef))],rcond=None)[0]
            np.testing.assert_allclose(coef,alt,atol=1e-10)
        rows.append(np.clip(x[i]@coef,0,1))
    return np.array(rows)


def controls():
    v=np.ones(40)
    h=v.copy()
    h[20:]=np.nan
    assert np.allclose(bars(v,h,v,19),[0,np.log(.01)])
    v[15:20]=3
    assert np.isclose(bars(v,h,v,19)[0],np.log(2))
    rng=np.random.default_rng(819)
    t=np.arange(20,5020,5)
    x=np.column_stack([np.ones(len(t)),rng.normal(size=(len(t),5))])
    y=(x[:,4]+x[:,5]>0).astype(float)
    mse=[]
    for k in (4,5,6):
        p=joint(t,x[:,:k],y,lambda:None)
        mse.append(float(np.mean((p-y[t>=505])**2)))
    assert mse[2]<mse[1]<mse[0]
    return mse


def run():
    check=mh.tr.idle_check()
    check()
    days,o,d=mh.inputs()
    with Path('research/replication_first/p118_execution_inputs/SPY_1993_2023.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert days==[a['date'] for a in rows]
    v,h,l=np.array([[float(a[k]) for a in rows] for k in ('volume','high','low')])
    assert np.isfinite([v,h,l]).all() and min(v)>=0 and min(l)>0 and min(h-l)>=0
    r=(o[1:]+d[1:])/o[:-1]-1
    t=np.array([i for i in range(20,len(days)-6,5) if not days[i]<'2016'<=days[i+6]])
    x=np.array([ds.features(r[i-20:i])[:4]+list(bars(v,h,l,i)) for i in t])
    y=np.array([(o[i+6]+sum(d[i+2:i+7]))/o[i+1]-1<=-.02 for i in t],float)
    ref=json.loads(Path(__file__).with_name('down_share_result.json').read_text())['results']
    early=np.array([days[i]<'2016' for i in t if i>=505])
    out={}
    for name,z in [('volume',x[:,:5]),('range',x[:,[0,1,2,3,5]]),('both',x)]:
        if name=='both':
            a[:,1]=joint(t,z,y,check)
        else:
            a=ds.forecast(t,z,y,check)
            np.testing.assert_allclose(a[:,1],joint(t,z,y,check),atol=1e-10)
        out[name]={}
        for k,ix in [('early',early),('later',~early)]:
            rec=tc.score(a[ix],check)
            np.testing.assert_allclose(rec['brier'][1:],ref[k]['brier'][1:],rtol=0,atol=1e-12)
            rec['adjusted']=[min(1.,3*p) for p in rec['adjusted']]
            rec['screen']=rec['screen'] and max(rec['adjusted'])<=.05
            out[name][k]=rec
    check()
    publish(Path(__file__).with_name('bar_risk_result.json'),dict(results=out,promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    print(controls())
    run()
