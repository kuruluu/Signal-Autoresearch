"""Transition contrasts matched on sector, decision date and slow risk."""
import json
import numpy as np
import range_speed as speed
from extreme_forecast import percentile
tr=speed.rs.tr


def match(names,old,fast,rank,y,exit_flag):
    eligible=[i for i,s in enumerate(names) if old.get(s)==exit_flag]
    stable=[i for i in eligible if fast[i]==exit_flag]
    switches=[i for i in eligible if fast[i]!=exit_flag]
    weight=np.zeros(len(y))
    used=[]
    balance=[]
    for i in switches:
        if not stable:
            break
        j=min(stable,key=lambda j:(abs(rank[i]-rank[j]),names[j]))
        if abs(rank[i]-rank[j])>.10+1e-12:
            continue
        sign=-1 if exit_flag else 1
        weight[i]+=sign
        weight[j]-=sign
        used.append(j)
        balance.append(rank[i]-rank[j])
    assert weight.sum()==0 and abs(weight).sum()==2*len(used)
    return [len(switches),len(used),len(set(used)),sum(balance),sum(map(abs,balance)),
            *speed.bound(weight,y)]


def controls():
    names=["T","Z","A","new"]
    old=dict(T=False,Z=False,A=False)
    fast=np.array([True,False,False,True])
    rank=np.array([.5,.5625,.4375,.5])
    y=np.array([.05,.07,0.,.1])
    assert match(names,old,fast,rank,y,False)==[1,1,1,.0625,.0625,1,1]
    assert match(names,dict.fromkeys(old,True),~fast,rank,y,True)[-2:]==[-1,-1]
    y[2]=np.nan
    assert match(names,old,fast,rank,y,False)[-2:]==[0,1]
    rank[0]=0
    assert match(names,old,fast,rank,y,False)[1]==0


def report(a):
    assert a.shape==(48,7)
    switches,n,unique,bias,distance,lo,hi=a.sum(0)
    dates=int((a[:,1]>0).sum())
    if n==0:
        return dict(switches=int(switches),pairs=0,passes=False)
    halves=[float(v[:,5].sum()/v[:,1].sum()) if v[:,1].sum() else None for v in np.array_split(a,2)]
    ix=((np.random.default_rng(900).integers(48,size=(5000,12,1))+np.arange(4))%48).reshape(5000,48)
    totals=a[ix].sum(1)
    p=min(1.,float(4*(1+(totals[:,5]>=2*lo/n*totals[:,1]).sum())/5001))
    return dict(switches=int(switches),pairs=int(n),dates=dates,distinct_peer_dates=int(unique),
                coverage=float(n/switches),mean_distance=float(distance/n),rank_bias=float(bias/n),
                bounds=[float(lo/n),float(hi/n)],halves=halves,adjusted_p=p,
                passes=bool(n>=100 and n>=.5*switches and dates>=36 and lo/n>=.02
                            and all(v is not None and v>0 for v in halves) and p<=.05))


def study(data,year,check):
    previous={}
    rows={}
    def observe(i,sector,names,fast,width,y):
        if sector in previous:
            last,old=previous[sector]
            assert last<i
            rank=percentile(width)
            rows.setdefault(i,[]).append([match(names,old,fast,rank,y,k) for k in (False,True)])
        previous[sector]=(i,dict(zip(names,fast)))
    parent=speed.compare(data,year,check,observe)
    assert parent==json.loads((tr.HERE/"range_speed_result.json").read_bytes())[str(year)]
    a=np.array([rows[i] for i in sorted(rows)])
    assert a.shape==(48,11,2,7)
    check()
    return {k:report(a[:,:,j].sum(1)) for j,k in enumerate(("entry","exit"))}


if __name__=="__main__":
    check=tr.idle_check()
    check()
    controls()
    result={"2022":study(speed.rs.rp.load(check)[0],2022,check),
            "2023":study(speed.rs.ac.vintage.load(check)[2],2023,check)}
    check()
    path=tr.HERE/"range_transitions_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
