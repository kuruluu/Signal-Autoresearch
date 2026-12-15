"""Independent calendar enumeration, scalar windows and partial regression."""
import calendar
from datetime import date
import json
import math
import sqlite3
import numpy as np
import calendar_volume as cv
tr=cv.dt.tr


def flags(day):
    dates=[date(day.year,day.month,k) for k in range(1,calendar.monthrange(day.year,day.month)[1]+1)]
    week=[d for d in dates if d.weekday()<5]
    friday=[d for d in week if d.weekday()==4]
    return dict(first=day==week[0],last=day==week[-1],third=day==friday[2])


def audit(days,c,v,check,observer=None,joint=None):
    dates=[]
    x,y,events=[],[],[]
    missing=0
    for j,day in enumerate(days):
        if day<'2019':
            continue
        if j%200==0:
            check()
        target=date.fromisoformat(day)
        if str(np.busday_offset(days[j-1],1))!=day:
            missing+=1
            continue
        dates.append(day)
        events.append(flags(target))
        for s in range(9):
            a=v[:,s]
            x.append([float(i==s) for i in range(9)]+[float(target.weekday()==w) for w in range(1,5)]+[
                abs(c[j-1,s]-c[j-2,s])/c[j-2,s],
                math.log(20*a[j-1]/math.fsum(a[j-21:j-1])),
                math.log(4*math.fsum(a[j-5:j])/math.fsum(a[j-25:j-5]))])
            y.append(math.log(20*a[j]/math.fsum(a[j-20:j])))
    n=sum(d<'2021' for d in dates)
    m=len(dates)-n
    a,b=np.split(np.asarray(x),[9*n])
    u,w=np.split(np.asarray(y),[9*n])
    def partial(t):
        return np.linalg.solve(a.T@a,a.T@t)
    train_error=u-a@partial(u)
    test_error=w-b@partial(u)
    loss=(test_error**2).reshape(m,9).mean(1)
    starts=np.random.default_rng(931).integers(m,size=(5000,(m+19)//20))
    weights=np.zeros((5000,m),dtype=np.int16)
    for j in range(m):
        np.add.at(weights,(np.arange(5000),(starts[:,j//20]+j%20)%m),1)
    assert (weights.sum(1)==m).all()
    weights=weights.astype(float)
    if joint is not None:
        joint(a,b,u,w,dates,events,weights)
    results={}
    for rule in cv.RULES:
        check()
        original=cv.evaluate(days,c,v,rule)
        mask=np.array([row[rule] for row in events])
        t,z=np.split(np.repeat(mask.astype(float),9),[9*n])
        residual=t-a@partial(t)
        slope=float((residual@train_error)/(residual@residual))
        adjusted=test_error-slope*(z-b@partial(t))
        diff=loss-(adjusted**2).reshape(m,9).mean(1)
        def gain(index):
            return float(diff[index].sum()/loss[index].sum())
        halves=[gain(slice(0,(m+1)//2)),gain(slice((m+1)//2,None))]
        p=min(1.,6*(1+int(np.count_nonzero(weights@(diff-diff.mean())>=diff.sum())))/5001)
        event=mask[n:]
        overall=gain(slice(None))
        derived=dict(train_dates=n,test_dates=m,events=int(event.sum()),skipped=missing,
                     gain=overall,halves=halves,event_gain=gain(event),slope=slope,adjusted_p=p,
                     passed=bool(overall>=.005 and min(halves+[slope,gain(event)])>0 and p<=.05))
        assert derived.keys()==original.keys()
        for key,value in derived.items():
            np.testing.assert_allclose(value,original[key],atol=1e-10,rtol=0,err_msg=rule+' '+key)
        results[rule]=original
        if observer is not None:
            observer(rule,dates[n:],event,w.reshape(m,9),test_error.reshape(m,9)**2,
                     adjusted.reshape(m,9)**2)
    return results


def run(check,observer=None,joint=None):
    check()
    db=sqlite3.connect((cv.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    out={}
    for group in cv.PANELS:
        for rule in cv.RULES:
            key='N.calvol1.'+group+'.'+rule
            row=db.execute('select packet from tasks where id=?',(key,)).fetchone()
            assert row and json.loads(row[0])==cv.packet(group,rule)
        data=cv.panel.panel() if group=='sector' else cv.dt.cohort()[0]
        if group=='sector':
            assert not cv.panel.audit(data)['exclusions']
        trace=None if observer is None else lambda *args:observer(group,*args)
        combined=None if joint is None else lambda *args:joint(group,*args)
        out[group]=audit(data[1],data[3],data[5]['volume'],check,trace,combined)
    db.close()
    check()
    return out


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'calendar_volume_audit_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for group,studies in result.items():
        for name,r in studies.items():
            print(group,name,r['events'],round(r['gain'],6),round(r['event_gain'],5),r['adjusted_p'],r['passed'])
