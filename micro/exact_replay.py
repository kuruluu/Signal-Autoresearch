"""Read-only replay of the frozen discovery2 cohort. Default is metadata only."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import hashlib
import json
import sqlite3
import sys
import numpy as np
import auto_discovery as a
import translation as tr
import exact_midrank as em

PIN='8738bb74f7d8216ce56b8ae10507c72b575de21a68d6bfa2fed9f8c92f6f2bba'

def cohort():
    db=sqlite3.connect((tr.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    rows=db.execute("select id,result from tasks where id glob 'N.discovery2.*.propose' and status='done' order by id")
    regs=[(k,json.loads(v)) for k,v in rows if json.loads(v)['status']=='registered']
    assert len(regs)==33 and hashlib.sha256(json.dumps(regs,sort_keys=True).encode()).hexdigest()==PIN
    for key,r in regs:
        assert r['formula']==a.tree(r['anchor'],r['partner'])
        for step in ('score','verify'):
            packet,result=map(json.loads,db.execute("select packet,result from tasks where id=? and status='done'",(key[:-7]+step,)).fetchone())
            assert packet['registration']==r
            if step=='score':
                scores=result['scores']
            else:
                assert result['verified'] and packet['scores']==scores
                assert result['gains']==[round(scores[g]['gain'],6) for g in a.PANELS]
        yield key,r,scores

def corrected(data,t,r):
    _,days,o,c,_,fields,_,_=data
    assert days[-1]<'2024' and len(t)==248 and np.all(np.diff(t)==5)
    clock=np.broadcast_to(np.arange(len(c))[:,None],c.shape)
    def atom(k):
        raw,known,w=a.f.compute(["rank",a.ATOMS[k]],fields,dict.fromkeys(fields,clock))
        assert w<=min(t) and (known[t]<=clock[t]).all()
        if k=='serial':
            day=a.f.compute(a.DAY,fields,dict.fromkeys(fields,clock))[0]
            value=em.serial(day,t)
            original=a.f.compute(a.ATOMS[k],fields,dict.fromkeys(fields,clock))[0]
            np.testing.assert_allclose(value/(21*(2*c.shape[1])**2),original[t],rtol=0,atol=1e-12)
            return value
        return raw[t]
    x,y=map(atom,(r['anchor'],r['partner']))
    base=np.array([a.dp.features(o,c,fields['volume'],i)[:7] for i in t])
    cols=[]
    for raw in [*base.transpose(1,0,2),x,y]:
        z=em.units(raw)
        if not any(np.array_equal(z,s*v) for v in cols for s in (1,-1)):
            cols.append(z)
    z=em.interaction(x,y,r['sign'])
    if any(np.array_equal(z,s*v) for v in cols for s in (1,-1)):
        return None
    design=np.stack(cols+[z],axis=2)/(2*c.shape[1])
    return design/np.maximum(design.std(1,keepdims=True),1e-9)

def score(z,t,y,check):
    check()
    pred,s=a.forecast(z,y,t,False)
    alt,b=a.forecast(z,y,t,True)
    np.testing.assert_allclose(pred,alt,atol=1e-10,rtol=1e-9)
    np.testing.assert_allclose(s,b,atol=1e-10,rtol=1e-9)
    target=em.units(y[78:])
    def corr(p):
        u=em.units(p)
        return (u*target).sum(1)/(np.linalg.norm(u,axis=1)*np.linalg.norm(target,axis=1))
    base,full=map(corr,pred)
    for v,w in zip((base,full),alt):
        np.testing.assert_allclose(v,corr(w),atol=1e-12)
    delta=full-base
    assert np.isfinite(delta).all()
    n=len(delta)
    rng=np.random.default_rng(819)
    hits=0
    for i in range(40):
        if i%10==0:
            check()
        starts=rng.integers(n,size=(500,(n+7)//8,1))
        ix=((starts+np.arange(8))%n).reshape(500,-1)[:,:n]
        hits+=int((delta[ix].mean(1)>=2*delta.mean()-1e-12).sum())
    p=min(1.,264*(hits+1)/20001)
    halves=[[float(h.mean()) for h in np.array_split(v,2)] for v in (full,delta)]
    return dict(n=n,gain=float(delta.mean()),ic=float(full.mean()),halves=halves,slope=s,
                adjusted_p=p,passed=bool(delta.mean()>=.01 and min(sum(halves,[]))>0 and s>0 and p<=.05))

def replay(rows):
    check=tr.idle_check()
    check()
    panels={}
    archive={}
    for group in a.PANELS:
        check()
        data,t,y=panels[group]=a.dp.inputs(group)
        for key,r,scores in rows:
            check()
            old=archive[group,key]=a.design(data,t,r,False)
            actual=score(old,t,y,check)
            assert actual.keys()==scores[group].keys()
            for k,v in actual.items():
                np.testing.assert_allclose(v,scores[group][k],atol=1e-10,rtol=1e-9)
    out={}
    for group,(data,t,y) in panels.items():
        records=out[group]={}
        for key,r,scores in rows:
            check()
            old=archive[group,key]
            new=corrected(data,t,r)
            if new is None:
                records[key]=dict(collapsed=True)
                continue
            changes=len(t) if old.shape!=new.shape else int((abs(old-new)>1e-12).any((1,2)).sum())
            before=scores[group]
            after=score(new,t,y,check)
            records[key]=dict(before=before,after=after,changed_rows=changes,
                gain_flip=bool(np.sign(before['gain'])!=np.sign(after['gain'])),
                slope_flip=bool(np.sign(before['slope'])!=np.sign(after['slope'])),
                half_failures=[sum(h<=0 for h in sum(v['halves'],[])) for v in (before,after)],
                gate_change=before['passed']!=after['passed'])
    check()
    return dict(pin=PIN,panels=out,promotion=False)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    rows=list(cohort())
    print(len(rows),'verified registrations')
    if sys.argv[1:]==['--replay']:
        result=replay(rows)
        dest=tr.HERE/'exact_replay_result.json'
        if dest.exists():
            assert json.loads(dest.read_text())==result
        else:
            dest.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
