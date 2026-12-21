"""Run only toy child processes and disposable telemetry, outside worker state."""
from tempfile import TemporaryDirectory
import research_queue as q

def test(folder):
    result=folder/'synthetic.json'
    code=q.fingerprint(folder)
    (folder/'interrupted.partial').write_text('{')
    assert not q.receipt(result,code,folder)
    q.publish(result,dict(promotion=False))
    assert not q.receipt(result,code,folder)
    q.receipt(result,code,folder,True)
    assert q.receipt(result,code,folder)
    (folder/'change.py').write_text('# changed')
    assert not q.receipt(result,q.fingerprint(folder),folder)
    try:
        q.publish(result,dict(promotion=False,changed=True))
    except ValueError:
        pass
    else:
        raise AssertionError('archive overwritten')
    assert q.receipt(result,code,folder)
    result.write_text('{"promotion":false,"changed":1}')
    try:
        q.receipt(result,code,folder)
    except ValueError:
        pass
    else:
        raise AssertionError('modified output accepted')
    lock=folder/'slot.lock'
    with q.exclusive(lock):
        try:
            with q.exclusive(lock):
                raise AssertionError('duplicate lock')
        except PermissionError:
            pass
    db=q.sqlite3.connect(':memory:')
    db.execute('create table settings(name,value)')
    db.executemany('insert into settings values(?,?)',[('mode','pause'),('activity','paused')])
    assert q.idle(db)
    db.execute("update settings set value='run' where name='mode'")
    assert not q.idle(db)
    for case in ('cool','withdrawn','hot','missing','stale'):
        root=folder/case
        root.mkdir()
        guard=q.thermal.Guard(root)
        if case!='missing':
            (root/'cpu.json').write_text(q.json.dumps(dict(timestamp=q.time.time()-(30 if case=='stale' else 0),
                package=80 if case=='hot' else 45,hottest=48,margin=40)))
        child=q.subprocess.Popen([q.sys.executable,'-c','import time;time.sleep('+('.3' if case=='cool' else '5')+')'])
        try:
            q.supervise(child,guard,lambda:case!='withdrawn')
        except RuntimeError:
            assert case!='cool'
        else:
            assert case=='cool'
        assert child.poll() is not None
        assert guard.marker.exists()==(case in ('missing','hot','stale'))
    print('exclusive slot, pause acknowledgement and five child lifecycles verified')

if __name__=='__main__':
    with TemporaryDirectory() as folder:
        test(q.Path(folder))
