"""SPY risk forecasts from completed daily sector returns."""
import json
import numpy as np
import panel
import translation as tr


def sync(r):
    z=(r-r.mean(0))/r.std(0)
    a=(np.mean(z.sum(1)**2)-9)/72
    b=np.corrcoef(r.T)[np.triu_indices(9,1)].mean()
    assert abs(a-b)<1e-11
    return a


def forecast(x,y,t):
    preds=[]
    for a,b in ((x[:,:-1],t[:-1]),(x,t)):
        beta=np.linalg.lstsq(a,y,rcond=None)[0]
        q,r=np.linalg.qr(a,mode="reduced")
        pred=b@beta
        assert abs(pred-b@np.linalg.solve(r,q.T@y))<1e-9
        preds.append((pred,pred+np.log(np.exp(y-a@beta).mean())))
    return np.array(preds),beta[-1]


def controls():
    rng=np.random.default_rng(897)
    x=rng.normal(size=(500,7))
    x[:,0]=1
    for k in (0,1):
        y=x[:,1]+k*x[:,-1]
        out,beta=forecast(x,y,x[0])
        assert abs(beta-k)<1e-10 and abs(out[1,0]-y[0])<1e-10
        assert abs(out[0,0]-y[0])<1e-10 if not k else abs(out[0,0]-y[0])>1e-5
    assert abs(sync(np.tile(x[:21,1:2],(1,9)))-1)<1e-10


def run(check,observer=None):
    check()
    controls()
    data=panel.panel()
    _,days,o,_,_,_,cash,spy=data
    assert days[-1]=="2023-12-29" and not panel.audit(data)["exclusions"]
    price=np.array([spy["opens"][d] for d in days])
    div=np.array([spy["dividends"].get(d,0.) for d in days])
    s=(price[1:]+div[1:])/price[:-1]-1
    r=(o[1:]+np.diff(cash,axis=0))/o[:-1]-1
    start=next(i for i,d in enumerate(days) if d>="2019")
    grid=np.arange(start-5*((start-63)//5),len(days)-6,5)
    x,y=[],[]
    for i in grid:
        x.append([1.,*[np.log(np.mean(s[i-k:i]**2)) for k in (5,21,63)],
                  np.prod(1+s[i-21:i])-1,np.log(np.mean(r[i-21:i]**2)),sync(r[i-21:i])])
        actual=np.mean(s[i+1:i+6]**2)
        assert abs(actual-sum(((price[j]+div[j])/price[j-1]-1)**2 for j in range(i+2,i+7))/5)<1e-14
        y.append(np.log(actual))
    x,y=np.array(x),np.array(y)
    assert np.isfinite(x).all() and np.isfinite(y).all()
    scores=[]
    years=[]
    for j,i in enumerate(grid):
        if i<start:
            continue
        if j%50==0:
            check()
        keep=grid+6<i
        assert grid[keep][-1]+6<i<=grid[~keep][0]+6
        pred,beta=forecast(x[keep],y[keep],x[j])
        if observer is not None:
            observer(x[keep],y[keep],beta,days[i],pred[:,0],y[j])
        mse=(pred[:,0]-y[j])**2
        z=y[j]-pred[:,1]
        qloss=np.expm1(z)-z
        scores.append([*mse,qloss[0]-qloss[1],beta])
        years.append(days[i][:4])
    a=np.array(scores)
    assert a.shape==(251,4)
    def gain(v):
        return float(1-v[:,1].mean()/v[:,0].mean())
    halves=[gain(v) for v in np.array_split(a,2)]
    ex=gain(a[np.array(years)!="2020"])
    d=a[:,0]-a[:,1]
    ix=((np.random.default_rng(897).integers(251,size=(5000,32,1))+np.arange(8))%251).reshape(5000,-1)[:,:251]
    p=float((1+(d[ix].mean(1)>=2*d.mean()).sum())/5001)
    q=float(a[:,2].mean())
    beta=float(np.median(a[:,3]))
    check()
    return dict(n=len(a),first=days[start],last=days[grid[-1]],gain=gain(a),halves=halves,
                excluding_2020=ex,qlike_improvement=q,median_beta=beta,p=p,
                passes=gain(a)>=.01 and min(halves+[ex,q,beta])>0 and p<=.05)


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_comovement_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
