"""Selection sensitivity on ten previously scored paired forecast series."""
import json
import sqlite3
import numpy as np
import direction_transfer as dt
import etf_close_location as close
import etf_session_split as split
from direction_transfer import diagnostics as dg,panel,tr


def read(name):
    return json.loads((tr.HERE/(name+'_result.json')).read_bytes())


def collect(check):
    check()
    style,t,y=dt.cohort()
    sector=panel.panel()
    u=np.array([sector[1].index(style[1][j]) for j in t])
    dates=[style[1][j] for j in t[78:]]
    assert len(set(dates))==170 and dates==sorted(dates) and dates[-1]<'2024'
    db=sqlite3.connect((tr.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    result={}
    for kind in tr.KINDS:
        trial=read('translation')['studies'][kind]['trial']
        reg=json.loads(db.execute('select registration from experiments where id=?',(trial,)).fetchone()[0])
        assert reg['protocol']==panel.PROTOCOL and reg['kind']==kind
        old=json.loads(db.execute('select report from screens_v2 where trial=?',(trial,)).fetchone()[0])
        for name,data,ix,target,ref in [
            ('sector',sector,u,panel.labels(sector[2],sector[6],u,5),old['incremental_ic']),
            ('style',style,t,y,read('direction_transfer')['stats'][kind]['gain']['mean'])]:
            check()
            assert [data[1][j] for j in ix[78:]]==dates
            scores,_=dg.walk(dg.features(reg,data,ix),target)
            delta=panel.corr(scores['ridge'],target[78:])-panel.corr(scores['without_'+kind],target[78:])
            np.testing.assert_allclose(delta.mean(),ref,atol=1e-12,rtol=0)
            result[kind+'.'+name]=delta
    db.close()
    for mod in (close,split):
        rows=[]
        def trace(days,diff):
            assert dates==days
            rows.append(diff.copy())
        prior=read(mod.__name__)
        assert mod.run(check,trace=trace)==prior
        for name,diff in zip(('sector','style'),rows,strict=True):
            assert abs(diff.mean()-prior[name]['gain'])<1e-12
            result[mod.__name__+'.'+name]=diff
    return result


def run(check):
    rows=collect(check)
    a=np.column_stack(list(rows.values()))
    assert a.shape==(170,10) and np.isfinite(a).all()
    means=a.mean(0)
    centered=a-means
    best=max((k for k in rows if k.endswith('.sector')),key=lambda k:rows[k].mean())
    report=dict(sector_winner=best,style_gain=float(rows[best.split('.')[0]+'.style'].mean()),
                means=dict(zip(rows,means.tolist())),blocks={})
    for b in (4,8,16):
        check()
        idx=((np.random.default_rng(922+b).integers(170,size=(5000,(169+b)//b,1))+np.arange(b))%170).reshape(5000,-1)[:,:170]
        weights=np.array([np.bincount(r,minlength=170) for r in idx],float)/170
        draws=weights@centered
        np.testing.assert_allclose(draws[:20],centered[idx[:20]].mean(1),atol=1e-12)
        peak=draws.max(1)
        cutoff=float(np.quantile(peak,.95,method='higher'))
        p=(1+(peak[:,None]>=means).sum(0))/5001
        report['blocks'][str(b)]=dict(null_median=float(np.median(peak)),cutoff=cutoff,
            lower=dict(zip(rows,(means-cutoff).tolist())),adjusted=dict(zip(rows,p.tolist())))
    check()
    return report


if __name__=='__main__':
    report=run(tr.idle_check())
    path=tr.HERE/'etf_joint_search_result.json'
    if path.exists():
        assert json.loads(path.read_bytes())==report
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(report['sector_winner'],report['means'])
    for k,r in report['blocks'].items():
        print(k,r['null_median'],r['cutoff'],min(r['adjusted'].values()))
