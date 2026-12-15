"""Frozen six-task calendar participation study, no order interface."""
from datetime import date,timedelta
import hashlib
import json
from pathlib import Path
import numpy as np
import direction_transfer as dt
import panel

HERE=Path(__file__).resolve().parent
STAGE='calvol1'
PANELS=('sector','style')
RULES=('first','last','third')


def shift(d,step):
    d+=timedelta(days=step)
    while d.weekday()>4:
        d+=timedelta(days=step)
    return d


def indicator(d,rule):
    return int({'first':shift(d,-1).month!=d.month,'last':shift(d,1).month!=d.month,
                'third':d.weekday()==4 and 15<=d.day<=21}[rule])


def packet(group,rule):
    assert group in PANELS and rule in RULES
    files=['calendar_volume.py','CALENDAR_VOLUME.md','panel.py','direction_transfer.py','etf_transfer.py','etf_transfer_source.py']
    h=hashlib.sha256()
    for f in files:
        h.update((HERE/f).read_bytes().replace(b'\r\n',b'\n'))
    return dict(parent='CALENDAR_VOLUME.md',source=group,stage=STAGE,rule=rule,digest=h.hexdigest())


def register(db,add):
    for rule in RULES:
        for group in PANELS:
            p=packet(group,rule)
            key='N.'+STAGE+'.'+group+'.'+rule
            add(db,key,p['parent'],STAGE,group,dict(rule=rule,digest=p['digest']))
            if json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])!=p:
                raise ValueError('registration conflict')


def design(c,v,i,d,rule):
    return np.column_stack([np.eye(9),np.tile(np.eye(5)[d.weekday(),1:],(9,1)),
        abs(c[i]/c[i-1]-1),np.log(v[i]/v[i-20:i].mean(0)),
        np.log(v[i-4:i+1].mean(0)/v[i-24:i-4].mean(0)),np.full(9,indicator(d,rule))])


def solve(x,y):
    b=np.linalg.lstsq(x,y,rcond=None)[0]
    q,r=np.linalg.qr(x)
    np.testing.assert_allclose(np.linalg.solve(r,q.T@y),b,atol=1e-9,rtol=0)
    return b


def evaluate(days,c,v,rule):
    assert days==sorted(set(days)) and days[-1]=='2023-12-29' and c.shape==v.shape==(len(days),9)
    assert np.isfinite(c).all() and np.isfinite(v).all() and min(c.min(),v.min())>0
    x,y,dates=[],[],[]
    skipped=0
    for i in range(24,len(days)-1):
        d=shift(date.fromisoformat(days[i]),1)
        if d.year<2019:
            continue
        if d.isoformat()!=days[i+1]:
            skipped+=1
            continue
        dates.append(d)
        x.append(design(c,v,i,d,rule))
        if len(x)%100==1:
            np.testing.assert_array_equal(x[-1],design(c[:i+1],v[:i+1],i,d,rule))
        y.append(np.log(v[i+1]/v[i-19:i+1].mean(0)))
    x,y=np.array(x),np.array(y)
    n=sum(d.year<2021 for d in dates)
    assert dates[n-1].year==2020 and dates[n].year==2021 and dates[0].year==2019
    train=x[:n].reshape(-1,x.shape[2])
    target=y[:n].ravel()
    b=solve(train,target)
    reduced=solve(train[:,:-1],target)
    base=((x[n:,:,:-1]@reduced-y[n:])**2).mean(1)
    diff=base-((x[n:]@b-y[n:])**2).mean(1)
    event=x[n:,0,-1]==1
    m=len(diff)
    ix=((np.random.default_rng(931).integers(m,size=(5000,(m+19)//20,1))+np.arange(20))%m).reshape(5000,-1)[:,:m]
    p=min(1.,6*(1+int((diff[ix].mean(1)>=2*diff.mean()).sum()))/5001)
    def gain(mask):
        return float(diff[mask].sum()/base[mask].sum())
    g=gain(slice(None))
    halves=[gain(a) for a in np.array_split(np.arange(m),2)]
    return dict(train_dates=n,test_dates=m,events=int(event.sum()),skipped=skipped,
        gain=g,halves=halves,event_gain=gain(event),slope=float(b[-1]),adjusted_p=p,
        passed=bool(g>=.005 and min(halves+[b[-1],gain(event)])>0 and p<=.05))


def execute(key,p,ask):
    group,rule=p['source'],p['rule']
    if p!=packet(group,rule) or key!='N.'+STAGE+'.'+group+'.'+rule:
        raise ValueError('calendar volume drift')
    data=panel.panel() if group=='sector' else dt.cohort()[0]
    if group=='sector' and panel.audit(data)['exclusions']:
        raise ValueError('sector eligibility')
    args=data[1],data[3],data[5]['volume'],rule
    metrics=evaluate(*args)
    if evaluate(*args)!=metrics:
        raise ValueError('forecast replay drift')
    value=metrics['gain']
    prompt=f'Does relative MSE reduction {value:+.12f} reach at least 0.005? Give numerical comparison in reason. Judge this condition only.'
    reply=ask(key,prompt,['decision','reason'],{'decision':['yes','no']})
    return dict(status='exploratory only',metrics=metrics,reply=reply,
                correct=reply['decision']==('yes' if value>=.005 else 'no'),promotion=False)
