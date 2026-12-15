"""Offline post-meeting risk comparison, separate from frozen model."""
import hashlib
import json
from pathlib import Path
import numpy as np
import spy_range_audit as audit
tr=audit.tr


def meetings():
    dates=[]
    for folder,pin in [('p126_audit','05ee32d3c866a8d445b683f6c06a36a2b0e686b03dc43289121bb104c2e924a9'),
                       ('p126_later_audit','76bc6729f328c28e3417a997a20364924833192e420186bcecd5ce67d3d65fc3')]:
        raw=Path('research/replication_first',folder,'completion.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=pin:
            raise ValueError('calendar drift')
        dates.extend(r['date'] for r in json.loads(raw)['rows'] if '1994'<=r['date']<'2024'
                     and r.get('status','held_scheduled')=='held_scheduled')
    assert dates==sorted(set(dates)) and len(dates)==239 and '2020-03-18' not in dates
    return set(dates)


def flag(days,i,events):
    return int(any(d in events for d in days[i-4:i+1]))


def summary(rows):
    a,b,q,beta,event=np.array(rows).T
    d=a-b
    e=event>0
    gain=float(d.mean()/a.mean())
    n=len(a)
    starts=np.random.default_rng(924).integers(n,size=(5000,(n+7)//8,1))
    idx=((starts+np.arange(8))%n).reshape(5000,-1)[:,:n]
    p=(1+int((d[idx].mean(1)>=2*d.mean()).sum()))/5001
    return dict(n=n,events=int(e.sum()),gain=gain,event_gain=float(d[e].sum()/a[e].sum()),
                median_slope=float(np.median(beta)),qlike=float(q.mean()),p=p,
                passed=bool(np.median(beta)<0 and gain>=.01 and q.mean()>0 and p<=.025))


def run(check):
    check()
    assert [flag(list(range(11)),i,{5}) for i in range(4,11)]==[0,1,1,1,1,1,0]
    events=meetings()
    days,records=audit.build_records()
    assert events.issubset(days) and days[-1]<'2024'
    records=[r for r in records if days[r[0]]>='1994']
    x=np.array([f+[flag(days,i,events)] for i,f,_ in records])
    y=np.array([v for _,_,v in records])
    out={'early':[],'late':[]}
    for j,(i,_,target) in enumerate(records):
        n=j-1
        if n<104 or days[i]<'2016'<=days[i+6]:
            continue
        if j%65==0:
            check()
        assert records[n-1][0]+6<i<=records[n][0]+6
        assert np.unique(x[:n,-1]).size==2
        vals=[]
        for k in (8,9):
            z=x[:n,:k]
            pred,lv,b=audit.estimate(z,y[:n],x[j,:k])
            design=np.column_stack([np.ones(n),z])
            q,r=np.linalg.qr(design)
            ref=np.linalg.solve(r,q.T@y[:n])
            np.testing.assert_allclose(np.r_[pred,b],np.r_[np.r_[1.,x[j,:k]]@ref,ref[1:]],rtol=0,atol=1e-9)
            vals.append(((target-pred)**2,np.expm1(target-lv)-(target-lv)))
        out['early' if days[i]<'2016' else 'late'].append(
            [vals[0][0],vals[1][0],vals[0][1]-vals[1][1],b[-1],x[j,-1]])
    report={k:summary(v) for k,v in out.items()}
    check()
    return report


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'spy_policy_reset_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
