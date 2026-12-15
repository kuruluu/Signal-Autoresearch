"""Same-state sizing attribution, no alternative position paths."""
import csv
import json
import math
import numpy as np
import ledger
import spy_range_book as sim
tr=sim.tr
STAGES=["cap","round","cash","miss","distinct"]


def classify(w,nav,held,cash,price,limit,opening):
    qty=[math.floor(nav*v/price)-held for v in w]
    budget=math.floor(max(0,cash)/(limit*1.0015))
    orders=[min(v,budget) for v in qty]
    fills=[0 if q>0 and opening>limit else q for q in orders]
    stage=next((k for k,z in enumerate((w,qty,orders,fills)) if z[0]==z[1]),4)
    return stage,orders,fills


def run(check):
    check()
    for k,(w,cash,opening) in enumerate([([1,1],10000,100),([.501,.502],10000,100),
            ([.5,.6],100,100),([.5,.6],10000,103),([.5,.6],10000,101)]):
        assert classify(w,10000,0,cash,100,102,opening)[0]==k
    days,o,div=sim.audit.sr.mh.inputs()
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        close=[float(r["close"]) for r in csv.DictReader(f)]
    forecasts={}
    logs={}
    groups={}
    expected={}
    def forecast(i,k,lv):
        forecasts[i,k]=min(1.,.15/math.sqrt(252*math.exp(lv)))
    def diagnostic(i,k,pred):
        logs[i,k]=pred
    def observe(name,i,nav,held,cash,q,limit,delay):
        w=[forecasts[i,k] for k in range(2)]
        assert limit==math.floor(close[i]*102+1e-9)/100
        j=i+1+delay
        stage,orders,fills=classify(w,nav,held,cash,close[i],limit,o[j])
        side=int("-range-" in name)
        assert orders[side]==q
        seq=expected.setdefault(name,[])
        if q:
            seq.append((days[j],int(q),int(fills[side])))
        rv=sum(((o[t]+div[t])/o[t-1]-1)**2 for t in range(i+2,i+7))/5
        loss=[(logs[i,k]-math.log(rv))**2 for k in range(2)]
        groups.setdefault(name,[]).append([stage,*w,rv,*loss])
    ref=sim.run(check,observe,forecast,diagnostic)
    assert ref==json.loads((tr.HERE/"spy_range_book_result.json").read_bytes())
    books={b.name:b for b in ledger.active.get()}
    assert len(books)==24
    parent=json.loads((tr.HERE/"spy_range_audit_result.json").read_bytes())["strong"]
    output={}
    for name,rows in groups.items():
        actual=[]
        for order in books[name].tables["orders"]:
            sign=1 if order["side"]=="buy" else -1
            actual.append((order["session"],sign*order["requested"],sign*order["filled"]))
        assert actual==expected[name] or (actual[:-1]==expected[name] and actual[-1][1]<0)
        a=np.array(rows)
        period=name.split("-")[0]
        assert len(a)==ref[period]["decisions"]
        result=dict(n=len(a),counts={s:int((a[:,0]==k).sum()) for k,s in enumerate(STAGES)})
        if name.endswith("base-15bp-delay0"):
            gains=(a[:,4]-a[:,5])/a[:,4].sum()
            assert abs(gains.sum()-parent[period]["gain"])<1e-9
            result["contribution"]={s:float(gains[a[:,0]==k].sum()) for k,s in enumerate(STAGES)}
            w=a[:,1:3]
            rms=np.sqrt((252*w*w*a[:,3:4]).mean(0))
            result.update(mean_weight=w.mean(0).tolist(),rms=rms.tolist(),
                          normalized=(rms/w.mean(0)).tolist())
        output[name]=result
    check()
    return output


if __name__=="__main__":
    with ledger.capture("spy-range-mapping"):
        result=run(tr.idle_check())
        path=tr.HERE/"spy_range_mapping_result.json"
        if path.exists():
            assert json.loads(path.read_bytes())==result
        path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print([v for k,v in result.items() if k.endswith("base-15bp-delay0")])
