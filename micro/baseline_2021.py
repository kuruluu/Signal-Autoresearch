from baseline_panel import np,rd,tr,rank,bounds,publish,json,KEYS,factors,controls
import panel_2021
import stock_reversal as sr
import math


def mid(v):
    ordered=sorted(v)
    a=np.array([ordered.index(t)+(ordered.count(t)-1)/2 for t in v])
    return a-a.mean()


def run():
    check=tr.idle_check()
    check()
    data,report=panel_2021.load(check)
    assert report==json.loads((tr.HERE/'panel_2021_result.json').read_text())
    days,bars,eligible,cash,struct=data
    cells=[]
    m=[]
    unknown=complete=0
    for d,groups in sorted(eligible.items()):
        check()
        i=days.index(d)
        start,end=days[i+1],days[i+6]
        m.append(rd.ac.vintage.mature(end,days[-1]))
        block=[]
        for g,names in sorted(groups.items()):
            c=np.array([[bars[s][t]['c'] for t in days[i-21:i+1]] for s in names])
            vol=(c[:,1:]/c[:,:-1]-1).std(1)
            vals=factors(c,vol,rd.feature(names,bars,days,i))
            y=np.array([sr.outcome(s,start,end,bars,cash,struct)[0] for s in names],float)
            for s,v in zip(names,y):
                if not np.isfinite(v):
                    unknown+=1
                    continue
                p=bars[s][start]['o']
                profit=bars[s][end]['o']-p+math.fsum(cash[s].get(t,0.) for t in days[i+2:i+7])
                assert abs(profit/p-v)<1e-12
            result=np.array([bounds(rank(w),y) for w in vals])
            if np.isfinite(y).all():
                complete+=1
                a=mid(y)
                for w,z in zip(vals,result):
                    b=mid(w)
                    denom=math.sqrt((a@a)*(b@b))
                    assert max(abs(z-(a@b/denom if denom else 0.)))<1e-10
            block.append(result)
        cells.append(block)
    mat=np.array(cells)
    assert mat.shape==(50,11,6,2) and unknown==34
    out={}
    for j,k in enumerate(KEYS):
        check()
        a=mat[:,:,j,0]
        v=a.mean(1)
        halves=[float(h.mean()) for h in np.array_split(v,2)]
        worst=min(float(np.delete(a,h,axis=1).mean()) for h in range(11))
        mature=float(v[m].mean())
        rng=np.random.default_rng(819)
        hits=0
        for _ in range(20):
            ix=((rng.integers(50,size=(1000,13,1))+np.arange(4))%50).reshape(1000,-1)[:,:50]
            hits+=int(sum(v[ix].mean(1)>=2*v.mean()-1e-12))
        p=min(1.,6*(1+hits)/20001)
        out[k]=dict(bounds=mat[:,:,j].mean((0,1)).tolist(),halves=halves,worst=worst,mature=mature,
                    adjusted=p,passed=bool(v.mean()>=.02
                    and min(halves+[worst,mature])>0 and p<=.05))
    check()
    publish(tr.HERE/'baseline_2021_result.json',dict(results=out,unknown=unknown,complete=complete,promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    run()
