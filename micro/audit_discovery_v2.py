"""Read-only audit of the bounded local worker acceptance run."""
import sqlite3
import json
from pathlib import Path
import discovery_v2 as d

HERE=Path(__file__).resolve().parent


def report(db):
    legacy=db.execute("select packet,result from tasks where id glob 'N.discovery1.*.propose' and status='done'").fetchall()
    declines=[]
    pairs=set()
    for p,r in legacy:
        p,r=json.loads(p),json.loads(r)
        if r['status']=='declined':
            declines.append(p['anchor'])
            for b in p['menu']:
                pairs.add(frozenset([p['anchor'],b]))
    results=[]
    seen=set()
    for key,raw,answer,finished in db.execute("select id,packet,result,finished from tasks where id glob 'N.discovery2.*.propose' and status='done' order by rowid"):
        p,r=json.loads(raw),json.loads(answer)
        calls=db.execute("select count(*) from calls where task=? and success=1",(key,)).fetchone()[0]
        assert calls>=2 and p['pin']==d.version()
        assert r['partner']==p['menu'][int(r['selection']['choice'])-1]
        item=dict(id=key,decision=r['status'],model_calls=calls)
        results.append(item)
        if r['status']!='registered':
            continue
        assert r['formula']==d.v1.tree(r['anchor'],r['partner'])
        assert r['formula_hash'] not in seen
        seen.add(r['formula_hash'])
        item.update(hypothesis=r['hypothesis'],channel=r['advice']['channel'],confound=r['advice']['confound'],
                    formula_hash=r['formula_hash'],data_digest=r['data_digest'])
        previous=key
        for step in ('score','verify'):
            trial=key.rsplit('.',1)[0]+'.'+step
            # stages.added inherits parent priority. arrivals.actual preserves insertion time.
            packet,out,added,end,parent=db.execute("select packet,result,actual,finished,parent from tasks join stages using(id) join arrivals using(id) where id=? and status='done'",(trial,)).fetchone()
            started=db.execute("select min(at) from usage_log where task=? and succeeded=1",(trial,)).fetchone()[0]
            assert finished<=added<=started<=end and parent==previous and json.loads(packet)['registration']==r
            outcome=json.loads(out)
            assert outcome['promotion'] is False
            if step=='score':
                item['scores']=outcome['scores']
                assert set(item['scores'])==set(d.v1.PANELS)
                assert all(v['n']==170 for v in item['scores'].values())
            else:
                assert outcome['verified'] and json.loads(packet)['scores']==item['scores']
                item['verified']=True
                item['disposition']=outcome['status']
            previous,finished=trial,end
    assert len(seen)>=2
    return dict(legacy=dict(declines=len(declines),unscored_pairs=len(pairs)),results=results)


if __name__=='__main__':
    db=sqlite3.connect((HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    print(json.dumps(report(db),indent=2,allow_nan=False))
