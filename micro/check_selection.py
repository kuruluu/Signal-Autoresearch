"""Offline controls and archived path comparisons."""
import selection
import numpy as np
import json
import sqlite3
from calibration import test_nested


def controls():
    test_nested()
    rng=np.random.default_rng(4913)
    counts=[0,0]
    for i in range(100):
        shared=rng.normal(size=(170,1))
        x=.65*shared+rng.normal(size=(170,12))
        values={str(j):row for j,row in enumerate(x.T)}
        out=selection.simultaneous(values,999,i)
        counts[0]+=min(r["adjusted_p"] for r in out.values())<=.05
        values["0"]=values["0"]+.45
        new=selection.simultaneous(values,999,i)
        counts[1]+=new["0"]["adjusted_p"]<=.05
    one=selection.simultaneous(dict(a=x[:,0]))
    two=selection.simultaneous(dict(a=x[:,0],b=x[:,0],tie=x[:,0]*0))
    assert two["tie"]["adjusted_p"]==1
    assert one["a"]["adjusted_p"]==two["a"]["adjusted_p"]==two["b"]["adjusted_p"]
    np.testing.assert_allclose(one["a"]["simultaneous95"],two["a"]["simultaneous95"])
    print("100 families, null false positives and planted detections",counts)


def extended_null():
    rng=np.random.default_rng(6673)
    count=0
    for i in range(1000):
        x=.65*rng.normal(size=(170,1))+rng.normal(size=(170,12))
        out=selection.simultaneous(dict(enumerate(x.T)),999,i+100)
        count+=min(v["adjusted_p"] for v in out.values())<=.05
    print("V1 extended null rejections per 1000",count)


def archived():
    db=sqlite3.connect((selection.HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    saved=json.loads((selection.HERE/"selection_results.json").read_text())
    found=set()
    for row, in db.execute("select result from tasks where id like '%.D1' and status='done'"):
        prior=json.loads(row)
        name=prior["order"][-1]
        if name not in selection.KINDS:
            continue
        found.add(name)
        current=saved["models"][name]
        assert current["selected"]==prior["chosen"]
        for k,stats in prior["metrics"].items():
            np.testing.assert_allclose(current["ic_and_cagr"][k],[stats["ic"],stats["stress_cagr"]],rtol=0,atol=1e-12)
    assert found==set(selection.KINDS)
    print("Archived model metrics and selections reproduced")


if __name__=="__main__":
    import sys
    if "--extended" in sys.argv:
        extended_null()
    controls()
    if (selection.HERE/"selection_results.json").exists():
        archived()
