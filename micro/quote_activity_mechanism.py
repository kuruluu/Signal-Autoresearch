"""Matched-stock diagnostic, offline only."""
from collections import defaultdict
import json
import sqlite3
import numpy as np
import audit_stock_quote as audit
import stock_quote_transfer_source as prior
import translation
import stock_quote_transfer as transfer


def verified_comparisons(db):
    replay=json.loads((translation.HERE/'stock_quote_replay_result.json').read_bytes())
    comparisons={}
    for target in transfer.original.TARGETS:
        for rule in transfer.original.RULES:
            key=f'N.stockquote2.{target}.{rule}'
            row=db.execute("select packet,result from tasks where id=? and status='done'",(key,)).fetchone()
            if row is None:
                raise RuntimeError('waiting for '+key)
            packet,result=map(json.loads,row)
            ref,previous=transfer.comparator(db,target,rule)
            if (packet!=transfer.packet(db,target,rule) or result['reference']!=ref or
                    result['promotion'] is not False or previous!=replay[ref]['metrics']):
                raise ValueError('replication evidence changed')
            comparisons[target,rule]=result
    return comparisons


def diagnostic(panel):
    history=defaultdict(list)
    later=[]
    years={d[:4] for d,s in panel}
    if len(years)!=1 or not years<={'2022','2023'}:
        raise ValueError('unexpected calendar')
    for (day,s),(_,x,y) in sorted(panel.items()):
        if x is None or y is None:
            continue
        row=np.array([x[1],x[2],x[4],y])
        if day[5:7]<'07':
            history[s].append(row)
        else:
            later.append((day,s,row))
    means={s:np.mean(v,axis=0) for s,v in history.items() if len(v)>=2}
    train=[(s,r) for s in means for r in history[s]]
    test=[(d,s,r) for d,s,r in later if s in means]
    if not test or not train:
        return dict(status='no eligible observations',passed=False)
    days,idx=np.unique([d for d,s,r in test],return_inverse=True)
    n=len(days)
    coverage=len(test)/len(later)
    overall=np.mean([r for s,r in train],axis=0)
    def compare(within):
        def center(s):
            return means[s] if within else overall
        a=np.array([r-center(s) for s,r in train])
        b=np.array([r-center(s) for _,s,r in test])
        def loss(k):
            beta,_,rank,_=np.linalg.lstsq(a[:,:k],a[:,3],rcond=None)
            if rank!=k:
                raise ValueError('deficient design')
            errors=(b[:,3]-b[:,:k]@beta)**2
            return np.bincount(idx,errors)/np.bincount(idx),beta.tolist()
        base,small=loss(2)
        full,large=loss(3)
        diff=base-full
        def gain(mask):
            denom=base[mask].sum()
            return float(diff[mask].sum()/denom) if denom else 0.
        q3=np.array([d[5:7]<'10' for d in days])
        result=dict(gain=gain(slice(None)),halves=[gain(q3),gain(~q3)],
                    baseline_slopes=small,slopes=large)
        if within:
            starts=np.random.default_rng(935).integers(n,size=(5000,(n+9)//10,1))
            ix=((starts+np.arange(10))%n).reshape(5000,-1)[:,:n]
            hits=int((diff[ix].mean(1)>=2*diff.mean()).sum())
            result['adjusted_p']=min(1.,2*(hits+1)/5001)
        return result
    pooled=compare(False)
    w=compare(True)
    return dict(dates=n,train=len(train),test=len(test),complete=len(later),
                stocks=len({s for _,s,_ in test}),coverage=coverage,pooled=pooled,within=w,
                passed=(coverage>=.6 and n>=70 and w['gain']>=.01 and
                        min(w['halves'])>0 and w['slopes'][-1]<0 and w['adjusted_p']<=.05))


if __name__=='__main__':
    check=translation.idle_check()
    check()
    db=sqlite3.connect((translation.HERE/'state'/'lab.db').as_uri()+'?mode=ro',uri=True)
    comparisons=verified_comparisons(db)
    results={}
    for year,source in [('2022',prior),('2023',audit.src)]:
        panel=audit.reconstruct(check,source)
        check()
        if year=='2022':
            for (target,rule),record in comparisons.items():
                metrics,omissions=transfer.score(panel,target,rule)
                if metrics!=record['metrics'] or omissions!=record['diagnostic']:
                    raise ValueError('2022 replay mismatch')
                check()
        results[year]=diagnostic(panel)
        check()
    results['timing_study_warranted']=all(row['passed'] for row in results.values())
    print(json.dumps(results,allow_nan=False,indent=2))
