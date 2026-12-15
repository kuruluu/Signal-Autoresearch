"""Market and own range contribution to pooled sector variance forecasts."""
import csv
import json
import numpy as np
import panel
import spy_range as sr
tr=sr.tr


def fit(x,y,test):
    b=np.linalg.lstsq(x,y,rcond=None)[0]
    q,r=np.linalg.qr(x,mode="reduced")
    np.testing.assert_allclose(b,np.linalg.solve(r,q.T@y),atol=1e-8,rtol=0)
    resid=y-x@b
    assert abs(x.T@resid).max()<1e-6
    pred=test@b
    return pred,pred+np.log(np.exp(resid).mean()),b


def controls():
    x=np.random.default_rng(905).normal(size=(400,25))
    for k in (0.,1.):
        y=x[:,0]+k*x[:,-1]
        a,b,c=fit(x[:300],y[:300],x[300:])
        np.testing.assert_allclose([a,b],[y[300:],y[300:]],atol=1e-10)
        assert abs(c[-1]-k)<1e-10


def run(check,observer=None,*,cohort=None):
    check()
    controls()
    if cohort is None:
        data=panel.panel()
        bars=data[0].load(panel.DATA/"p06_sector_feasibility_bars.json",panel.BARS)
    else:
        data,bars=cohort
    p,days,o,c,_,_,cash,_=data
    assert not panel.audit(data)["exclusions"] and days[-1]=="2023-12-29"
    sd,so,div=sr.mh.inputs()
    start=sd.index(days[0])
    assert sd[start:]==days
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        spy=list(csv.DictReader(f))[start:]
    assert [r["date"] for r in spy]==days
    width=[]
    for j,s in enumerate(p.SYMBOLS):
        rows=bars[s][-len(days):]
        assert [r["t"][:10] for r in rows]==days
        np.testing.assert_array_equal([r["c"] for r in rows],c[:,j])
        width.append([np.log(r["h"]/r["l"])**2 for r in rows])
    width.append([np.log(float(r["high"])/float(r["low"]))**2 for r in spy])
    width=np.array(width).T
    op=np.column_stack([o,so[start:]])
    cl=np.column_stack([c,[float(r["close"]) for r in spy]])
    payouts=np.column_stack([np.diff(cash,axis=0),div[start+1:]])
    ro,rc=[(v[1:]+payouts)/v[:-1]-1 for v in (op,cl)]
    first=next(i for i,d in enumerate(days) if d>="2019")
    t=np.arange(first-5*((first-63)//5),len(days)-6,5)
    x,y=[],[]
    for i in t:
        z=np.stack([np.log(np.mean(r[i-k:i]**2,axis=0)) for r in (rc,ro) for k in (5,21,63)]
                   +[np.prod(1+rc[i-21:i],axis=0)-1],axis=1)
        v=np.log(width[i-4:i+1].mean(0))
        x.append(np.column_stack([np.eye(9),z[:9],np.tile(z[9],(9,1)),v[:9],np.full(9,v[9])]))
        target=np.mean(ro[i+1:i+6,:9]**2,axis=0)
        for j in range(9):
            ref=sum(((o[h,j]+(cash[h,j]-cash[h-1,j]))/o[h-1,j]-1)**2 for h in range(i+2,i+7))/5
            assert abs(target[j]-ref)<1e-12
        y.append(np.log(target))
    x,y=np.array(x),np.array(y)
    assert np.isfinite(x).all() and np.isfinite(y).all()
    scores=[]
    for j,i in enumerate(t):
        if i<first:
            continue
        if j%35==0:
            check()
        n=np.searchsorted(t+6,i)
        assert t[n-1]+6<i<=t[n]+6
        loss=[]
        for k in (23,24,25):
            pred,lv,b=fit(x[:n,:,:k].reshape(-1,k),y[:n].ravel(),x[j,:,:k])
            u=y[j]-lv
            if observer is not None:
                observer(days[i],k,pred-y[j])
            loss.append(((pred-y[j])**2,np.expm1(u)-u,b[-2:]))
        scores.append(loss)
    assert len(scores)==251
    ix=((np.random.default_rng(905).integers(251,size=(5000,32,1))+np.arange(8))%251).reshape(5000,-1)[:,:251]
    clean=np.array([days[i][:4]!="2020" for i in t if i>=first])
    result={}
    for key,a,b in (("own",0,1),("spy_given_own",1,2),("both",0,2)):
        base=np.array([row[a][0] for row in scores])
        gain=base-np.array([row[b][0] for row in scores])
        daily=gain.mean(1)
        q=float(np.mean([row[a][1]-row[b][1] for row in scores]))
        beta=np.median([row[b][2][-(b-a):] for row in scores],axis=0)
        pval=min(1.,float(3*(1+(daily[ix].mean(1)>=2*daily.mean()).sum())/5001))
        halves=[float(daily[h].mean()/base[h].mean()) for h in np.array_split(np.arange(251),2)]
        ex=float(gain[clean].mean()/base[clean].mean())
        worst=min(float(np.delete(gain,j,1).mean()/np.delete(base,j,1).mean()) for j in range(9))
        g=float(gain.mean()/base.mean())
        result[key]=dict(gain=g,halves=halves,excluding_2020=ex,worst=worst,qlike=q,
                         slopes=beta.tolist(),adjusted_p=pval,
                         passes=bool(g>=.01 and min(halves+[ex,worst,q,min(beta)])>0 and pval<=.05))
    check()
    return result


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"sector_variance_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
