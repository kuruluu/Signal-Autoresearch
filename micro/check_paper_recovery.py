"""Read-only source. Exercise interruption semantics in disposable SQLite memory."""
import sqlite3,json
from verify_live_paper import ro,ROOT,progress,verify
import paper_reader

def test():
    live=verify()
    baseline=dict(live,next_job=dict(id=591),status=dict(mode='run'))
    assert progress(baseline,baseline)=='waiting'
    assert progress(baseline,dict(baseline,live_calls=baseline['live_calls']+1))=='new verified result'
    assert progress(baseline,dict(baseline,failed=baseline['failed']+1))=='new failure'
    source=ro(ROOT/'reading.db')
    mem=sqlite3.connect(':memory:')
    mem.row_factory=sqlite3.Row
    source.backup(mem)
    source.close()
    # Recreate the interrupted pair even after the real worker advances.
    with mem:
        mem.execute('delete from audit')
        mem.execute('update work set finished=1 where finished is null')
        mem.execute('update work set finished=null,result=null,tries=0,error=null where id in (591,592)')
    def next_job():
        return mem.execute("select * from work where finished is null order by priority,id limit 1").fetchone()
    row=next_job()
    assert row['kind']=='read' and row['id']==591
    def mock(key,prompt,fields,choices):
        assert key=='PDF.'+str(row['id'])
        return dict(line='1',type='other',finding='synthetic recovery control')
    before=mem.total_changes
    try:
        paper_reader.step(mem,row,mock,lambda:True)
    except InterruptedError:
        pass
    else:
        raise AssertionError('interruption ignored')
    assert mem.total_changes==before and dict(next_job())==dict(row)
    paper_reader.step(mem,row,mock,lambda:False)
    saved=mem.execute('select result,tries from work where id=?',(row['id'],)).fetchone()
    assert saved['tries']==row['tries'] and json.loads(saved['result'])['promotion'] is False
    assert next_job()['id']!=row['id']
    print('memory only',row['id'],next_job()['id'],'verified live results',baseline['live_calls'])
    mem.close()

if __name__=='__main__':
    test()
