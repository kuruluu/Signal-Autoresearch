"""Decompose fixed ETF volume forecasts without selecting new models."""
import json
from datetime import date
import numpy as np
import calendar_volume_audit as audit
tr=audit.tr


def summarize(dates,event,y,base,aug):
    dates=[date.fromisoformat(d) for d in dates]
    delta=base-aug
    day=delta.sum(1)
    full=base.sum()
    quarter=event & np.array([d.month%3==0 for d in dates])
    def contribution(mask):
        return float(day[mask].sum()/full)
    def omit(score,positive=False):
        keep=np.ones(len(day),bool)
        candidates=np.flatnonzero(event & (score>0)) if positive else np.flatnonzero(event)
        remove=candidates[np.argsort(-score[candidates],kind='stable')[:3]]
        keep[remove]=False
        return float(day[keep].sum()/base[keep].sum())
    def gain(mask):
        return float(day[mask].sum()/base[mask].sum())
    leaves=[float(np.delete(delta,j,axis=1).sum()/np.delete(base,j,axis=1).sum()) for j in range(9)]
    total=gain(slice(None))
    assert abs(total-contribution(event)-contribution(~event))<1e-12
    assert abs(contribution(event)-contribution(quarter)-contribution(event & ~quarter))<1e-12
    return dict(total=total,event=contribution(event),other=contribution(~event),
                quarter_event=contribution(quarter),without_quarter=gain(~quarter),
                events=int(event.sum()),positive_dates=int((day[event]>0).sum()),
                annual={str(year):gain(np.array([d.year==year for d in dates])) for year in (2021,2022,2023)},
                omit_busy=omit(y.mean(1)),omit_best=omit(day,True),
                positive_funds=int((delta.sum(0)>0).sum()),leave_one=[min(leaves),max(leaves)])


def run(check):
    result={}
    def observe(group,rule,*args):
        result.setdefault(group,{})[rule]=summarize(*args)
    original=audit.run(check,observe)
    assert original==json.loads((tr.HERE/'calendar_volume_audit_result.json').read_bytes())
    for group in original:
        for rule,r in original[group].items():
            out=result[group][rule]
            assert out['events']==r['events'] and abs(out['total']-r['gain'])<1e-10
    check()
    return result


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'calendar_influence_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for group,models in result.items():
        print(group,models['third'])
