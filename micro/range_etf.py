"""Separate range transfer to historical ETF sessions."""
import json
import numpy as np
import direction_transfer as dt
import panel
from range_risk import ac,feature
from range_robustness import stress

tr=ac.tr


def evaluate(data,bars,flags,check):
    p,days,o,c,_,inputs,cash,_=data
    assert days[-1]=="2023-12-29" and not panel.audit(data)["exclusions"]
    records={s:{r["t"][:10]:r for r in bars[s]} for s in p.SYMBOLS}
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-6,5)
    assert len(t)==251
    labels=panel.labels(o,cash,t,5)
    history=[]
    rows=[]
    for j,i in enumerate(t):
        if j%60==0:
            check()
        dates=days[i-21:i+1]
        close=c[i-21:i+1].T
        volume=inputs["volume"][i-21:i+1].T
        for k,s in enumerate(p.SYMBOLS):
            assert all(records[s][d]["c"]==close[k,m] and records[s][d]["v"]==volume[k,m]
                       for m,d in enumerate(dates))
            assert abs(labels[j,k]-(records[s][days[i+6]]["o"]+cash[i+6,k]-cash[i+1,k])
                       /records[s][days[i+1]]["o"]+1)<1e-10
        x=np.column_stack([ac.ef.design(close,volume)[:,:7],feature(p.SYMBOLS,records,days,i)])
        y=ac.ef.percentile(abs(labels[j]))
        train=[r for r in history if ac.vintage.mature(r[0],days[i])]
        if len(train)>=12:
            a=np.vstack([r[1] for r in train])
            b=np.concatenate([r[2] for r in train])
            def loss(k):
                pred=x[:,:k]@np.linalg.lstsq(a[:,:k],b,rcond=None)[0]
                return np.mean((pred-y)**2)
            rows.append((days[i],loss(7),loss(8),flags[days[i]],
                         all(d[:4]!="2020" for d in days[i:i+7])))
        history.append((days[i+6],x,y))
    dates,base,aug,high,clean=map(np.asarray,zip(*rows))
    n=len(rows)
    diff=base-aug
    ix=((np.random.default_rng(885).integers(n,size=(5000,(n+7)//8,1))
         +np.arange(8))%n).reshape(5000,-1)[:,:n]
    def test(mask):
        num=mask[ix].sum(1)
        if not num.min():
            return 1.
        draws=(diff*mask)[ix].sum(1)/num
        return min(1.,float(4*(1+(draws>=2*diff[mask].mean()).sum())/5001))
    gains=[float(diff[g].mean()/base[g].mean()) for g in
           [np.arange(n),*np.array_split(np.arange(n),2),clean,~high,high]]
    ps=[test(np.ones(n,bool)),test(high)]
    return dict(first=str(dates[0]),last=str(dates[-1]),n=n,stress=int(high.sum()),
                gains=gains,adjusted_p=ps,passes=bool(min(high.sum(),(~high).sum())>=20
                and gains[0]>=.01 and min(gains)>0 and max(ps)<=.05))


def run(check):
    check()
    flags=stress()
    sector=panel.panel()
    bars=sector[0].load(panel.DATA/"p06_sector_feasibility_bars.json",panel.BARS)
    report=dict(sector=evaluate(sector,bars,flags,check))
    style=dt.cohort()[0]
    other={}
    for group in (dt.src.SYMBOLS[:5],dt.src.SYMBOLS[5:]):
        other.update(dt.src.batch(group,"bars")[0])
    report["style"]=evaluate(style,other,flags,check)
    check()
    return report


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"range_etf_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
