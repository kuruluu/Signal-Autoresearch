from baseline_panel import np,rd,tr,publish
import panel_2021
import stock_reversal as sr
from stock_coverage import usable


def side(price):
    cents=round(price*100)
    if abs(price*100-cents)>1e-7:
        return 0
    n=cents%100
    return int(1<=n<=9)-int(91<=n<=99)


def endpoints(c,b,cash,broken,two):
    if not usable(b):
        return [np.nan]*4
    day=b['c']/b['o']-1
    gap=(b['o']+cash)/c-1
    total=(b['c']+cash)/c-1
    assert abs(total-gap-day*b['o']/c)<1e-10
    return [np.nan if broken else total,day,np.nan if broken else gap,two]


def controls():
    assert [side(v) for v in [9.90,9.91,9.99,10.,10.01,10.09,10.10,10.011]]==[0,-1,-1,0,1,1,0,0]
    np.testing.assert_allclose(endpoints(10,dict(o=9,c=10,v=10),1,False,0),[.1,1/9,0,0])


def study(data,year,check):
    days,bars,eligible,cash,events=data
    start=min(t for t in eligible if t.startswith(str(year)))
    names=sorted(s for group in eligible[start].values() for s in group)
    assert days[-1]<'2024'
    streak=dict.fromkeys(names,0)
    values=[]
    sizes=[]
    missing=np.zeros(4,int)
    for i,t in enumerate(days[:-3]):
        if i%20==0:
            check()
        groups={1:[],-1:[]}
        for s in names:
            table=bars[s]
            b=table.get(t)
            streak[s]=streak[s]+1 if usable(b) else 0
            if t<start or streak[s]<252 or b['c']<5:
                continue
            k=side(b['c'])
            if not k or sum(table[d]['v']*table[d]['c'] for d in days[i-20:i])<20e6:
                continue
            d=days[i+1]
            broken=any(a==d for a,_,_ in events.get(s,()))
            two=sr.outcome(s,d,days[i+3],bars,cash,events)[0]
            groups[k].append(endpoints(b['c'],table.get(d),cash.get(s,{}).get(d,0.),broken,two))
        if t<start or not all(groups.values()):
            continue
        limits=np.zeros((2,4))
        for k,rows in groups.items():
            a=k*np.clip(np.array(rows,float),-.1,.1)
            missing+=np.isnan(a).sum(0)
            limits+=np.array([np.nan_to_num(a,nan=z).mean(0) for z in [-.1,.1]])
        sizes.append([len(groups[1]),len(groups[-1])])
        values.append(limits*10000)
    a=np.array(values)
    n=len(a)
    out=dict(n=n,counts=np.sum(sizes,axis=0).tolist(),missing=missing.tolist())
    for j,key in enumerate(['total','day','gap','two']):
        check()
        v=a[:,0,j]
        halves=[float(x.mean()) for x in np.array_split(v,2)]
        omit=float(np.sort(v)[:-5].mean())
        rec=dict(bp=a[:,:,j].mean(0).tolist(),halves=halves,omit=omit)
        if j<2:
            rng=np.random.default_rng(321)
            hits=0
            for _ in range(20):
                ix=((rng.integers(n,size=(1000,(n+9)//10,1))+np.arange(10))%n).reshape(1000,-1)[:,:n]
                hits+=int(sum(v[ix].mean(1)>=2*v.mean()-1e-12))
            p=min(1.,6*(1+hits)/20001)
            rec.update(adjusted=p,passed=bool(n>=200 and min(halves+[omit])>0 and p<=.05 and (j==0 or v.mean()>=20)))
        out[key]=rec
    return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    out={}
    for y,load in [(2021,lambda:panel_2021.load(check)[0]),(2022,lambda:rd.rp.load(check)[0]),(2023,lambda:rd.ac.vintage.load(check)[2])]:
        out[str(y)]=study(load(),y,check)
    check()
    publish(tr.HERE/'dollar_boundary_result.json',dict(results=out,promotion=False))
