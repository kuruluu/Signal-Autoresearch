"""Test three incremental risk predictors against the strong range model."""
import json
import csv
import math
import numpy as np
import spy_range_audit as audit
tr=audit.tr


def features(data,i):
    o,c,v,d=data[i-25:i+1].T
    gaps=(o[-5:]+d[-5:])/c[-6:-1]-1
    returns=(c[-5:]+d[-5:])/c[-6:-1]-1
    energy=returns@returns
    neg=np.minimum(returns,0)
    return [math.log(max(1e-12,gaps@gaps/5)),neg@neg/energy if energy else 0.,
            math.log(v[-5:].mean()/v[:-5].mean())]


def controls():
    data=np.ones((26,4))
    data[:,3]=0
    data[-1]=[.9,.8,2,.1]
    np.testing.assert_allclose(features(data,25),[math.log(1e-12),1.,math.log(1.2)])
    x=np.random.default_rng(910).normal(size=(500,11))
    for k in (0,1):
        y=x[:,0]+k*x[:,-1]
        _,_,b=audit.estimate(x,y,x[0])
        assert abs(b[-1]-k)<1e-10


def report(a):
    u,v,q,years=np.array(a).T
    d=u-v
    n=len(d)
    ix=((np.random.default_rng(910).integers(n,size=(5000,(n+7)//8,1))+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=min(1.,float(8*(1+(d[ix].mean(1)>=2*d.mean()).sum())/5001))
    def gain(mask):
        return float(d[mask].sum()/u[mask].sum())
    halves=[gain(j) for j in np.array_split(np.arange(n),2)]
    worst=min(gain(years!=year) for year in np.unique(years))
    g=gain(slice(None))
    return dict(n=n,gain=g,halves=halves,worst=worst,qlike=float(q.mean()),adjusted_p=p,
                passes=bool(g>=.01 and min(halves+[worst,q.mean()])>0 and p<=.05))


def run(check,observer=None):
    check()
    controls()
    predictions={}
    def observe(i,k,pred):
        if k==1:
            predictions[i]=pred
    parent=audit.run(check,diagnostic=observe)
    assert parent==json.loads((tr.HERE/"spy_range_audit_result.json").read_bytes())
    days,records=audit.build_records()
    _,o,d=audit.sr.mh.inputs()
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        c,v=np.array([[row["close"],row["volume"]] for row in csv.DictReader(f)],float).T
    data=np.column_stack([o,c,v,d])
    assert np.isfinite(data).all() and v.min()>=0
    x=[]
    for i,base,_ in records:
        extra=features(data,i)
        if len(x)%30==0:
            np.testing.assert_array_equal(extra,features(data[:i+1],i))
            gap=[(o[j]+d[j]-c[j-1])/c[j-1] for j in range(i-4,i+1)]
            r=[(c[j]+d[j]-c[j-1])/c[j-1] for j in range(i-4,i+1)]
            np.testing.assert_allclose(extra,[math.log(max(1e-12,sum(a*a for a in gap)/5)),
                sum(a*a for a in r if a<0)/sum(a*a for a in r),
                math.log(sum(v[i-4:i+1])*21/(5*sum(v[i-25:i-4])))],atol=1e-10,rtol=0)
        x.append(base+extra)
    x=np.array(x)
    y=np.array([r[2] for r in records])
    designs={"base":x[:,:8],"gap":x[:,:9],"down":x[:,[*range(8),9]],
             "volume":x[:,[*range(8),10]],"joint":x}
    scores={k:{"earlier":[],"later":[]} for k in designs if k!="base"}
    for j,(i,_,target) in enumerate(records):
        if i not in predictions:
            continue
        if j%100==0:
            check()
        n=j-1
        assert records[n-1][0]+6<i<=records[n][0]+6
        for k,a in designs.items():
            pred,lv,_=audit.estimate(a[:n],y[:n],a[j])
            loss=(pred-target)**2
            q=math.expm1(target-lv)-(target-lv)
            if k=="base":
                assert abs(pred-predictions[i])<1e-9
                base=loss,q
            else:
                scores[k]["earlier" if days[i]<"2016" else "later"].append(
                    [base[0],loss,base[1]-q,int(days[i][:4])])
    check()
    if observer is not None:
        observer(scores)
    return {k:{p:report(a) for p,a in periods.items()} for k,periods in scores.items()}


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_complements_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for k,v in result.items():
        print(k,[(r["gain"],r["adjusted_p"],r["passes"]) for r in v.values()])
