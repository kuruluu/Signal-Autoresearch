"""Run after translation.py in the same guarded idle slot."""
import csv
import json
from collections import Counter
import numpy as np
import ledger
import panel
import translation


def describe(series):
    rng = np.random.default_rng(711)
    n = len(series)
    idx = ((rng.integers(n,size=(5000,22,1))+np.arange(8))%n).reshape(5000,-1)[:,:n]
    return dict(mean=float(series.mean()), halves=[float(x.mean()) for x in np.array_split(series,2)],
                ci=np.quantile(series[idx].mean(1),[.025,.975]).tolist())


def forecast(x,y):
    predictions=[]
    for i in range(78,len(y),26):
        train=x[:i-1].reshape(-1,x.shape[-1])
        target=y[:i-1].ravel()
        mu,sd=train.mean(0),train.std(0)
        z=(train-mu)/sd
        beta=np.linalg.solve(z.T@z+10*np.eye(z.shape[1]),z.T@(target-target.mean()))
        predictions.extend(target.mean()+(x[i:i+26]-mu)/sd@beta)
    return np.array(predictions)


def inputs_for_study(check):
    check()
    p,days,o,c,events,inputs,div,spy=panel.panel()
    bars=p.load(panel.DATA/"p06_sector_feasibility_bars.json",panel.BARS)
    rows=[bars[s][-len(days):] for s in p.SYMBOLS]
    if any([r["t"][:10] for r in col]!=days for col in rows):
        raise ValueError("misaligned counts")
    n=np.array([[r["n"] for r in col] for col in rows],float).T
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    def surprise(a):
        if not (np.isfinite(a).all() and a.min()>0):
            raise ValueError("invalid activity")
        return np.log(a[t]/np.array([a[i-20:i].mean(0) for i in t]))
    count=surprise(n)
    r=(c[1:]+np.diff(div,axis=0))/c[:-1]-1
    vol=np.array([r[i-20:i].std(0) for i in t])
    x=np.stack([vol,abs(r[t-1]),surprise(inputs["volume"]),count],axis=2)
    y=panel.labels(o,div,t,5)
    return days,t,x,y,spy


def study(folder,check):
    days,t,x,y,spy=inputs_for_study(check)
    count=x[:,:,3]
    reduced,full=[forecast(a,abs(y)) for a in (x[:,:,:3],x)]
    actual=abs(y[78:])
    mse=lambda pred: ((pred-actual)**2).mean(1)
    gain=(mse(reduced)-mse(full))/mse(reduced).mean()
    order=np.argsort(-count[78:],axis=1,kind="stable")
    sorted_y=np.take_along_axis(y[78:],order,axis=1)
    out=dict(dates=len(actual),mse_reduction=describe(gain))
    for key,a in (("absolute",abs(sorted_y)),("signed",sorted_y),("over_2pct",abs(sorted_y)>.02)):
        high,low=a[:,:3].mean(1),a[:,-3:].mean(1)
        out[key]=dict(high=float(high.mean()),low=float(low.mean()),difference=describe(high-low))
    check()
    # Follow-up after the relative comparison. Resample all ETFs together by date.
    flag=(count>=np.log(1.5)).astype(float)
    binary=forecast(np.concatenate((x[:,:,:3],flag[:,:,None]),axis=2),abs(y))
    out["followup_binary_mse_reduction"]=describe((mse(reduced)-mse(binary))/mse(reduced).mean())
    busy=count[78:]>=np.log(1.5)
    def gap(mask,values):
        return values[mask].mean()-values[~mask].mean()
    rng=np.random.default_rng(711)
    idx=((rng.integers(170,size=(5000,22,1))+np.arange(8))%170).reshape(5000,-1)[:,:170]
    draws=[gap(busy[a],actual[a]) for a in idx]
    out["followup_150pct"]=dict(n=int(busy.sum()),busy=float(actual[busy].mean()),
        other=float(actual[~busy].mean()),ci=np.quantile(draws,[.025,.975]).tolist(),
        halves=[float(gap(busy[a],actual[a])) for a in (slice(85),slice(85,None))])
    with next(folder.glob("*-control-top3-15bp.orders.csv")).open() as f:
        counts=Counter(row["session"] for row in csv.DictReader(f) if row["status"]=="filled")
    fills=np.array([counts[days[i+1]] for i in t[78:]])
    prices=np.array([spy["opens"][d] for d in days])
    cash=np.cumsum([spy["dividends"].get(d,0) for d in days])
    move=abs(panel.labels(prices,cash,t[78:]+1,5))
    out["own_fill_correlation"]=[float(np.corrcoef(fills[a],move[a])[0,1])
                                  for a in (slice(None),slice(85),slice(85,None))]
    check()
    return out


if __name__=="__main__":
    folder=max(ledger.ROOT.glob("translation-*"),key=lambda d:d.stat().st_mtime)
    print(json.dumps(study(folder,translation.idle_check()),indent=2,allow_nan=False))
