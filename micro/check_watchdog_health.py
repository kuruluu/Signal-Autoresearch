"""Verify health reporting without real worker launches or sensor writes."""
import sqlite3,tempfile,time,json
from pathlib import Path
from unittest.mock import patch
import watchdog as w

def run(state):
    db=sqlite3.connect(state/'lab.db')
    db.executescript("""
        CREATE TABLE settings(name TEXT, value TEXT);
        INSERT INTO settings VALUES ('mode','run'),('activity','waiting');
        CREATE TABLE calls(at REAL,success INTEGER);
        INSERT INTO calls VALUES (10,1),(20,0);
    """)
    db.commit()
    marker=state/'cooldown'
    marker.write_text('hot')
    with patch.object(w,'STATE',state),patch.object(w,'alive',return_value=True),patch.object(w.subprocess,'Popen') as launch:
        assert 'sensor recovery required' in w.check()
        for age,peak,expected in [(0,50,'cool'),(0,76,'hot'),(20,50,'sensor unavailable')]:
            (state/'cpu.json').write_text(json.dumps(dict(timestamp=time.time()-age,package=peak,hottest=48,margin=30)))
            msg=w.check()
            assert 'telemetry='+expected in msg and 'call_id=1 ' in msg
            assert 'cooldown=True' in msg and marker.read_text()=='hot'
        db.execute("update settings set value='pause' where name='mode'")
        db.commit()
        assert w.check()=='Skipped: pause'
        launch.assert_not_called()
    db.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:
        run(Path(root))
    print('health checks passed')
