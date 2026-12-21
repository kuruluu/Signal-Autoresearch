import pc_forecast as pc
from pc_forecast import np,publish,Path
import month_history as mh
from math import atan,sin,pi,sqrt,erfc


def prob(s):
    z=.02/s
    a=atan(sqrt(3)/z)
    return [(a-2*sin(2*a)/3+sin(4*a)/12)/pi,erfc(z/sqrt(2))/2]


def controls():
    for s in [.004,.01,.02,.06]:
        u=np.linspace(0,1,50001)
        x=.02/s+u[:-1]/(1-u[:-1])
        v=8/(3*pi*sqrt(3))*(1+x*x/3)**-3/(1-u[:-1])**2
        assert abs((v.sum()-v[0]/2)/50000-prob(s)[0])<1e-8
    rng=np.random.default_rng(819)
    p=np.array(prob(.02))
    out=[]
    for i,x in enumerate([rng.standard_t(5,100000)*sqrt(.6),rng.normal(size=100000)]):
        y=x<=-1
        loss=((y[:,None]-p)**2).mean(0)
        assert loss.argmin()==i
        out.append([float(y.mean()),*loss.tolist()])
    return out


def score(a,check):
    y=a[:,0]
    p=a[:,1:]
    loss=(p-y[:,None])**2
    d=loss[:,1:]-loss[:,0,None]
    n=len(y)
    rng=np.random.default_rng(819)
    hits=np.zeros(2)
    for _ in range(40):
        check()
        ix=((rng.integers(n,size=(500,(n+7)//8,1))+np.arange(8))%n).reshape(500,-1)[:,:n]
        hits+=(d[ix].mean(1)>=2*d.mean(0)-1e-14).sum(0)
    adj=np.minimum(1,4*(1+hits)/20001)
    gain=d.mean(0)/loss.mean(0)[1:]
    halves=np.array([v.mean(0) for v in np.array_split(d,2)])
    return dict(n=n,events=int(y.sum()),forecast=p.mean(0).tolist(),brier=loss.mean(0).tolist(),
                gains=gain.tolist(),half_deltas=halves.tolist(),adjusted=adj.tolist(),
                screen=bool(min(gain)>=.01 and halves.min()>0 and max(adj)<=.05))


def run():
    check=mh.tr.idle_check()
    check()
    days,o,d=mh.inputs()
    r=(o[1:]+d[1:])/o[:-1]-1
    cash=d.cumsum()
    y=(o[5:]+cash[5:]-cash[:-5])/o[:-5]-1<=-.02
    groups={'early':[],'later':[]}
    for t in range(505,len(days)-6,5):
        if t%250==5:
            check()
        if days[t]<'2016'<=days[t+6]:
            continue
        s=r[t-20:t].std(ddof=1)*sqrt(5)
        assert y[t+1]==((o[t+6]+sum(d[t+2:t+7]))/o[t+1]-1<=-.02)
        groups['early' if days[t]<'2016' else 'later'].append([y[t+1],*prob(s),y[:t-4].mean()])
    out={k:score(np.array(v),check) for k,v in groups.items()}
    check()
    publish(Path(__file__).with_name('tail_cal_result.json'),dict(results=out,controls=controls(),promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    run()
