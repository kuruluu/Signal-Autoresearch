"""Apply identical cumulative gates to archived and corrected score records."""
import exact_replay as e
import json

def summarize(rows):
    panels={}
    for group in e.a.PANELS:
        counts=dict(positive=0,floor=0,halves=0,direction=0,passed=0)
        for pair in rows.values():
            v=pair[group]
            if v is None or v['gain']<=0:
                continue
            counts['positive']+=1
            if v['gain']<.01:
                continue
            counts['floor']+=1
            if min(sum(v['halves'],[]))<=0:
                continue
            counts['halves']+=1
            if v['slope']<=0:
                continue
            counts['direction']+=1
            counts['passed']+=int(v['passed'])
        panels[group]=counts
    panels['positive_both']=[k for k,pair in rows.items() if all(pair[g] and pair[g]['gain']>0 for g in e.a.PANELS)]
    return panels

def run():
    old={k:v for k,_,v in e.cohort()}
    out=dict(archive=summarize(old))
    path=e.tr.HERE/'exact_replay_result.json'
    if path.exists():
        audit=json.loads(path.read_text())
        assert audit['pin']==e.PIN
        for g in e.a.PANELS:
            assert set(audit['panels'][g])==set(old)
        new={k:{g:audit['panels'][g][k].get('after') for g in e.a.PANELS} for k in old}
        out['corrected']=summarize(new)
    return out

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
