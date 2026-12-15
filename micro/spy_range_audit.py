"""Rebuild features with scalar arithmetic and centered normal equations."""
import csv
import json
import math
import numpy as np
import spy_range as sr
tr=sr.tr


def estimate(x,y,t):
    center=x.mean(0)
    a=x-center
    b=np.linalg.solve(a.T@a,a.T@(y-y.mean()))
    z=y.mean()+(t-center)@b
    logvar=z+math.log(np.exp(y-y.mean()-a@b).mean())
    return z,logvar,b


def build_records(phase=0):
    assert phase in range(5)
    days,opens,div=sr.mh.inputs()
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        rows=list(csv.DictReader(f))
    def returns(key):
        p=[float(row[key]) for row in rows]
        return [0.]+[(p[i]+div[i]-p[i-1])/p[i-1] for i in range(1,len(p))]
    rc,ro=returns("close"),returns("open")
    def rms(v):
        return math.log(math.fsum(x*x for x in v)/len(v))
    records=[]
    for i in range(63+phase,len(days)-6,5):
        base=[rms(rc[i-k+1:i+1]) for k in (5,21,63)]
        base.append(math.prod(1+x for x in rc[i-20:i+1])-1)
        extra=[rms(ro[i-k+1:i+1]) for k in (5,21,63)]
        width=rms([math.log(float(r["high"])/float(r["low"])) for r in rows[i-4:i+1]])
        records.append((i,base+extra+[width],rms(ro[i+2:i+7])))
    return days,records


def run(check,observer=None,diagnostic=None):
    check()
    days,records=build_records()
    original=json.loads((tr.HERE/"spy_range_result.json").read_bytes())
    report={}
    y=np.array([r[2] for r in records])
    for name,k in (("original",4),("strong",7)):
        x=np.array([v[:k]+v[-1:] for _,v,_ in records])
        out={"earlier":[],"later":[]}
        for j,(i,_,target) in enumerate(records):
            if j%100==0:
                check()
            n=j-1
            if n<104 or days[i][:4]<"2016"<=days[i+6][:4]:
                continue
            assert records[n-1][0]+6<i<=records[n][0]+6
            losses=[]
            for a in (x[:,:k],x):
                pred,lv,b=estimate(a[:n],y[:n],a[j])
                if observer is not None and name=="strong":
                    observer(i,len(losses),lv)
                if diagnostic is not None and name=="strong":
                    diagnostic(i,len(losses),pred)
                losses.append(((target-pred)**2,math.exp(target-lv)+lv-target-1))
            out["earlier" if days[i][:4]<"2016" else "later"].append(
                [losses[0][0],losses[1][0],losses[0][1]-losses[1][1],b[-1],int(days[i][:4])])
        report[name]={}
        for period,v in out.items():
            stats=sr.summary(v)
            if name=="original":
                for field,value in original[period].items():
                    np.testing.assert_allclose(stats[field],value,atol=1e-9,rtol=0)
            stats["adjusted_p"]=min(1.,2*stats["adjusted_p"])
            stats["passes"]=stats["passes"] and stats["adjusted_p"]<=.05
            report[name][period]=stats
    check()
    return report


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_range_audit_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result["strong"])
