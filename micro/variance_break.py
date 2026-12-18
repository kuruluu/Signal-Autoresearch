"""Standalone wave 06 transfer using pinned wave 01 baselines."""
import json
import numpy as np
import source_test as st
import translation as tr

def shift(r,alt=False):
    x=np.abs(r)
    assert len(x)==63 and np.isfinite(x).all()
    k=np.arange(10,54)
    if alt:
        loss=[np.var(x[:j])*j+np.var(x[j:])*(63-j) for j in k]
    else:
        s=np.cumsum(x)
        loss=x@x-s[k-1]**2/k-(s[-1]-s[k-1])**2/(63-k)
    j=k[np.flatnonzero(loss<=np.min(loss)+1e-15)[0]]
    return np.log(max(x[j:].mean(),1e-8)/max(x[:j].mean(),1e-8))

def run():
    check=tr.idle_check()
    check()
    for alt in (False,True):
        x=np.r_[np.ones(30),np.full(33,3.)]
        np.testing.assert_allclose([shift(a,alt) for a in (x,x[::-1],np.ones(63))],
                                   [np.log(3),-np.log(3),0],atol=1e-12)
    dates,o,d=st.sv.audit.sr.mh.inputs()
    assert max(dates)<'2024'
    r=np.r_[0,(np.diff(o)+np.asarray(d)[1:])/o[:-1]]
    results={}
    for delay in (0,1):
        for alt in (False,True):
            check()
            days,a,missing=st.inputs('har',delay,alt)
            assert days==dates
            values=[]
            for j,i in enumerate(a[:,0].astype(int)):
                if j%100==0:
                    check()
                assert i>=63
                values.append(shift(r[i-62:i+1],alt))
            predictions=list(st.predict(np.column_stack([a,values]),delay,alt,check))
            if alt:
                np.testing.assert_allclose(values,original,atol=1e-11)
                np.testing.assert_allclose([v for _,v in predictions],[v for _,v in saved],atol=1e-8)
                assert [i for i,_ in predictions]==[i for i,_ in saved]
                continue
            original,saved=values,predictions
            for era in ('early','late'):
                rows=[(days[i],[v[0],v[1],0,v[2]]) for i,v in predictions
                      if (days[i+6+delay]<'2016' if era=='early' else days[i]>='2016')]
                s=st.sv.summary(rows)
                if delay:
                    results[era]['delayed']=s['gain']
                else:
                    results[era]={k:v for k,v in s.items() if k not in ('passes','qlike')}
                    results[era]['missing']=missing
    for s in results.values():
        s['passed']=bool(s['n']>=300 and s['gain']>=.01 and s['adjusted_p']<=.05 and
            min(*s['halves'],s['worst'],s['omit_five'],s['slope'],s['delayed'])>0)
    check()
    print(results)
    dest=tr.HERE/'variance_break_result.json'
    if dest.exists():
        assert json.loads(dest.read_text())==results
    else:
        with dest.open('x') as f:
            json.dump(results,f,indent=2,allow_nan=False)
            f.write('\n')

if __name__=='__main__':
    run()
