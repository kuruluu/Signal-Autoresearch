"""Check schedule sensitivity of the fixed historical contribution list."""
import json
import sqlite3
import numpy as np
import auto_discovery as a
import translation as tr

def run():
    check=tr.idle_check()
    check()
    db=sqlite3.connect((tr.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    rows=json.loads((tr.HERE/'feature_contribution_023.json').read_text())
    chosen=[r for r in rows if r['track']]
    assert [(r['trial'][-3:],r['panel']) for r in chosen]==[
        ('004','style'),('010','style'),('016','sector'),('018','style')]
    out={}
    for panel in a.PANELS:
        data,t0,y0=a.dp.inputs(panel)
        _,days,o,_,events,_,div,_=data
        assert days[-1]<'2024' and t0[-1]+10<len(days)
        for offset in range(5):
            t=t0+offset
            y=tr.panel.labels(o,div,t,5)
            if offset==0:
                np.testing.assert_allclose(y,y0,atol=1e-12)
            cash=np.zeros_like(y)
            for i,d in enumerate(t):
                for day in days[d+2:d+7]:
                    for j,_,amount in events.get(day,()):
                        cash[i,j]+=amount
            np.testing.assert_allclose(y,(o[t+6]-o[t+1]+cash)/o[t+1],atol=1e-12)
            for r in chosen:
                if r['panel']!=panel:
                    continue
                check()
                name=r['trial']
                reg=json.loads(db.execute("select result from tasks where id=?",(name+'.propose',)).fetchone()[0])
                assert reg['formula_hash']==r['formula_hash'] and reg['sign']==r['sign']
                z=a.design(data,t,reg,False)
                p,b=a.forecast(z,y,t,False)
                q,c=a.forecast(z,y,t,True)
                np.testing.assert_allclose(p,q,atol=1e-12)
                np.testing.assert_allclose(b,c,atol=1e-12)
                altered=y.copy()
                altered[77:]+=np.arange(9)
                np.testing.assert_array_equal(a.forecast(z,altered,t,False)[0][:,:26],p[:,:26])
                base,full=[tr.panel.corr(x,y[78:]) for x in p]
                gain=full-base
                halves=[float(h.mean()) for h in np.split(gain,2)]
                if offset==0:
                    np.testing.assert_allclose([gain.mean(),b,*halves],
                        [r['gain'],r['signed_slope'],r['first_gain'],r['second_gain']],atol=1e-11)
                item=out.setdefault(name,dict(panel=panel,phases=[],promotion=False))
                item['phases'].append(dict(offset=offset,first=days[t[78]],last=days[t[-1]],
                    gain=float(gain.mean()),halves=halves,slope=b,full=float(full.mean())))
    for name,item in out.items():
        alt=item['phases'][1:]
        assert len(alt)==4
        h=np.mean([v['halves'] for v in alt],axis=0).tolist()
        item['alternate_halves']=h
        item['timing_flag']=bool(min(h)>0 and all(min(v['gain'],v['slope'])>0 for v in alt))
        print(name,[round(v['gain'],5) for v in item['phases']],h,item['timing_flag'])
    check()
    path=tr.HERE/'feature_phase_result.json'
    if path.exists():
        assert json.loads(path.read_text())==out
    else:
        with path.open('x') as f:
            json.dump(out,f,indent=2,allow_nan=False)
            f.write('\n')

if __name__=='__main__':
    run()
