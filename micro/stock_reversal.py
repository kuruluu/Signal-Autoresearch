"""Exploratory within-sector ranks with interval censoring of unresolved outcomes."""
import os
for k in ("MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[k]="1"
from collections import Counter,defaultdict
import json
from pathlib import Path
import math
import numpy as np
import stock_source as src
import stock_coverage as coverage

HERE=Path(__file__).resolve().parent
PROTOCOL="76c63a66bde7e7af091281b47f115776915a6d0c02e7d32f2b47befdd124ae88"


def unit_rank(values):
    unique,index,count=np.unique(values,return_inverse=True,return_counts=True)
    if len(unique)<2:
        raise ValueError("constant ranking")
    mid=(count.cumsum()-(count+len(values))/2)[index]
    return mid/np.linalg.norm(mid)


def compare(candidate,baseline,labels):
    x=np.asarray(candidate)
    b=np.asarray(baseline)
    y=np.asarray(labels,dtype=float)
    if not np.isfinite(x).all() or not np.isfinite(b).all() or np.isinf(y).any():
        raise ValueError("invalid values")
    good=~np.isnan(y)
    n=len(y)
    if sum(good)<3:
        raise ValueError("too few observed outcomes")
    def scores(a,c):
        rank=unit_rank(a)
        return np.stack([rank,rank-unit_rank(c)])
    known=unit_rank(y[good])
    diag=scores(x[good],b[good])@known
    if good.all():
        return np.stack([diag,diag,diag])
    # Twice the centered outcome ranks equal signed pairwise win totals.
    # Bound all unknown pair orientations by the triangle inequality.
    z=scores(x,b)
    u=y[good]
    wins=np.sign(u[:,None]-u).sum(1)
    center=z[:,good]@wins/2
    free=z[:,~good]
    radius=np.abs(free[:,:,None]-z[:,None,good]).sum((1,2))/2
    radius+=np.abs(free[:,:,None]-free[:,None,:]).sum((1,2))/4
    # Inserting extra observations cannot shrink gaps among observed midranks.
    # Their old centered norm is a lower bound. All distinct is the upper.
    least=np.linalg.norm(wins)/2
    most=math.sqrt((n**3-n)/12)
    limits=np.stack([a/d for a in (center-radius,center+radius) for d in (least,most)])
    return np.stack([diag,limits.min(0),limits.max(0)]).clip([-1,-2],[1,2])


def actions(sectors,events):
    aliases={s:s for s in sectors}
    for (kind,_),r in events.items():
        if kind=="name_changes":
            old,new=r["old_symbol"],r["new_symbol"]
            if r["process_date"]>src.ASOF and old in sectors:
                aliases[new]=old
            elif r["process_date"]<=src.ASOF and new in sectors:
                aliases[old]=new
    cash=defaultdict(dict)
    structural=defaultdict(list)
    for (kind,_),r in events.items():
        if kind=="name_changes":
            continue
        symbol=r.get("symbol") or r.get("acquiree_symbol") or r.get("source_symbol")
        if not symbol:
            raise ValueError("unsupported action")
        s=aliases.get(symbol)
        if s is None:
            continue
        date=r.get("ex_date") or r.get("effective_date")
        if not date:
            raise ValueError("undated action")
        if kind=="cash_dividends":
            amount=float(r["rate"])
            if date in cash[s] or not math.isfinite(amount) or amount<=0:
                structural[s].append((date,r["process_date"],"ambiguous cash"))
            else:
                cash[s][date]=amount
        else:
            structural[s].append((date,r["process_date"],kind))
    return cash,structural


def signals(i,days,bars,group,structural):
    out={}
    for s in group:
        if any(days[i-20]<day<=days[i] and posted<=days[i] and kind!="ambiguous cash"
               for day,posted,kind in structural.get(s,())):
            continue
        rows=bars[s]
        close=rows[days[i]]["c"]
        out[s]=(-close/rows[days[i-5]]["c"],close/rows[days[i-20]]["c"])
    return out


def outcome(s,start,end,bars,cash,structural):
    row=bars[s]
    if not coverage.usable(row.get(start)):
        return None,"entry"
    if not coverage.usable(row.get(end)):
        return None,"exit"
    if any(start<day<=end for day,_,_ in structural.get(s,())):
        return None,"corporate_action"
    entitlement=sum(rate for day,rate in cash.get(s,{}).items() if start<day<=end)
    return (row[end]["o"]+entitlement)/row[start]["o"]-1,"observed"


def evaluate(data,h,stride):
    days,bars,eligible,cash,structural=data
    start=days.index("2023-01-03")
    sectors=sorted(eligible[days[start]])
    paths=[]
    pooled=[]
    reasons=Counter()
    exclusions=0
    dates=[]
    peers=[]
    for i in range(start,len(days)-h-1,stride):
        day=days[i]
        dates.append(day)
        all_rows=[]
        comparisons=[]
        for sector in sectors:
            group=eligible[day][sector]
            x=signals(i,days,bars,group,structural)
            exclusions+=len(group)-len(x)
            if len(x)<5:
                raise ValueError("small sector")
            peers.append(len(x))
            rows=[]
            for s,(candidate,base) in x.items():
                y,reason=outcome(s,days[i+1],days[i+1+h],bars,cash,structural)
                reasons[reason]+=1
                rows.append((candidate,base,y))
            all_rows.extend(rows)
            comparisons.append(compare(*zip(*rows)))
        paths.append(comparisons)
        pooled.append(compare(*zip(*all_rows)))
    paths=np.array(paths)
    series=paths.mean(1)
    n=len(series)
    block=4 if stride==5 else 20
    rng=np.random.default_rng(59321)
    starts=rng.integers(n,size=(5000,(n+block-1)//block))
    idx=((starts[:,:,None]+np.arange(block))%n).reshape(5000,-1)[:,:n]
    draws=series[idx].mean(1)
    loo=[float(np.delete(paths,j,axis=1)[:,:,1,1].mean()) for j in range(len(sectors))]
    halves=[float(a[:,1,1].mean()) for a in np.array_split(series,2)]
    return dict(first=dates[0],last=dates[-1],dates=n,blocks=n//block,
        peers=[min(peers),max(peers)],outcomes=dict(reasons),structural_exclusions=exclusions,
        sector=series.mean(0).tolist(),unadjusted=np.mean(pooled,0).tolist(),
        descriptive_gain=[float(np.quantile(draws[:,1,1],.025)),float(np.quantile(draws[:,2,1],.975))],
        lower_gain_halves=halves,leave_one_sector_range=[min(loo),max(loo)],
        materiality=bool(series[:,1,1].mean()>=.02 and min(halves)>0))


def reconcile(events,fetch=False):
    changes={r["new_symbol"]:r for (kind,_),r in events.items()
             if kind=="name_changes" and src.ASOF<r["process_date"]<=src.LAST}
    if sorted(changes)!=["COR","EG","FI","RVTY"]:
        raise ValueError("successor set drift")
    records,h=src.batch(sorted(changes),"actions",src.Alpaca() if fetch else None)
    if h!="34f754811c62d901524f8b032ad8c4358b8993fda5be91e4af8a76723c496447":
        raise ValueError("successor source drift")
    augmented=events.copy()
    dates={(r["symbol"],r["ex_date"]) for (k,_),r in events.items() if k=="cash_dividends"}
    for r in records["cash_dividends"]:
        if not "2023-01-03"<=r["ex_date"]<=src.LAST:
            continue
        change=changes[r["symbol"]]
        key=(change["old_symbol"],r["ex_date"])
        if not r["cusip"] or r["cusip"]!=change["new_cusip"] or r["cusip"]!=change["old_cusip"] or key in dates:
            raise ValueError("unverified identity or duplicate distribution")
        dates.add(key)
        augmented["cash_dividends",r["id"]]=r
    if len(augmented)!=len(events)+3:
        raise ValueError("unexpected action count")
    return augmented,h


def inputs(repaired=False):
    if src.digest((HERE/"STOCK_REVERSAL_V1.md").read_bytes().replace(b"\r\n",b"\n"))!=PROTOCOL:
        raise ValueError("plan drift")
    frozen=json.loads((HERE/"stock_coverage_result.json").read_text())
    sectors,days,bars,events,inputs=coverage.load()
    audit=json.loads((src.ROOT/"eligibility.json").read_bytes())
    for group in src.groups(audit["literal_differences"]):
        inputs.append(src.batch(group,"literal")[1])
    if src.digest(json.dumps(inputs).encode())!=frozen["input_digest"]:
        raise ValueError("input drift")
    eligible,_=coverage.eligibility(days,sectors,bars)
    if eligible!=audit["formation"]:
        raise ValueError("eligibility changed")
    extra={}
    if repaired:
        events,h=reconcile(events)
        extra=dict(supplement=h,additional_cash_actions=3,correction="successor cash actions 1")
    cash,structural=actions(sectors,events)
    data=days,bars,eligible,cash,structural
    return data,frozen,extra


def run(repaired=False):
    data,frozen,extra=inputs(repaired)
    return dict(protocol=PROTOCOL,source=frozen["input_digest"],status="exploratory only",**extra,
                rows="observed cases, lower bound, upper bound",columns="reversal IC, IC minus momentum",
                tests={f"h{h}_step{stride}":evaluate(data,h,stride) for h,stride in ((5,5),(1,5),(20,5),(5,1))})
