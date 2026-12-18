"""Read-only gate attribution for the frozen first 16 discovery2 trials."""
import hashlib
import json
import sqlite3
from pathlib import Path
from statistics import median

def gates(s):
    return dict(positive=s['gain']>0, magnitude=s['gain']>=.01,
                positive_full=min(s['halves'][0])>0, positive_delta=min(s['halves'][1])>0,
                stable=min(sum(s['halves'],[]))>0, direction=s['slope']>0,
                adjusted=s['adjusted_p']<=.05, passed=s['passed'])

def audit():
    db=sqlite3.connect((Path(__file__).resolve().parent/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    records=[]
    for i in range(1,17):
        def read(step):
            key=f'N.discovery2.{i:03d}.'+step
            return json.loads(db.execute("select result from tasks where id=? and status='done'",(key,)).fetchone()[0])
        v=read('verify')
        s=read('score')['scores']
        assert v['verified'] and v['gains']==[round(s[k]['gain'],6) for k in ('sector','style')]
        for m in s.values():
            g=gates(m)
            assert g.pop('passed')==all(g.values())
        records.append((v['pair'],s))
    assert len({tuple(pair) for pair,s in records})==16
    out={'sha256':hashlib.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()}
    for keys in [('sector',),('style',),('sector','style')]:
        rows=[{k:all(gates(s[p])[k] for p in keys) for k in gates(s[keys[0]])} for _,s in records]
        gains=[min(s[p]['gain'] for p in keys) for _,s in records]
        out['+'.join(keys)]=dict(independent_counts={k:sum(r[k] for r in rows) for k in rows[0]},
            before_adjusted_test=sum(r['magnitude'] and r['stable'] and r['direction'] for r in rows),
            median_min_gain=median(gains),best_min_gain=max(gains))
        if len(keys)==1:
            halves=[s[keys[0]]['halves'] for _,s in records]
            out[keys[0]]['baseline_per_half']=[]
            for j in range(2):
                base=[full[j]-change[j] for full,change in halves]
                out[keys[0]]['baseline_per_half'].append(dict(positive=sum(x>0 for x in base),median=median(base)))
    return out

if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
