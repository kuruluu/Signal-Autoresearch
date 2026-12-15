"""Conditional diagnostic for five-day adverse energy."""
import csv
import json
import numpy as np
import spy_complements as sc
tr=sc.tr


def direction(r):
    norm=np.linalg.norm(r)
    return [r.sum()/norm if norm else 0.,np.mean(r<0)]


def controls():
    r=np.array([-1.,-2.,1.,3.,1.])
    np.testing.assert_allclose(direction(r),[.5,.4])
    np.testing.assert_allclose(direction(r*4),direction(r))
    np.testing.assert_allclose(direction(-r),[-.5,.6])
    assert direction(np.zeros(5))==[0.,0.]


def run(check):
    check()
    controls()
    days,records=sc.audit.build_records()
    _,o,div=sc.audit.sr.mh.inputs()
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        close,volume=np.array([[r["close"],r["volume"]] for r in csv.DictReader(f)],float).T
    data=np.column_stack([o,close,volume,div])
    ret=(close[1:]+div[1:])/close[:-1]-1
    x=[]
    for i,base,_ in records:
        d=sc.features(data,i)[1]
        past=ret[i-5:i]
        neg=sum(z*z for z in past if z<0)
        total=sum(z*z for z in past)
        assert abs(d-(neg/total if total else 0))<1e-12
        x.append(base+[d,*direction(past)])
    x=np.asarray(x)
    y=np.array([v for _,_,v in records])
    cols={"B":[],"BD":[8],"BS":[9],"BDS":[8,9],"BSF":[9,10],"BSFD":[9,10,8]}
    designs={k:x[:,[*range(8),*v]] for k,v in cols.items()}
    pairs={"parent":("B","BD"),"direction":("B","BS"),"down_given_direction":("BS","BDS"),
           "direction_given_down":("BD","BDS"),"down_given_both":("BSF","BSFD")}
    periods={"earlier":[],"later":[]}
    for j,(i,_,target) in enumerate(records):
        n=j-1
        if n<104 or days[i]<"2016"<=days[i+6]:
            continue
        if j%60==0:
            check()
        assert records[n-1][0]+6<i<=records[n][0]+6
        loss={}
        for name,a in designs.items():
            pred,lv,_=sc.audit.estimate(a[:n],y[:n],a[j])
            mat=np.column_stack([np.ones(n),a[:n]])
            q,r=np.linalg.qr(mat,mode="reduced")
            beta=np.linalg.solve(r,q.T@y[:n])
            ref=np.r_[1.,a[j]]@beta
            assert abs(pred-ref)<1e-8
            assert abs(lv-ref-np.log(np.exp(y[:n]-mat@beta).mean()))<1e-8
            delta=target-lv
            loss[name]=((pred-target)**2,np.expm1(delta)-delta)
        periods["earlier" if days[i]<"2016" else "later"].append((j,int(days[i][:4]),loss))
    prior=json.loads((tr.HERE/"spy_complements_result.json").read_bytes())["down"]
    result={}
    for period,rows in periods.items():
        idx=[r[0] for r in rows]
        out={"correlation":float(np.corrcoef(x[idx,8],x[idx,9])[0,1])}
        for key,(a,b) in pairs.items():
            stats=sc.report([[v[a][0],v[b][0],v[a][1]-v[b][1],yr] for _,yr,v in rows])
            if key=="parent":
                for field,value in stats.items():
                    np.testing.assert_allclose(value,prior[period][field],atol=1e-10,rtol=0)
            else:
                out[key]=stats
        result[period]=out
    check()
    return result


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_downside_audit_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for key,row in result.items():
        print(key,row["correlation"],[(k,v["gain"],v["adjusted_p"],v["passes"]) for k,v in row.items() if isinstance(v,dict)])
