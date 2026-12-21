"""Verify live one-slot results and full chain against guarded usage logs."""
import json,sqlite3,time,sys
from paper_inbox import ROOT
from paper_report import inspect

def ro(file):
    db=sqlite3.connect(file.resolve().as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    return db

def verify():
    db=ro(ROOT/'reading.db')
    lab=ro(ROOT.parent/'lab.db')
    db.execute('BEGIN')
    completed=list(db.execute('select job,paper,covered,expected,status from receipts order by job'))
    jobs=list(db.execute('select id,kind,paper,result from work where result is not null'))
    real={x[0] for x in lab.execute("select task from calls where task like 'PDF.%' and success=1")}
    assert all('PDF.'+str(r['id']) in real for r in jobs)
    assert all(row['status'] in ('chain checked','review') and row['expected']==row['covered'] for row in completed)
    if completed:
        audited=inspect(db,True)
        for row in completed:
            result=next(x for x in audited if x['sha256']==row['paper'])
            assert result['read']==result['packets']==row['covered'] and 'brief' in result
            if row['status']=='review':
                assert any(issue=='review duplicate' for _,issue in result['issues'])
                assert not db.execute("select 1 from work where paper=? and error is not null and error!='review duplicate'",(row['paper'],)).fetchone()
    pending=db.execute("select id,kind,tries from work where finished is null order by priority,id limit 1").fetchone()
    summary=dict(checked_at=time.time(),live_calls=len(jobs),receipts=[dict(v) for v in completed],
        next_job=dict(pending) if pending else None,
        failed=db.execute('select count(*) from work where finished is not null and result is null').fetchone()[0],
        status=dict(lab.execute("select name,value from settings where name in ('mode','activity','pid')")))
    db.close()
    lab.close()
    return summary

def progress(before,after):
    if after['live_calls']>before['live_calls']:
        return 'new verified result'
    if after['failed']>before['failed']:
        return 'new failure'
    if after['status']['mode']!='run':
        return 'worker not in run mode'
    if not after['next_job']:
        return 'queue empty'
    return 'waiting'

if __name__=='__main__':
    fresh='--wait-progress' in sys.argv
    deadline=time.monotonic()+(7200 if fresh or '--wait' in sys.argv else 0)
    initial=None
    while True:
        state=verify()
        if initial is None:
            initial=state
        if fresh:
            state['progress']=progress(initial,state)
            if state['progress']=='waiting' and time.monotonic()>=deadline:
                state['progress']='timeout'
        (ROOT/'live_check.json').write_text(json.dumps(state,indent=2))
        done=state['progress']!='waiting' if fresh else (
            state['receipts'] or state['failed'] or state['status']['mode']!='run' or time.monotonic()>=deadline)
        if done:
            print(state,flush=True)
            break
        time.sleep(30)
