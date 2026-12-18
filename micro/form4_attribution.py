"""Post-screen descriptive decomposition only. No changed filters or new trials."""
from collections import defaultdict
from statistics import fmean
from math import log,isclose
import json
from form4_quotes import HERE,collect

def report():
    ref=json.loads((HERE/'form4_liquidity_result.json').read_text())
    packet,quotes,h=collect(lambda:None)
    assert h==ref['snapshots']
    result={}
    for year in ('2022','2023'):
        valid=defaultdict(list)
        all_days=defaultdict(list)
        for d,pre,post,names,excluded in packet['groups']:
            if d[:4]!=year:
                continue
            def pair(s):
                if s in excluded or any(quotes[t][s][0]!='ok' for t in (pre,post)):
                    return None
                return [quotes[t][s][1]['cost'] for t in (pre,post)]
            a=pair(names[0])
            peers=[pair(s) for s in names[1:] if pair(s)]
            if a is None or len(peers)<2:
                all_days[d].append(None)
                continue
            peer=[fmean(v) for v in zip(*peers)]
            loggap=[log(a[j])-fmean(log(p[j]) for p in peers) for j in (0,1)]
            valid[d].append([*a,*peer,*loggap])
            all_days[d].append(loggap[0]-loggap[1])
        rows=[list(map(fmean,zip(*group))) for group in valid.values()]
        before,after,p0,p1,g0,g1=map(fmean,zip(*rows))
        assert isclose(before-after+p1-p0,ref[year]['bps'],abs_tol=1e-9)
        assert isclose(g0-g1,ref[year]['mean'],abs_tol=1e-9)
        zero=fmean(fmean(x or 0 for x in row) for row in all_days.values())
        missing=fmean(fmean(float(x is None) for x in row) for row in all_days.values())
        result[year]=dict(issuer_before=before,issuer_after=after,peer_before=p0,peer_after=p1,
                          initial_gap=before-p0,final_gap=after-p1,initial_log_gap=g0,final_log_gap=g1,
                          positive_date_count=sum(a[4]>a[5] for a in rows),days=len(rows),
                          zero_fill_log_effect=zero,unobserved_log_effect_for_null=-zero/missing)
    return result

if __name__=='__main__':
    a=report()
    print(a)
    (HERE/'form4_attribution_result.json').write_text(json.dumps(a,indent=2)+'\n')
