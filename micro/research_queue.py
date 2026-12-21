"""Serial supervisor for a deliberately idle research window. Never changes worker mode."""
from contextlib import contextmanager
from pathlib import Path
import json,msvcrt,os,sqlite3,subprocess,sys,time
import thermal
import hashlib
from publish_result import publish

ROOT=Path(__file__).resolve().parent
STATE=ROOT/'state'
JOBS=(
    ('exact_replay','--replay','exact_replay_result.json'),
    ('check_lagged_links','--historical','lagged_links_result.json'),
    ('framing_transfer','--historical','framing_transfer_result.json'),
    ('etf_omission','--historical','etf_omission_result.json'),
    ('dollar_transfer_02','--historical','dollar_transfer_02_result.json'),
)

@contextmanager
def exclusive(path):
    with path.open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        yield

def idle(db):
    settings=dict(db.execute("select name,value from settings where name in ('mode','activity')"))
    return settings=={'mode':'pause','activity':'paused'}

def supervise(proc,guard,available):
    try:
        guard.watch(proc)
        while proc.poll() is None:
            if not available():
                raise RuntimeError('idle slot withdrawn')
            time.sleep(.2)
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait()
        guard.close()
    if guard.event.is_set() or proc.returncode or not available():
        raise RuntimeError(guard.reason or 'job stopped or worker resumed')

def fingerprint(root):
    files=sorted([*root.glob('*.py'),*root.glob('*.md')])
    h=hashlib.sha256()
    for p in files:
        h.update(p.name.encode()+b'\0'+hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).digest())
    return h.hexdigest()

def receipt(result,code,folder,commit=False):
    path=folder/(result.name+'.'+code+'.receipt')
    if not commit and not path.exists():
        return False
    raw=result.read_bytes().replace(b'\r\n',b'\n')
    if json.loads(raw)['promotion'] is not False:
        raise ValueError('unexpected admission')
    value=dict(code=code,output=hashlib.sha256(raw).hexdigest())
    if commit:
        publish(path,value)
    if json.loads(path.read_bytes())!=value:
        raise ValueError('completed artifact changed')
    return True

def run():
    db=sqlite3.connect((STATE/'lab.db').as_uri()+'?mode=ro',uri=True,timeout=.3)
    guard=thermal.Guard(STATE)
    print('worker idle',idle(db),'sensor',guard.sample()[0],'cooldown',guard.marker.exists(),flush=True)
    if not idle(db) or guard.marker.exists() or guard.sample()[0]!='cool':
        raise RuntimeError('requires acknowledged idle window and recovered temperature guard')
    with exclusive(STATE/'research_queue.lock'):
        # Leave cooldown marker handling to the worker. Require 30 continuous cool seconds.
        since=time.monotonic()
        while time.monotonic()-since<30:
            if not idle(db) or guard.marker.exists() or guard.sample()[0]!='cool':
                raise RuntimeError('idle or cool state lost')
            time.sleep(1)
        for script,arg,result in JOBS:
            code=fingerprint(ROOT)
            if receipt(ROOT/result,code,STATE):
                print(script,'prior successful execution verified')
                continue
            if not idle(db) or guard.marker.exists() or guard.sample()[0]!='cool':
                raise RuntimeError('waiting for cool idle window')
            print(script,flush=True)
            env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
            child=subprocess.Popen([sys.executable,str(ROOT/(script+'.py')),arg],cwd=ROOT.parent,env=env)
            supervise(child,guard,lambda:idle(db) and not guard.marker.exists())
            if fingerprint(ROOT)!=code:
                raise RuntimeError('research code changed during execution')
            receipt(ROOT/result,code,STATE,True)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    run()
