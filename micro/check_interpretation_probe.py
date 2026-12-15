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
