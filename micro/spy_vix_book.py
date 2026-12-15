"""Five matched sizing books. Historical cash simulations only."""
import csv
import json
import math
import numpy as np
import ledger
import spy_vix as sv
import spy_vix_ablation as ab
import spy_range_book as sim
tr=sim.tr


def interval(base,joint,check):
    n=len(base)
    rng=np.random.default_rng(912)
    draws=[]
    for j in range(50):
        if j%10==0:
            check()
        ix=((rng.integers(n,size=(100,(n+39)//40,1))+np.arange(40))%n).reshape(100,-1)[:,:n]
        draws.extend((base[ix].std(1,ddof=1)-joint[ix].std(1,ddof=1))*math.sqrt(252))
    return np.quantile(draws,[.05,.95]).tolist()


def run(check):
    check()
    assert ab.run(check)==json.loads((tr.HERE/"spy_vix_ablation_result.json").read_bytes())
    days,o,div=sv.audit.sr.mh.inputs()
    lookup={d:i for i,d in enumerate(days)}
    plans={}
    def observe(day,x,y,t,actual,pred):
        logs={}
        for key,idx in (("history",list(range(8))),("range",list(range(9))),
                        ("vix",[*range(8),9]),("joint",list(range(10)))):
            a=x[:,idx]
            b=np.linalg.lstsq(a,y,rcond=None)[0]
            logs[key]=t[idx]@b+np.log(np.exp(y-a@b).mean())
        np.testing.assert_allclose([logs["range"],logs["joint"]],pred[:,1],atol=1e-9,rtol=0)
        plans[lookup[day]]={k:min(1.,.15/math.sqrt(252*math.exp(v))) for k,v in logs.items()}
    ref=sv.run(check,observe)
    assert ref==json.loads((tr.HERE/"spy_vix_result.json").read_bytes()) and not ref["missing"]
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        c=np.array([float(r["close"]) for r in csv.DictReader(f)])
    events={d:[(0,None,float(rate))] for d,rate in zip(days,div) if rate}
    data=days,o,c,div,events
    out={}
    for period in ("earlier","later"):
        grid=[i for i in plans if i+7<len(days) and (days[i]<"2016")== (days[i+7]<"2016")== (period=="earlier")]
        assert len(grid)==ref[period]["n"] and np.all(np.diff(grid)==5)
        reports={}
        for bp,delay in ((0,0),(5,0),(15,0),(15,1)):
            key=f"{bp}bp-delay{delay}"
            row={}
            curves=[]
            for label in ("history","range","vix","joint","passive"):
                check()
                w={i:plans[i][label] for i in grid} if label!="passive" else {grid[0]:1.}
                name=f"vixbook-{period}-{label}-{key}"
                row[label]=sim.book(data,grid,w,name,bp,delay,check,return_observer=curves.append)
                assert abs(np.prod(1+curves[-1])*10000-row[label]["ending"])<1e-6
            b=row["joint"]
            row["passes"]={}
            for label in ("history","range","vix"):
                a=row[label]
                row["passes"][label]=a["vol"]-b["vol"]>=.01 and b["drawdown"]<=a["drawdown"] and b["cagr"]>=a["cagr"]-.01
            if bp==15:
                row["vol_reduction_interval"]=interval(curves[0],curves[3],check)
            reports[key]=row
        out[period]=dict(first=days[grid[0]],last=days[grid[-1]],n=len(grid),books=reports,
                         passes=all(all(reports[f"15bp-delay{d}"]["passes"].values()) for d in (0,1)))
    check()
    return out


if __name__=="__main__":
    with ledger.capture("spy-vix-book"):
        result=run(tr.idle_check())
        path=tr.HERE/"spy_vix_book_result.json"
        if path.exists():
            assert json.loads(path.read_bytes())==result
        path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print({k:v["passes"] for k,v in result.items()})
