"""Condition only on observable SPY declines and target reductions."""
import json
import math
import numpy as np
import spy_vix as sv
tr=sv.tr


def change(o,d,i):
    return (o[i]+sum(d[i-4:i+1]))/o[i-5]-1


def classify(prior,gap):
    down=np.round(prior,12)<=-.02
    return down,down&(gap>0)


def controls():
    d,r=classify(np.array([-.02,-.021,-.0199]),np.array([0.,.2,.1]))
    assert d.tolist()==[True,True,False] and r.tolist()==[False,True,False]
    x=np.full(12,100.)
    x[5]=98.
    div=np.zeros(12)
    before=change(x,div,5)
    x[7:]=90
    assert change(x,div,5)==before and abs(before+.02)<1e-12
    assert abs(change(x,div,11)+.10)<1e-12


def assess(a):
    prior,gap,y=a.T
    down,cut=classify(prior,gap)
    other=down&~cut
    def describe(m):
        return dict(n=int(m.sum()),positive=int((y[m]>0).sum()),
                    rate=float((y[m]>0).mean()) if m.any() else None,
                    mean_bp=float(1e4*y[m].mean()) if m.any() else None)
    result=dict(n=len(y),all_declines=describe(down),cut=describe(cut),other=describe(other),
                passes=False)
    for label,mask in (("cut_given_up",down&(y>0)),("cut_given_nonpositive",down&(y<=0))):
        result[label]=float(cut[mask].mean()) if mask.any() else None
    if not cut.any():
        return result
    w=np.where(cut,gap,0.)
    surplus=w*(y-.003)
    mean=surplus.sum()/w.sum()
    halves=[float(surplus[h].sum()/w[h].sum()*1e4) if w[h].sum()>0 else None
            for h in np.array_split(np.arange(len(y)),2)]
    keep=np.arange(len(y))!=np.argmax(surplus)
    worst=float(surplus[keep].sum()/w[keep].sum()*1e4) if w[keep].sum() else None
    n=len(y)
    ix=((np.random.default_rng(913).integers(n,size=(5000,(n+7)//8,1))+np.arange(8))%n).reshape(5000,-1)[:,:n]
    denom=w[ix].sum(1)
    p=min(1.,float(2*(1+(surplus[ix].sum(1)>=2*mean*denom).sum())/5001))
    result.update(weighted_net_bp=float(mean*1e4),halves_bp=halves,omit_best_bp=worst,adjusted_p=p,
                  avg_shortfall=float(gap[cut].mean()),
                  passes=bool(cut.sum()>=20 and other.sum()>=10 and result["cut"]["rate"]>result["other"]["rate"]
                              and all(v is not None and v>0 for v in halves+[worst]) and p<=.05))
    return result


def run(check):
    check()
    controls()
    days,o,d=sv.audit.sr.mh.inputs()
    index={day:i for i,day in enumerate(days)}
    grid={}
    def observe(day,x,y,t,actual,pred):
        i=index[day]
        logs=[]
        for k in (8,10):
            a=x[:,:k]
            b=np.linalg.lstsq(a,y,rcond=None)[0]
            logs.append(t[:k]@b+np.log(np.exp(y-a@b).mean()))
        assert abs(logs[1]-pred[1,1])<1e-9
        u,v=[min(1.,.15/math.sqrt(252*math.exp(z))) for z in logs]
        grid[i]=(change(o[:i+1],d[:i+1],i),u-v)
    parent=sv.run(check,observe)
    assert parent==json.loads((tr.HERE/"spy_vix_result.json").read_bytes())
    old=json.loads((tr.HERE/"vix_book_attribution_result.json").read_bytes())
    out={}
    for k in ("earlier","later"):
        a=np.array([[*grid[i],change(o,d,i+6)] for i in grid if (days[i]<"2016")== (k=="earlier")])
        result=assess(a)
        assert result["n"]==parent[k]["n"]
        assert result["all_declines"]["positive"]==old[k]["15bp-delay0"]["rebounds"]
        out[k]=result
    check()
    return out


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_recovery_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
