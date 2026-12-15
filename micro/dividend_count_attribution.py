"""Separate numerator and denominator effects on the frozen matched sample."""
import json
import math
import numpy as np
import dividend_activity as activity
tr=activity.tr
FIELDS=('payer_change','peer_change','relative_outcome','relative_denominator','gap')


def changes(counts):
    assert len(counts)==45 and all(math.isfinite(v) and v>0 for v in counts)
    ref=sum(counts[:20])/20
    prior=sum(counts[20:40])/20
    post=sum(counts[40:])/5
    return np.log([post/prior,post/ref,prior/ref])


def pair(a,b):
    raw,after,before=a-b
    assert abs(raw-(after-before))<1e-12
    return np.array([a[0],b[0],after,before,raw])


def run(check):
    check()
    flat=changes([10]*45)
    boost=math.log(2)
    np.testing.assert_allclose(pair(changes([10]*20+[20]*20+[10]*5),flat),
                               [-boost,0,0,boost,-boost])
    np.testing.assert_allclose(pair(changes([10]*40+[20]*5),flat),
                               [boost,0,boost,0,boost])
    rows={}
    def observe(days,i,s,matches,bars,structural):
        if not rows:
            rows.update({day:[] for day in days[:-6] if day>='2023'})
        def read(name):
            original=activity.measure(days,i,name,bars,structural)
            if original is None:
                return None
            values=changes([bars[name][d]['n'] for d in days[i-39:i+6]])
            assert abs(values[0]-original[0])<1e-12
            return values
        a=read(s)
        for peer in matches:
            b=read(peer)
            if a is not None and b is not None:
                rows[days[i]].append(pair(a,b))
    parent=activity.study.run(check,observe)
    assert parent==json.loads((tr.HERE/'dividend_payment_result.json').read_bytes())
    prior=json.loads((tr.HERE/'dividend_activity_result.json').read_bytes())
    totals=np.array([[len(v),*np.array(v).reshape(-1,5).sum(0)] for v in rows.values()])
    total=totals.sum(0)
    assert total[0]==3*parent['events']-prior['missing_pairs']
    assert abs(total[-1]/total[0]-prior['raw']['log_gap'])<1e-12
    first=np.array([d<'2023-07' for d in rows])
    def summarize(t):
        return dict(pairs=int(t[0]),**dict(zip(FIELDS,(t[1:]/t[0]).tolist())))
    out=dict(all=summarize(total),first=summarize(totals[first].sum(0)),
             second=summarize(totals[~first].sum(0)))
    check()
    n=len(totals)
    idx=((np.random.default_rng(927).integers(n,size=(5000,(n+19)//20,1))+np.arange(20))%n).reshape(5000,-1)[:,:n]
    weights=np.array([np.bincount(row,minlength=n) for row in idx])
    samples=weights@totals
    np.testing.assert_allclose(samples[:10],totals[idx[:10]].sum(1),atol=1e-10)
    assert samples[:,0].min()>0
    ci=np.quantile(samples[:,1:]/samples[:,:1],[.025,.975],axis=0)
    out['intervals']=dict(zip(FIELDS,ci.T.tolist()))
    check()
    return out


if __name__=='__main__':
    result=run(tr.idle_check())
    path=tr.HERE/'dividend_count_attribution_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result)
