"""Offline integration checks. All task mutations use a disposable database."""
import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import lab

def run():
    lab.selftest()
    source = lab.db
    target = sqlite3.connect(":memory:")
    target.row_factory = sqlite3.Row
    source.backup(target)
    lab.db = target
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
