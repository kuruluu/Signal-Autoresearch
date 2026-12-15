"""Separate forecast stability from sensitivity to smoothing horizon."""
import json
import numpy as np
from range_downside import flags,feature,metrics,rp,ac,tr


def turnover(a,b):
    return .5*sum(abs(a.get(k,0)-b.get(k,0)) for k in sorted(a.keys()|b.keys()))


def evaluate(data,year,check,observer=None):
    days,bars,eligible,cash,events=data
    dates=sorted(eligible) if year==2022 else [
        d for start,end in (("2023-01-03","2023-09-29"),("2023-10-02","2023-12-29"))
        for d in days[days.index(start):days.index(end)-5:5]]
    assert len(dates)==49
    previous={}
    changes=[]
    outcomes=[]
    for j,d in enumerate(dates):
        if j%6==0:
            check()
        i=days.index(d)
        cell=[]
        for sector,group in sorted(eligible[d].items()):
            names=[s for s in group if not any(days[i-63]<ex<=d and posted<=d
                                             for ex,posted,_ in events.get(s,()))]
            assert len(names)>=5
            c=np.array([[bars[s][t]["c"] for t in days[i-63:i+1]] for s in names],float)
            r=c[:,1:]/c[:,:-1]-1
            weights=[flags(names,-v) for v in
                     (feature(names,bars,days,i),r[:,-21:].std(1),r.std(1))]
            y=np.array([rp.sr.outcome(s,days[i+1],days[i+6],bars,cash,events)[0] for s in names],float)
            if observer is not None:
                observer(i,sector,len(group),names,y.copy())
            outcomes.append([metrics(w-weights[0],y) for w in weights[1:]])
            current=[{s:float(v) for s,v in zip(names,w) if v} for w in weights]
            if j:
                changeset=[]
                for a,b in zip(previous[sector],current):
                    value=turnover(a,b)
                    assert abs(value-(1-len(a.keys()&b.keys())/max(len(a),len(b))))<1e-10
                    changeset.append(value)
                cell.append(changeset)
            previous[sector]=current
        if j:
            assert len(cell)==11
            changes.append(cell)
    a=np.array(changes)
    paired=a[:,:,1:]-a[:,:,:1]
    path=paired.mean(1)
    ix=((np.random.default_rng(888).integers(48,size=(5000,12,1))+np.arange(4))%48).reshape(5000,-1)[:,:48]
    p=np.minimum(1.,4*(1+(path[ix].mean(1)>=2*path.mean(0)).sum(0))/5001)
    halves=np.array([x.mean(0) for x in np.array_split(path,2)])
    worst=np.min([np.delete(paired,j,axis=1).mean((0,1)) for j in range(11)],axis=0)
    passed=(path.mean(0)>=.02)&(halves.min(0)>0)&(worst>0)&(p<=.05)
    return dict(turnover=a.mean((0,1)).tolist(),gains=path.mean(0).tolist(),halves=halves.tolist(),
                omission=worst.tolist(),adjusted_p=p.tolist(),passes=passed.tolist(),
                loss_clip_up_bounds=np.mean(outcomes,axis=0).tolist())


def run(check):
    assert turnover({"A":1},{"A":1})==0 and turnover({"A":1},{"B":1})==1
    check()
    a=evaluate(rp.load(check)[0],2022,check)
    b=evaluate(ac.vintage.load(check)[2],2023,check)
    check()
    return {"2022":a,"2023":b}


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"range_stability_result.json"
    if path.exists() and json.loads(path.read_bytes())!=result:
        raise ValueError("replay drift")
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
