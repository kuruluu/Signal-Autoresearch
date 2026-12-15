"""Bounded corporate spread screen. See SPY_CREDIT.md."""
import csv
import hashlib
import json
import math
import numpy as np
from spy_term import fit,score,audit,tr,source

URL='https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAA10Y&cosd=1997-01-01&coed=2023-12-31'
PIN='2bfe6133edfab16bdbae29cae9cafe44ef5cfd273f514fcaea773d8939ace367'


def credit():
    raw=(tr.HERE/'state/baa_bounded.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError('BAA10Y source drift')
    rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
    days=[r['observation_date'] for r in rows]
    assert days==sorted(set(days)) and '1997'<=days[0]<days[-1]<'2024'
    values={r['observation_date']:float(r['BAA10Y']) for r in rows if r['BAA10Y'] not in ('','.')}
    assert all(math.isfinite(x) for x in values.values())
    return values


def lag(days,i,v,c):
    assert i>=26
    a,b,k=days[i-26],days[i-5],days[i-1]
    if a in c and b in c and k in v:
        return math.log(v[k]),c[a],c[b]-c[a]


def run(check):
    check()
    z=np.column_stack([np.ones(180),np.random.default_rng(923).normal(size=(180,5))])
    for b in (0.,-.01):
        pred,beta=fit(z[:-1],(z[:,1]+b*z[:,-1])[:-1],z[-1])
        assert abs(beta-b)<1e-10 and abs(pred-z[-1,1]-b*z[-1,-1])<1e-10
    assert lag(list(range(27)),26,{25:1},{0:2,21:5})==(0.,2,3)
    assert lag(list(range(27)),26,{25:1},{0:2,22:5}) is None
    days,records=audit.build_records()
    dates,o,div=audit.sr.mh.inputs()
    assert dates==days and days[-1]<'2024'
    v,c=source(),credit()
    indices,x,y=[],[],[]
    eligible=0
    for i,f,_ in records:
        if days[i-1]<'2004':
            continue
        eligible+=1
        values=lag(days,i,v,c)
        if values is None:
            continue
        if eligible%100==0:
            check()
            assert values==lag(days[:i+1],i,{k:v[k] for k in v if k<=days[i-1]},
                               {k:c[k] for k in c if k<=days[i-5]})
        level,start,change=values
        indices.append(i)
        x.append([1,level,f[-1],f[3],start,change])
        y.append((o[i+6]+sum(div[i+2:i+7]))/o[i+1]-1)
    x,y,idx=map(np.asarray,(x,y,indices))
    rows={'early':[],'late':[]}
    for j,i in enumerate(indices):
        if j%80==0:
            check()
        n=int(np.searchsorted(idx,i-6))
        if n<104 or days[i]<'2016'<=days[i+6]:
            continue
        assert idx[n-1]+6<i<=idx[n]+6
        pred,beta=fit(x[:n],y[:n],x[j])
        base,_=fit(x[:n,:-1],y[:n],x[j,:-1])
        rows['early' if days[i]<'2016' else 'late'].append(
            [(p-y[j])**2 for p in (y[:n].mean(),base,pred)]+[beta])
    results={k:score(a) for k,a in rows.items()}
    for r in results.values():
        r['passed']=r['vs_controls']>=.01 and r['vs_mean']>0 and r['median_beta']<0 and r['p']<=.025
    check()
    return dict(eligible=eligible,matched=len(indices),**results)


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'spy_credit_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
