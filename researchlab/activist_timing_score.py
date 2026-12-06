"""Score fixed initial-13D diagnostic without promoting provisional mappings."""
from collections import defaultdict
import hashlib
import json
from math import log,log1p

import numpy as np

from researchlab.activist_price_capture import BASE, OUT
from researchlab.research_review import read_records, require_review_complete

WINDOWS={"pre":("pre","pre_end",1),"event":("pre_end","anchor",1),
         "full":("pre","classic_end",1),"forward1":("entry","exit1",0),
         "forward5":("entry","exit5",0),"forward20":("entry","exit20",0)}


def spy_wealth(prices, dividends):
    rows={}
    prev=prices[min(prices)]
    wealth=[1.,1.]
    for d,pair in sorted(prices.items()):
        cash=dividends.get(d,[0])[0]
        wealth=[w*(p+cash)/q for w,p,q in zip(wealth,pair,prev,strict=True)]
        rows[d]=wealth
        prev=pair
    return rows


def stock_mark(record,day,mode,egn):
    if day is None:
        return None
    if egn:
        if day>=egn["crossover"]:
            successor=(record["successor"] or {}).get(day)
            return egn["ratio"]*successor[mode] if successor else None
        observed=(record["raw"] or {}).get(day)
    else:
        observed=record["adjusted"].get(day)
    return observed[mode] if observed else None


def event_returns(data, audit):
    market=spy_wealth(data["spy"],data["spy_dividends"])
    egn=audit["egnoverride"]
    unresolved=defaultdict(list)
    for item in audit["actions"]:
        if item["state"] in ("edge unresolved","unresolved factor"):
            unresolved[item["accession"]].append(item["day"])
    results={}
    for accession,p in data["plan"].items():
        values={}
        for name,(begin,end,mode) in WINDOWS.items():
            a,b=p[begin],p[end]
            if (a is None or b is None or any(a<t<=b for t in unresolved[accession])
                    or (p["symbol"]=="HTZ" and a<audit["htz_valid_from"])):
                continue
            source=data["prices"][accession]
            override=egn if accession==egn["accession"] and b>=egn["crossover"] else None
            first,last=(stock_mark(source,d,mode,override) for d in (a,b))
            if first is not None and last is not None:
                values[name]=log(last/first)-log(market[b][mode]/market[a][mode])
        results[accession]=values
    return results


def month_interval(months):
    groups=sorted(months)
    sums=np.array([sum(months[k]) for k in groups])
    counts=np.array([len(months[k]) for k in groups])
    rng=np.random.default_rng(648)
    draws=rng.integers(len(groups),size=(10000,len(groups)))
    means=sums[draws].sum(axis=1)/counts[draws].sum(axis=1)
    return np.quantile(means,[.025,.975]).tolist()


def summary(ids, rows, plan, window):
    grouped=defaultdict(list)
    for accession in ids:
        if window in rows[accession]:
            grouped[plan[accession]["anchor"][:7]].append(rows[accession][window])
    values=np.array([x for a in grouped.values() for x in a])
    if not len(values):
        return dict(n=0,nominal=len(ids))
    interval=month_interval(grouped)
    out=dict(n=len(values),nominal=len(ids),clusters=len(grouped),mean=float(values.mean()),
             median=float(np.median(values)),positive=float((values>0).mean()),ci95=interval)
    if window.startswith("forward"):
        for label,fee in (("base",.001),("stress",.0025)):
            adjustment=log1p(-fee)-log1p(fee)
            out[f"mean_net_{label}"]=float(values.mean()+adjustment)
            out[f"ci95_net_{label}"]=[v+adjustment for v in interval]
    return out


def evaluate(data,audit):
    plan=data["plan"]
    rows=event_returns(data,audit)
    groups={"candidate":list(plan),
            "dated_identity":[k for k,r in plan.items() if r["status"]=="dated_source"]}
    results={}
    for label,ids in groups.items():
        by_period={"pooled":ids,"2016-2019":[k for k in ids if plan[k]["anchor"]<"2020"],
                   "2020-2023":[k for k in ids if plan[k]["anchor"]>="2020"]}
        results[label]={period:{w:summary(keys,rows,plan,w) for w in WINDOWS}
                        for period,keys in by_period.items()}
    pooled=results["dated_identity"]["pooled"]["forward20"]
    periods=[results["dated_identity"][k]["forward20"] for k in ("2016-2019","2020-2023")]
    identity=len(groups["dated_identity"])/len(groups["candidate"])
    forward=results["candidate"]["pooled"]["forward20"]["n"]/len(groups["candidate"])
    advance=(identity>=.8 and forward>=.8 and all(p["n"]>=15 and p["mean_net_stress"]>0 for p in periods)
             and pooled["ci95_net_stress"][0]>0)
    return dict(groups=results,identity_coverage=identity,forward_coverage=forward,advance=advance)


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    raw=(OUT/"activist_raw_price_inputs.json").read_bytes()
    quality=json.loads((OUT/"PRICE_INPUT_QUALITY.json").read_text())
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=quality["input_sha256"]:
        raise ValueError("Frozen prices changed")
    audit=(OUT/"ENTITLEMENT_QUALITY.json").read_bytes()
    result=dict(input_sha256=digest,entitlement_sha256=hashlib.sha256(audit).hexdigest(),
                **evaluate(json.loads(raw),json.loads(audit)))
    (OUT/"RESULTS.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for label,periods in result["groups"].items():
        print(label,{p:row["forward20"] for p,row in periods.items()})
        print("full",periods["pooled"]["full"])
    print("Advance",result["advance"])
