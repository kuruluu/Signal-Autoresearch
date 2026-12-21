import tail_cal as tc
from tail_cal import np,mh,publish,Path,sqrt
import json


def features(v):
    s=v.std(ddof=1)
    return [1,np.log(s/.01),v.sum()/(sqrt(20)*s),10*tc.prob(s*sqrt(5))[0],
            2*(np.minimum(v,0)**2).sum()/(v@v)-1]


def forecast(t,x,y,check):
    out=[]
    for i in np.flatnonzero(t>=505):
        if i%50==0:
            check()
        n=np.searchsorted(t+6,t[i],side='right')
        row=[]
        for k in (5,4):
            a=x[:n,:k]
            reg=np.eye(k)*sqrt(10)
            reg[0,0]=0
            b=np.linalg.solve(a.T@a+reg.T@reg,a.T@y[:n])
            if i%20==0:
                alt=np.linalg.lstsq(np.vstack([a,reg]),np.r_[y[:n],np.zeros(k)],rcond=None)[0]
                np.testing.assert_allclose(b,alt,atol=1e-10)
            row.append(float(np.clip(x[i,:k]@b,0,1)))
        out.append([y[i],*row,x[i,3]/10])
    return np.array(out)


def controls():
    rng=np.random.default_rng(819)
    t=np.arange(20,6020,5)
    x=np.array([features(v) for v in rng.normal(0,.01,(len(t),20))])
    u=rng.random(len(t))
    gains=[]
    for p in [.5,.5+.48*np.sign(x[:,4])]:
        y=(u<p).astype(float)
        a=forecast(t,x,y,lambda:None)
        loss=((a[:,1:3]-a[:,0,None])**2).mean(0)
        gains.append(float(1-loss[0]/loss[1]))
    assert gains[0]<.01 and gains[1]>.1
    y[t>=500]=1-y[t>=500]
    b=forecast(t[:99],x[:99],y[:99],lambda:None)
    np.testing.assert_array_equal(a[0,1:],b[0,1:])
    return gains


def run():
    check=mh.tr.idle_check()
    check()
    days,o,d=mh.inputs()
    r=(o[1:]+d[1:])/o[:-1]-1
    t=np.array([i for i in range(20,len(days)-6,5) if not days[i]<'2016'<=days[i+6]])
    x=np.array([features(r[i-20:i]) for i in t])
    y=np.array([(o[i+6]+sum(d[i+2:i+7]))/o[i+1]-1<=-.02 for i in t],float)
    a=forecast(t,x,y,check)
    ref=json.loads(Path(__file__).with_name('tail_cal_result.json').read_text())['results']
    early=np.array([days[i]<'2016' for i in t if i>=505])
    out={}
    for k,ix in [('early',early),('later',~early)]:
        rec=tc.score(a[ix],check)
        assert rec['events']==ref[k]['events'] and rec['n']==ref[k]['n']
        assert abs(rec['brier'][2]-ref[k]['brier'][0])<1e-12
        out[k]=rec
    check()
    publish(Path(__file__).with_name('down_share_result.json'),dict(results=out,promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    print(controls())
    run()
