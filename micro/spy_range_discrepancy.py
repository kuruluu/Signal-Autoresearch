"""Retrospective sensitivity excluding windows touched by OHLC mismatches."""
import json
import numpy as np
import spy_range_source as src
tr=src.tr


def touched(bad,i):
    return bool(bad[i-63:i+1,0].any() or bad[i-63:i+1,3].any()
                or bad[i-4:i+1,1:3].any() or bad[i+1:i+7,0].any())


def run(check):
    check()
    for offset,col,expected in [(-63,3,True),(-64,0,False),(-5,1,False),(-4,2,True),
                                (6,0,True),(7,0,False),(1,3,False)]:
        fixture=np.zeros((100,4),bool)
        fixture[70+offset,col]=True
        assert touched(fixture,70)==expected
    result={}
    def audit(days,gap,yahoo,sip,first):
        bad=gap>25
        assert [r[0] for r in yahoo]==[r[0] for r in sip]
        keep=[j for j,(i,_,_) in enumerate(yahoo) if not touched(bad,i)]
        clean=[yahoo[j] for j in keep]
        begin=next(i for i,_,_ in clean if i>=first and sum(r[0]+6<i for r in clean)>=104)
        result.update(sessions=int(bad.any(1).sum()),field_counts=bad.sum(0).tolist(),
                      dropped=len(yahoo)-len(keep),first=days[begin])
        for k,rows in (("yahoo",yahoo),("sip",sip)):
            result[k]=src.assess([rows[j] for j in keep],days,begin,check)
    parent=src.run(check,audit)
    assert parent==json.loads((tr.HERE/"spy_range_source_result.json").read_bytes())
    return result


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_range_discrepancy_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
