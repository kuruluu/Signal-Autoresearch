"""Secondary diagnostics only. Fixed sign features, no search over realized OOS results."""
import numpy as np
import formula as f
import panel


def loss(role,y,pred):
    if role in ("mean","event"):
        if role=="event" and (not np.isin(y,[0,1]).all() or not ((pred>=0)&(pred<=1)).all()):
            raise ValueError("probability")
        return (y-pred)**2
    if role=="risk" and (pred>0).all() and (y>=0).all():
        return np.log(pred)+y/pred
    if role=="execution":
        return abs(y-pred)
    raise ValueError("invalid role or domain")


def design(x):
    z=np.stack([f.ranks(a) for a in x],axis=2)
    return z/np.maximum(z.std(1,keepdims=True),1e-9)


def walk(x,y):
    # Five-session stride. Last training label ends one day after the
    # previous decision, so discard the immediately preceding decision.
    names=list(x)
    z=design(list(x.values()))
    y=y-y.mean(1,keepdims=True)
    out={}
    selected=[]
    for i in range(78,len(y),26):
        stop=min(i+26,len(y))
        train=z[:i-1].reshape(-1,len(names))
        target=y[:i-1].ravel()
        test=z[i:stop]
        def ridge(a,b,c):
            return c@np.linalg.solve(a.T@a+25*np.eye(a.shape[1]),a.T@b)
        # Select single component only on earlier forward validation blocks.
        prior=[]
        for j in range(26,i-26+1,13):
            end=min(j+13,i-1)
            prior.append([panel.corr(z[j:end,:,k],y[j:end]).mean() for k in range(len(names))])
        best=int(np.mean(prior,0).argmax())
        selected.append(names[best])
        pieces={"equal":test.mean(2),"ridge":ridge(train,target,test),"best":test[:,:,best]}
        for k,name in enumerate(names):
            pieces["without_"+name]=ridge(np.delete(train,k,1),target,np.delete(test,k,2))
        for name,a in pieces.items():
            out.setdefault(name,[]).extend(a)
    return {name:np.array(a) for name,a in out.items()},selected


def ensemble(data,features,t):
    y=panel.labels(data[2],data[6],t,5)
    scores,chosen=walk(features,y)
    base=features["momentum"][78:]
    y=y[78:]
    t=t[78:]
    stats={}
    books={}
    for name,a in dict(scores,baseline=base).items():
        ic=panel.corr(a,y)
        books[name]=panel.portfolio(data,t,a,15,label=name)
        stats[name]=dict(ic=float(ic.mean()),folds=[float(ic[i:i+26].mean()) for i in range(0,len(ic),26)],
                         stress_cagr=books[name]["cagr"])
    for r in stats.values():
        r["ridge_minus_ic"]=stats["ridge"]["ic"]-r["ic"]
        r["ridge_minus_cagr"]=stats["ridge"]["stress_cagr"]-r["stress_cagr"]
    z=design(list(features.values())).reshape(-1,len(features))
    tail=(z<-1).astype(float)
    return dict(metrics=stats,chosen=chosen,order=list(features),rank_correlation=np.corrcoef(z.T).tolist(),
                lower_tail_joint=(tail.T@tail/len(z)).tolist(),purpose="fixed diagnostics, never promote")


def attribute(reg):
    data=panel.panel()
    t=np.arange(next(i for i,d in enumerate(data[1]) if d>="2019"),len(data[1])-21,5)
    return ensemble(data,features(reg,data,t),t)


def features(reg,data,t):
    kind,sign=reg["kind"],reg["sign"]
    left,right={"strength":("skip","risk"),"pressure":("reversal","volume"),
                "liquidity":("reversal","risk")}.get(kind,("risk","volume"))
    c=data[3]
    clocks=dict.fromkeys(data[5],np.broadcast_to(np.arange(len(c))[:,None],c.shape))
    def col(name):
        tree=reg["formula"] if name==kind else f.expression(name)
        return f.compute(tree,data[5],clocks)[0][t]
    x={"momentum":col("momentum"),left:col(left),right:col(right),kind:sign*col(kind)}
    return x
