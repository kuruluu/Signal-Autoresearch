"""Score registered leveraged ETF flow and intraday forecast diagnostics."""
import hashlib
import json

import numpy as np

from researchlab.leveraged_rebalance_capture import BASE, OUT, LEVERAGE
from researchlab.research_review import read_records, require_review_complete


def block_mean_interval(values):
    n=len(values)
    rng=np.random.default_rng(638)
    draws=[]
    for _ in range(20):
        starts=rng.integers(n,size=(500,(n+19)//20))
        index=((starts[:,:,None]+np.arange(20))%n).reshape(500,-1)[:,:n]
        draws.extend(np.nanmean(values[index],axis=1))
    return np.quantile(draws,[.025,.975]).tolist()


def flow(data,forward):
    dates=data["dates"]
    panel=data["issuer"]
    index=data["index"]
    leverage=np.array(list(LEVERAGE.values()))
    result=[]
    nominal=dates[1:-1] if forward else dates[1:]
    for i,d in enumerate(nominal,start=1):
        prev=dates[i-1]
        left,right=(d,dates[i+1]) if forward else (prev,d)
        if not all(prev in rows and left in rows and right in rows for rows in panel.values()):
            result.append([np.nan]*(3+len(LEVERAGE)))
            continue
        returns=index[d]/index[prev]-1
        assets=np.array([panel[s][prev][1] for s in LEVERAGE])
        inflow=np.array([panel[s][right][0]/panel[s][left][0]-1 for s in LEVERAGE])
        mechanical=assets*leverage*(leverage-1)*returns
        actual=mechanical+assets*leverage*inflow
        result.append([returns,abs(mechanical.sum()),abs(actual.sum()),
                       *(np.abs(mechanical)-np.abs(actual))])
    result=np.array(result)
    spread=result[:,1]-result[:,2]
    counts=int(np.isfinite(spread).sum())
    if counts<.98*len(nominal):
        raise ValueError("Insufficient matched flow coverage")

    def summary(mask):
        values=result[mask]
        differences=values[:,1]-values[:,2]
        covered=np.isfinite(differences)
        return dict(n=int(covered.sum()),mean_reduction_usd=float(np.nanmean(differences)),
                    reduction_pct=float(np.nanmean(differences)/np.nanmean(values[:,1])),
                    fraction_smaller=float((differences[covered]>0).mean()))
    all_dates=np.array(nominal)
    low,high=np.nanquantile(result[:,0],[.1,.9])
    return dict(pooled=summary(np.ones(len(nominal),dtype=bool)),
                reduction_ci95_usd=block_mean_interval(spread),
                fund_mean_reduction_usd=dict(zip(LEVERAGE,np.nanmean(result[:,3:],axis=0).tolist())),
                subperiods={"2016-2019":summary(all_dates<"2020"),"2020-2023":summary(all_dates>="2020")},
                return_tails={"bottom":summary(result[:,0]<=low),"top":summary(result[:,0]>=high)})


def forecast(data):
    dates=data["dates"]
    marks=data["marks"]
    daily=data["daily"]
    issuer=data["issuer"]
    full=set(data["full"])
    train_x,train_y=[],[]
    output={}
    for i,d in enumerate(dates):
        if i<20 or d not in full or d not in marks or not all(dates[i-2] in r for r in issuer.values()):
            continue
        pre,entry,exit_price=marks[d]
        move=pre/daily[dates[i-1]][0]-1
        liquidity=np.mean([daily[day][0]*daily[day][1] for day in dates[i-20:i]])
        size=sum(m*(m-1)*issuer[s][dates[i-2]][1] for s,m in LEVERAGE.items())/liquidity
        features=[1,move,move*abs(move),abs(move),size,move*size]
        target=np.log(exit_price/entry)
        if d>="2019-01-01" and len(train_y)>=500:
            past=np.array(train_x)
            beta=np.linalg.lstsq(past[:,:4],train_y,rcond=None)[0]
            gamma=np.linalg.lstsq(past,train_y,rcond=None)[0]
            y0=float(beta@features[:4])
            y1=float(gamma@features)
            output[d]=[(target-y0)**2,(target-y1)**2,float(gamma[-1]),y0>0,y1>0,float(exit_price/entry-1)]
        train_x.append(features)
        train_y.append(target)
    start="2019-01-01"
    calendar=[d for d in data["full"] if d>=start]

    def summarize(keys):
        rows=np.array([output[d] for d in keys if d in output])
        b,a=rows[:,:2].mean(axis=0)
        difference=rows[:,4]-rows[:,3]
        disagrees=difference!=0
        gross=difference*rows[:,5]
        return dict(n=len(rows),coverage=len(rows)/len(keys),baseline_mse=float(b),
                    augmented_mse=float(a),r2=float(1-a/b),
                    interaction_positive=int((rows[:,2]>0).sum()),
                    disagreement_count=int(disagrees.sum()),
                    gross_diff_on_disagreement=float(gross[disagrees].mean()),
                    mean_net_diff_base=float(np.mean(difference*((1+rows[:,5])*(1-.0002)/(1+.0002)-1))),
                    mean_net_diff_stress=float(np.mean(difference*((1+rows[:,5])*(1-.0005)/(1+.0005)-1))))
    results={"pooled":summarize(calendar),
             "2019-2020":summarize([d for d in calendar if d<"2021"]),
             "2021-2023":summarize([d for d in calendar if d>="2021"])}
    differences=np.array([output[d][0]-output[d][1] if d in output else np.nan for d in calendar])
    ci=block_mean_interval(differences)
    advance=(ci[0]>0 and all(results[k]["coverage"]>=.95 and results[k]["r2"]>0
                            for k in ("2019-2020","2021-2023"))
             and results["pooled"]["mean_net_diff_stress"]>0)
    return dict(results=results,mean_squared_error_improvement_ci95=ci,advance=advance)


def evaluate(data):
    return dict(flow_same_date=flow(data,False),flow_next_date=flow(data,True),forecast=forecast(data))


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    raw=(OUT/"letf_raw_combined_inputs.json").read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=json.loads((OUT/"INPUT_QUALITY.json").read_text())["input_sha256"]:
        raise ValueError("Input digest mismatch")
    report=dict(input_sha256=digest,**evaluate(json.loads(raw)))
    payload=json.dumps(report,indent=2,allow_nan=False)+"\n"
    (OUT/"RESULTS.json").write_text(payload,encoding="utf-8")
    print(payload)
