"""Separate incremental diagnostics from original worker decisions."""
import json
import sqlite3
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
VIEW='discovery2_contribution_v1'
SQL=f"""CREATE VIEW {VIEW} AS
WITH joined AS (
 SELECT substr(v.id,1,length(v.id)-7) trial,
 p.result ->> 'anchor' anchor,p.result ->> 'partner' partner,
 p.result ->> 'sign' sign,p.result ->> 'formula_hash' formula_hash,
 v.result ->> 'status' original_status,
 j.key panel,j.value m,
 CASE j.key WHEN 'sector' THEN v.result ->> '$.gains[0]'
 ELSE v.result ->> '$.gains[1]' END verified_gain
 FROM tasks v
 JOIN tasks p ON p.id=substr(v.id,1,length(v.id)-6)||'propose'
 JOIN tasks s ON s.id=substr(v.id,1,length(v.id)-6)||'score'
 JOIN json_each(s.result,'$.scores') j
 WHERE v.id GLOB 'N.discovery2.[0-9][0-9][0-9].verify'
 AND v.status='done' AND p.status='done' AND s.status='done'
 AND v.result ->> 'verified'=1 AND p.result ->> 'status'='registered'
 AND s.result ->> 'status'='tested' AND j.key IN ('sector','style')
 AND p.result ->> 'anchor'=v.result ->> '$.pair[0]'
 AND p.result ->> 'partner'=v.result ->> '$.pair[1]'
), metrics AS (
 SELECT trial,anchor,partner,sign,formula_hash,panel,original_status,
 m ->> 'gain' gain,m ->> 'slope' signed_slope,
 m ->> '$.halves[1][0]' first_gain,m ->> '$.halves[1][1]' second_gain,
 min(m ->> '$.halves[0][0]',m ->> '$.halves[0][1]')>0 full_stable,
 m ->> 'adjusted_p' adjusted_p,m ->> 'passed' original_panel_pass
 FROM joined WHERE abs((m ->> 'gain')-verified_gain)<=0.000000500001
)
SELECT *,gain>=0.01 magnitude,
 first_gain>0 AND second_gain>0 AND signed_slope>0 AS track
FROM metrics"""

def install(db):
    with db:
        db.execute('BEGIN IMMEDIATE')
        existing=db.execute("SELECT sql FROM sqlite_master WHERE name=?",(VIEW,)).fetchone()
        if existing is None:
            db.execute(SQL)
        elif existing[0]!=SQL:
            raise ValueError('view definition changed')
        audit(db)

def audit(db):
    db.row_factory=sqlite3.Row
    rows=[dict(x) for x in db.execute(f'SELECT * FROM {VIEW} ORDER BY trial,panel')]
    expected={}
    for key,raw in db.execute("select id,result from tasks where id glob 'N.discovery2.*.verify' and status='done'"):
        v=json.loads(raw)
        if not v.get('verified'):
            continue
        root=key.rsplit('.',1)[0]
        s=json.loads(db.execute("select result from tasks where id=?",(root+'.score',)).fetchone()[0])
        for panel,m in s['scores'].items():
            expected[root,panel]=(m['gain'],int(min(m['halves'][1])>0 and m['slope']>0),
                                  int(min(m['halves'][0])>0),int(m['passed']))
    assert len(rows)==len(expected)
    for r in rows:
        assert expected.pop((r['trial'],r['panel']))==(r['gain'],r['track'],r['full_stable'],r['original_panel_pass'])
    assert not expected
    return rows

def fixture():
    db=sqlite3.connect(':memory:')
    db.execute('create table tasks(id text primary key,status text,result text)')
    install(db)
    base=dict(halves=[[-.02,.03],[.004,.006]],gain=.005,slope=.001,passed=False)
    for step,obj in [('propose',dict(status='registered',anchor='x',partner='z')),
                     ('score',dict(status='tested',scores=dict(sector=base,style=dict(base,slope=-1)))),
                     ('verify',dict(verified=True,pair=['x','z'],gains=[.005,.005]))]:
        assert not audit(db)
        db.execute('insert into tasks values(?,?,?)',('N.discovery2.001.'+step,'done',json.dumps(obj)))
    assert [(r['track'],r['full_stable'],r['magnitude']) for r in audit(db)]==[(1,0,0),(0,0,0)]

if __name__=='__main__':
    fixture()
    write=sys.argv[1:]==['--install']
    db=sqlite3.connect((ROOT/'state/lab.db').as_uri()+('?mode=rw' if write else '?mode=ro'),uri=True)
    if write:
        install(db)
    db.execute('BEGIN')
    rows=audit(db)
    print(len(rows),'panel results')
    for r in rows:
        if r['track']:
            print(r['trial'],r['anchor'],r['partner'],r['panel'],r['gain'],r['adjusted_p'])
    if write:
        snapshot=[r for r in rows if r['trial']<='N.discovery2.023']
        assert len(snapshot)==46
        path=ROOT/'feature_contribution_023.json'
        if path.exists():
            assert json.loads(path.read_text())==snapshot
        else:
            with path.open('x') as f:
                json.dump(snapshot,f,indent=2)
                f.write('\n')
