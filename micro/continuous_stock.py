"""Static stock cohort transfer, no broker or order handling."""
from collections import Counter
import json
import numpy as np
import stock_reversal as sr
from stock_pair import bounds
import continuous_momentum as cm


def controls():
    y=np.array([0.,1.,2.,3.,np.nan])
    for weights in (cm.rank(np.array([2,1,3,0,4])),np.array([1.,-1.,0.,0.,0.])):
        lo,hi=bounds(weights,y)
        for a in np.arange(-.5,4,.5):
            v=weights@cm.rank(np.r_[y[:-1],a])
            assert lo-1e-10<=v<=hi+1e-10


def evaluate(a):
    path=a.mean(1)
    lower=path[:,0]
    n=len(path)
    assert n in (36,12,8)
    ix=((np.random.default_rng(876).integers(n,size=(5000,n//4,1))
         +np.arange(4))%n).reshape(5000,-1)[:,:n]
    p=min(1.,float(2*(1+(lower[ix].mean(1)>=2*lower.mean()).sum())/5001))
    halves=[float(v.mean()) for v in np.array_split(lower,2)]
    worst=min(float(np.delete(a[:,:,0],i,axis=1).mean()) for i in range(a.shape[1]))
    return dict(bounds=path.mean(0).tolist(),lower_halves=halves,
                minimum_omission=worst,adjusted_p=p,
                passes=bool(lower.mean()>=.02 and min(halves+[worst])>0 and p<=.05))


def run(check):
    check()
    controls()
    cm.controls()
    return score(sr.inputs(True)[0],check)


def score(data,check,quarter=False,margin=False,observe=None):
    from stock_vintage import mature
    days,bars,eligible,cash,structural=data
    assert days[-1]==("2023-12-29" if quarter else "2023-09-29")
    start=days.index("2023-01-03")
    groups=sorted(eligible[days[start]])
    counters=Counter()
    output=[]
    assert start==251 and days[start+5]=="2023-01-10"
    first=days.index("2023-10-02") if quarter else start+5
    for i in range(first,len(days)-6,5):
        if margin and not mature(days[i+6],days[-1]):
            break
        if len(output)%5==0:
            check()
        cells=[]
        assert i>=252
        history=days[i-252:i-20]
        assert len(history)==232
        for group in groups:
            paths,labels=[],[]
            for s in eligible[days[i]][group]:
                if not sr.coverage.usable(bars[s].get(history[0])):
                    counters["missing_start"]+=1
                    continue
                if any(history[0]<d<=history[-1] and posted<=days[i]
                       for d,posted,_ in structural.get(s,())):
                    counters["structural"]+=1
                    continue
                paths.append([bars[s][d]["o"] for d in history])
                y,reason=sr.outcome(s,days[i+1],days[i+6],bars,cash,structural)
                if observe:
                    observe(s,days[i+1],days[i+6],y)
                labels.append(y)
                counters[reason]+=1
            prices=np.asarray(paths,float).T
            target=np.array(labels,float)
            assert len(paths)>=5 and np.isfinite(target).sum()>=3
            path=prices[1:]/prices[:-1]-1
            np.testing.assert_allclose(cm.features(path)[0],prices[-1]/prices[0]-1,atol=1e-10)
            momentum,res=cm.signal(path)
            delta=cm.rank(momentum+res)-momentum
            cell=np.array([bounds(w,target) for w in (res,delta)])
            if np.isfinite(target).all():
                actual=np.array([w@cm.rank(target) for w in (res,delta)])
                np.testing.assert_allclose(cell[:,0],actual,atol=1e-10)
            cells.append(cell)
        output.append(cells)
    check()
    assert len(output)==(8 if margin else 12 if quarter else 36)
    a=np.array(output)
    return dict(decisions=len(output),sectors=len(groups),stock_dates=dict(counters),
                residual=evaluate(a[:,:,0,:]),increment=evaluate(a[:,:,1,:]))


if __name__=="__main__":
    report=run(cm.tr.idle_check())
    path=cm.tr.HERE/"continuous_stock_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
