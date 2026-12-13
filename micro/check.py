"""Offline integration checks. All task mutations use a disposable database."""
import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import lab
import thermal
import extraction
import time
from unittest.mock import Mock

def check_temperature():
    with tempfile.TemporaryDirectory() as folder:
        guard = thermal.Guard(Path(folder))
        path = Path(folder)/"cpu.json"
        assert not guard.ready()
        for peak, margin, age in [(75,30,0),(55,15,0),(50,40,9)]:
            path.write_text(json.dumps(dict(timestamp=time.time()-age, hottest=peak, package=50, margin=margin)))
            server = Mock()
            server.poll.return_value = None
            guard.watch(server)
            assert guard.event.wait(2)
            guard.close()
            server.terminate.assert_called_once()
            assert guard.marker.exists()
        path.write_text(json.dumps(dict(timestamp=time.time(), hottest=55, package=50, margin=35)))
        with patch.object(Path,"read_bytes",side_effect=[PermissionError(),path.read_bytes()]):
            assert guard.sample() == ("cool",55,35)
        with patch.object(thermal.time,"monotonic",side_effect=[1,120,121]):
            assert not guard.ready()
            assert not guard.ready()
            assert guard.ready()
        print("Overheat, low thermal margin, missing/stale readings and cooldown passed")

def check_extraction(db):
    db.execute("delete from tasks")
    lab.enqueue("H0001.0",4,{"evidence":["study/ACCESS_AUDIT.txt"]})
    lab.enqueue("H0002.0",4,{"evidence":["study/RESULTS.json"]})
    lab.enqueue("H0003.0",5,{"evidence":["other/RESULTS.json"]})
    assert lab.next_task()["id"]=="H0002.0"
    db.execute("update tasks set tries=1 where id='H0002.0'")
    assert lab.next_task()["id"]=="H0001.0"
    db.execute("delete from tasks")
    # Preserve the inclusive 92% cutoff, including unequal lengths.
    assert extraction.similar("a"*23, "a"*27)
    assert not extraction.similar("a"*23, "a"*28)
    assert not extraction.similar("a"*23, "b"*23)
    def copycat(key,prompt,fields,choices=None):
        assert "Earlier note" not in prompt and "Unrelated signal" not in prompt
        return dict(sentence="1",stage="data audit",feature="Unrelated signal",headline="Two issuers matched")
    for i,text in enumerate(["Only two issuers matched.", "No release dates were covered."]):
        key = f"H{i}"
        packet = dict(cycle=i,excerpt=text)
        result = extraction.extract(db,copycat,key,packet)
        assert result["feature"]=="none" and result["finding"]==text
        assert bool(result["interpretation"]) == (i==0)
        assert (result["quality"]=="needs review") == (i==1)
        lab.enqueue(key,1,packet)
        db.execute("update tasks set status='done',result=? where id=?",(json.dumps(result),key))
    try:
        extraction.extract(db,copycat,key,packet)
    except ValueError as exc:
        assert "Repeated source" in str(exc)
    else:
        raise AssertionError("Duplicate evidence accepted")
    assert not extraction.supported("50 issuers matched","Only two issuers matched.")
    assert extraction.similar("Two issuers matched","Two issuers matched.")
    for row in db.execute("select record from history"):
        text = json.loads(row[0])["findings"]
        assert "".join(extraction.chunks(text))==text
    print("Duplicate rejection, cross-cycle isolation and source reconstruction passed")

def run():
    check_temperature()
    lab.selftest()
    source = lab.db
    target = sqlite3.connect(":memory:")
    target.row_factory = sqlite3.Row
    source.backup(target)
    lab.db = target
    # This suite exercises the legacy reference queue in isolation. The new
    # scheduler and its review follow-ups are exercised by verify_path.py.
    target.execute("drop table if exists stages")
    check_extraction(target)
    with target:
        target.execute("delete from tasks")
        lab.enqueue("interrupted",1,{})
    lab.guard.event.set()
    try:
        lab.step(lambda row: (_ for _ in ()).throw(ConnectionResetError()))
    except ConnectionResetError:
        assert tuple(target.execute("select status,tries,error from tasks").fetchone()) == ("queued",0,"cooldown")
    finally:
        lab.guard.event.clear()
    with tempfile.TemporaryDirectory() as folder:
        lab.STATE = Path(folder)
        with target:
            target.execute("delete from tasks")
            target.execute("delete from reviews")
            lab.register()
            lab.register()
        assert target.execute("select count(*) from tasks where id like 'S1.%'").fetchone()[0]==36
        rng = np.random.default_rng(702)
        features = {k:rng.normal(size=1200) for k in lab.engine.RULES}
        y = .002*features["momentum"]+.002*features["reversal"]+rng.normal(0,.01,1200)
        def fake(key,prompt,fields):
            return {f:"test" for f in fields}
        with patch.object(lab.engine,"data",return_value=(features,y)),patch.object(lab,"ask",fake):
            for _ in range(36):
                assert lab.step()
                lab.review()
            assert target.execute("select count(*) from reviews").fetchone()[0]==12
            key = "S1.momentum+reversal"
            result = json.loads(target.execute("select result from tasks where id=?",(key,)).fetchone()[0])
            assert min(result["metrics"]["gain_over_each"].values())>0
            lab.report()
            assert key in (lab.STATE/"SIGNAL_INTERACTIONS.txt").read_text()
        with patch.object(lab,"local",return_value={"usage":{"completion_tokens":10},
                "choices":[{"message":{"content":"{}"}}]}):
            try:
                lab.ask("bad","extract",["feature"])
            except ValueError:
                pass
            else:
                raise AssertionError("Missing field accepted")
    print("36 synthetic experiments, 12 review gates, registration deduplication and schema rejection passed")

if __name__=="__main__":
    run()
