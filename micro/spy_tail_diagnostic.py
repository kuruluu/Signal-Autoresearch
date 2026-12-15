"""Descriptive score decomposition, no fitting or allocation changes."""
import json
from itertools import groupby
import numpy as np
import audit_spy_tail as audit
tail=audit.tail
tr=tail.sv.tr


def runs(hit):
    lengths=[len(list(g)) for k,g in groupby(hit) if k]
    return max(lengths,default=0),sum(n-1 for n in lengths)/sum(lengths) if lengths else None


def evaluate(rows,era,previous):
    days,q,r=map(np.asarray,zip(*rows))
    u=r[:,None]-q
    loss=np.where(u<0,-.9*u,.1*u)
    years=np.array([d[:4] for d in days])
    report={}
    for j,model in enumerate((*tail.MODELS,'joint')):
        if j<3:
            audit.audit(rows,model,previous[model]['metrics'][era])
        base=loss[:,4]
        diff=base-loss[:,j]
        def gain(i):
            return float(diff[i].sum()/base[i].sum())
        report[model]=dict(overall=gain(slice(None)),
            worst_year_omission=min(gain(years!=year) for year in set(years)),
            omit_five=gain(np.argsort(diff,kind='stable')[:-5]))
    hit=u[:,3]<0
    longest,repeat=runs(hit)
    report['joint'].update(longest_run=longest,repeat_fraction=repeat,
        thirds=[dict(n=len(i),breaches=int(hit[i].sum()),rate=float(hit[i].mean()))
                for i in np.array_split(np.argsort(q[:,3],kind='stable'),3)])
    assert abs(report['joint']['overall']-previous['history']['metrics'][era]['vs_unscaled'])<1e-10
    return report


if __name__=='__main__':
    check=tr.idle_check()
    check()
    assert runs([True,True,False,True])==(2,1/3)
    assert runs([False])==(0,None)
    parent=json.loads((tr.HERE/'spy_tail_result.json').read_bytes())
    out={}
    for era,rows in audit.rebuild(check).items():
        check()
        out[era]=evaluate(rows,era,parent)
    print(json.dumps(out,indent=2,allow_nan=False))
