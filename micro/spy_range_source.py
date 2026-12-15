"""Matched-date transfer to separately cached SPY bars."""
import csv
import json
import math
import numpy as np
import overnight_transfer as ot
import spy_range_stability as stable
from spy_range_stability import audit,tr


def records(ohlc,cash,grid):
    o,h,l,c=ohlc.T
    assert np.isfinite(ohlc).all() and l.min()>0
    assert np.all(h>=np.maximum(o,c)) and np.all(l<=np.minimum(o,c))
    ro,rc=[(v[1:]+cash[1:])/v[:-1]-1 for v in (o,c)]
    width=np.log(h/l)**2
    out=[]
    for i in grid:
        base=audit.sr.design(i,rc,width)
        extra=[np.log(np.mean(ro[i-k:i]**2)) for k in (5,21,63)]
        x=base[1:-1]+extra+[base[-1]]
        y=math.log(np.mean(ro[i+1:i+6]**2))
        scalar=sum(((o[j]+cash[j]-o[j-1])/o[j-1])**2 for j in range(i+2,i+7))/5
        assert abs(math.log(scalar)-y)<1e-10
        out.append((i,x,y))
    return out


def assess(rows,days,first,check):
    x=np.array([v for _,v,_ in rows])
    y=np.array([v for _,_,v in rows])
    exits=np.array([r[0]+6 for r in rows])
    scores=[]
    clean=[]
    for j,(i,_,target) in enumerate(rows):
        if i<first:
            continue
        n=np.searchsorted(exits,i)
        assert n>=104 and rows[n-1][0]+6<i<=rows[n][0]+6
        if j%50==0:
            check()
        pred,beta=audit.sr.sc.forecast(np.column_stack([np.ones(n),x[:n]]),y[:n],np.r_[1.,x[j]])
        ref=[audit.estimate(v[:n],y[:n],v[j])[:2] for v in (x[:,:-1],x)]
        np.testing.assert_allclose(pred,ref,atol=1e-8,rtol=0)
        u,v=(target-pred[:,0])**2
        z=target-pred[:,1]
        q=np.expm1(z)-z
        scores.append([u,v,q[0]-q[1],beta])
        clean.append(days[i][:4]!="2020")
    result=stable.assess(scores)
    a=np.array(scores)[clean]
    result["excluding_2020"]=float(1-a[:,1].mean()/a[:,0].mean())
    return result


def run(check,observer=None):
    check()
    days,all_rows=audit.build_records()
    rows,pin=ot.src.load()
    assert pin==ot.PIN
    market=ot.engine.SOURCE.read_bytes()
    assert ot.src.digest(market)==ot.engine.DIGEST
    spy=json.loads(market)
    sd=[r["t"][:10] for r in rows]
    start=days.index(sd[0])
    assert days[start:]==sd==sorted(d for d in spy["opens"] if d>="2017")
    sip=np.array([[r[k] for k in "ohlc"] for r in rows],float)
    np.testing.assert_array_equal(sip[:,0],[spy["opens"][d] for d in sd])
    sc=np.array([spy["dividends"].get(d,0.) for d in sd])
    _,_,yc=audit.sr.mh.inputs()
    yc=yc[start:]
    assert np.array_equal(sc>0,yc>0)
    with open("research/replication_first/p118_execution_inputs/SPY_1993_2023.csv") as f:
        yahoo=np.array([[r[k] for k in ("open","high","low","close")] for r in csv.DictReader(f)],float)[start:]
    gap=abs(sip/yahoo-1)*10000
    subset=[r for r in all_rows if r[0]>=start+63]
    grid=[i-start for i,_,_ in subset]
    yr=records(yahoo,yc,grid)
    sr=records(sip,sc,grid)
    for (_,x,y),(_,a,b) in zip(yr,subset,strict=True):
        np.testing.assert_allclose([*x,y],[*a,b],atol=1e-9,rtol=0)
    first=grid[105]
    if observer is not None:
        observer(sd,gap,yr,sr,first)
    result=dict(first=sd[first],last=sd[grid[-1]],field_order="ohlc",
                field_gap_p95_bp=np.quantile(gap,.95,axis=0).tolist(),
                field_gap_max_bp=gap.max(0).tolist(),max_dividend_gap=float(abs(sc-yc).max()),
                yahoo_long=assess(all_rows,days,first+start,check),
                yahoo=assess(yr,sd,first,check),sip=assess(sr,sd,first,check))
    assert len({result[k]["n"] for k in ("yahoo_long","yahoo","sip")})==1
    result["passes"]=all(result[k]["stable"] and result[k]["excluding_2020"]>0 for k in ("yahoo","sip"))
    check()
    return result


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_range_source_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
