from pool_control import sample,np,rd,tr,KEYS,publish
from math import sqrt

BLOCKS=(4,8,12)
N=5000


def paths(a,b,n,k,seed,check):
    rng=np.random.default_rng([seed,n,k])
    out=np.zeros((N,2,len(KEYS)))
    for j in range(n):
        check()
        seq=a if j%2==0 else b
        ix=(rng.integers(49,size=(N,(49+k-1)//k,1))+np.arange(k))%49
        out[:,int(j>=n//2)]+=seq[ix.reshape(N,-1)[:,:49]].mean(1)
    return out*2/n


def upper(p):
    z=1.96
    return (p+z*z/(2*N)+z*sqrt(p*(1-p)/N+z*z/(4*N*N)))/(1+z*z/N)


def simulate(a,b,n,check):
    train=[paths(a,b,n,k,1911,check).mean(1) for k in BLOCKS]
    sd=train[0].std(0,ddof=1)
    assert min(sd)>0
    crit=max(float(np.quantile((v/sd).max(1),.975,method='higher')) for v in train)
    out={}
    for k in BLOCKS:
        halves=paths(a,b,n,k,3921,check)
        avg=halves.mean(1)
        limit=np.maximum(-halves.min(1),crit*sd-avg)
        floor=np.maximum(limit,.02-avg)
        null=float((limit<0).any(1).mean())
        assert np.array_equal(limit<.02,((avg+.02)/sd>crit)&((halves+.02)>0).all(1))
        out[str(k)]=dict(null=null,upper=upper(null),power=(limit<.02).mean(0).tolist(),
                         floor=(floor<.02).mean(0).tolist(),strong=(floor<.04).mean(0).tolist())
    return dict(critical=crit,scenarios=out)


def run():
    check=tr.idle_check()
    check()
    rng=np.random.default_rng(888)
    a=sample(rd.rp.load(check)[0],'early',rng,None,None,check)[0].mean(1)
    b=sample(rd.ac.vintage.load(check)[2],'later',rng,None,None,check)[0].mean(1)
    assert a.shape==b.shape==(49,6)
    results={str(n):simulate(a,b,n,check) for n in (2,4,8,16,32)}
    check()
    publish(tr.HERE/'screen_length_result.json',dict(results=results,keys=KEYS,promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
