"""Synthetic order timing and cash accounting controls. No inference."""
import json
from pathlib import Path
import sqlite3
from unittest.mock import patch
import numpy as np
import preopen as p
import pathway
import panel
from check_composition_path import fixture

def run():
    days=[str(i).zfill(2) for i in range(20)]
    o=np.full((20,9),100.)
    c=o.copy()
    data=(None,days,o,c,{},None,None,dict(opens=dict.fromkeys(days,100.),dividends={}))
    t=np.array([0,5])
    scores=np.zeros((2,9))
    scores[0,:3]=1
    scores[1,3:6]=1
    trace=[]
    plain=p.replay(data,t,scores,trace=trace)
    assert trace[0][2][:3]==((33,102.),(33,102.),(31,102.))
    assert all(q<=0 for _,_,orders in trace[5:7] for q,_ in orders)
    assert sum(q for q,_ in trace[7][2])==97
    assert abs(plain["ending"]-(10000-plain["fees"]))<1e-8
    o[1,0]=102
    gap=[]
    miss=p.replay(data,t,scores,trace=gap)
    assert trace[0]==gap[0] and miss["missed"]==33
    assert abs(gap[1][1]-(10000-64*100*1.0015))<1e-8
    o[1,0]=100
    data[4]["01"]=[(0,"03",1.)]
    data[4]["02"]=[(0,"04",1.)]
    dividends=[]
    paid=p.replay(data,t,scores,trace=dividends)
    assert dividends[3][1]==trace[3][1] and dividends[4][1]==trace[4][1]+33
    assert abs(paid["ending"]-(10033-paid["fees"]))<1e-8
    data[-1]["opens"]["01"]=103
    assert p.passive(data,t)["shares"]==0
    db=sqlite3.connect(":memory:")
    src=sqlite3.connect((Path(__file__).resolve().parent/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    src.backup(db)
    parent,trial,raw=db.execute("""select id,json_extract(packet,'$.trial'),result from tasks
        where status='done' and id like 'N.%.D1' order by finished limit 1""").fetchone()
    for _ in range(2):
        p.enqueue(db,pathway.add,parent,trial,json.loads(raw))
    key=parent+".O1"
    packet=json.loads(db.execute("select packet from tasks where id=?",(key,)).fetchone()[0])
    fake=fixture(dict(interpretation=dict(near="0",far="126",width="5"),sign=1))
    with patch.object(panel,"panel",return_value=fake):
        result=pathway.run(db,key,packet,None)
        pathway.record(db,key,packet,result)
    assert not result["promotion"] and len(result["books"])==7
    json.dumps(result,allow_nan=False)
    print("Pre-open invariance, strict gap, T+2, dividend, SPY and isolated routing passed.")

if __name__=="__main__":
    run()
