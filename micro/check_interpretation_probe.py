"""Offline integration and answer substitution controls."""
import sqlite3
import json
import pathway
import interpretation_probe as probe

db=sqlite3.connect(':memory:')
db.executescript('create table stages(id primary key,parent,stage,added,source);create table tasks(id primary key,priority,packet);')
for _ in range(2):
    probe.register(db,pathway.add)
rows=db.execute('select id,packet from tasks').fetchall()
assert len(rows)==6
for key,raw in rows:
    p=json.loads(raw)
    for decision in ('yes','no'):
        def ask(k,prompt,fields,choices):
            assert k==key and prompt==p['prompt'] and len(prompt)<300
            return dict(decision=decision,reason='fixture')
        r=pathway.run(db,key,p,ask)
        assert r['correct']==(decision==('yes' if key.endswith('.synthetic') else 'no'))
        assert not r['promotion']
        pathway.record(db,key,p,r)
    try:
        pathway.run(db,key,dict(p,sha='bad'),ask)
    except ValueError:
        continue
    raise AssertionError('source substitution')
print('Six cases, two answer paths each, idempotence and source substitution passed.')

import audit_interpretation as audit
db.executescript("alter table tasks add column status default 'done'; alter table tasks add column result;")
for key,raw in rows:
    p=json.loads(raw)
    a,b,answer=audit.question(p['prompt'])
    op='>' if a>b else '<'
    def compare(*args):
        return dict(decision=answer,reason=f'{a} {op} {b}')
    output=probe.execute(key,p,compare)
    db.execute('update tasks set result=? where id=?',(json.dumps(output),key))
results=audit.audit(db)
assert all(r['correct'] and r['comparison']=='true_comparison' for r in results.values())
assert audit.explanation(f'{b} {op} {a}',a,b)=='false_comparison'
assert audit.explanation(f'{a} > 99',a,b)=='different_numbers'
assert audit.explanation(f'{a} {op} {b} but incorrect',a,b)=='read_manually'
output['correct']=False
db.execute('update tasks set result=? where id=?',(json.dumps(output),key))
assert audit.audit(db)[p['name']]['state']=='record_conflict'
db.execute("update tasks set packet='{}' where id=?",(key,))
assert audit.audit(db)[p['name']]['state']=='packet_conflict'
print('Independent numeric decisions, explanation checks and record substitution controls passed.')
