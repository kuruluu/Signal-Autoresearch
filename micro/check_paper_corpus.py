"""Replay actual page packets in isolation with a deterministic model double."""
import json,sqlite3,tempfile
from pathlib import Path
import paper_inbox as m
import paper_reader as reader
import paper_report as report

def simulate(source,root):
    dst=m.connect(root)
    dst.execute("PRAGMA synchronous=OFF")
    papers=list(source.execute('select * from papers'))
    for row in papers:
        dst.execute('insert into papers values(?,?,?,?,?,?)',tuple(row))
    for row in source.execute("select * from work where kind='read' order by id"):
        reader.enqueue(dst,row['paper'],'read',0,json.loads(row['body']),row['priority'])
    dst.commit()
    sizes=[]
    def ask(key,prompt,fields,choices):
        sizes.append(len(prompt.encode()))
        assert sizes[-1]<=2300
        return {k:choices[k][0] if k in choices else 'Simulation only '+key for k in fields}
    while job:=dst.execute('select * from work where finished is null order by priority,id limit 1').fetchone():
        reader.step(dst,job,ask,lambda:False)
    checked=report.inspect(dst)
    assert len(papers)==len(checked) and all('brief' in x and x['packets']==x['read'] for x in checked)
    print('Model double only',len(checked),'briefs',len(sizes),'calls',max(sizes),'max prompt bytes')
    dst.close()

if __name__=='__main__':
    db=sqlite3.connect((m.ROOT/'reading.db').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    with tempfile.TemporaryDirectory() as d:
        simulate(db,Path(d))
