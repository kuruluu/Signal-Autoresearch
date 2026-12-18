"""Wave 04 mechanism-first admission. Reuse immutable source tables and single worker."""
import json
import sqlite3
from source_intake import HERE,digest
from source_wave import identity,pair
import source_lag as method
from source_intake import recheck

PROMPT="""Hou and Moskowitz measure slower price adjustment using lagged market returns. Lo and MacKinlay distinguish lead-lag from own reversal. Transfer hypothesis: a stock with a positive historical one-week lag coefficient after a positive SPY week. Relative to peers, predict its next five-session return direction. Explain delayed reaction or a competing channel, confound and rejection rule for conditional IC >=.01 each year. Insufficient allowed. Direction is advisory and independent of the frozen test."""

def code():
    return digest({f:digest((HERE/(f+'.py')).read_bytes().replace(b'\r\n',b'\n')) for f in
                   ('source_four','source_lag','impact_replication','source_wave','stock_q4',
                    'stock_revisit','stock_reversal','stock_coverage','range_2022_panel','range_2022_source')})

def admit(db):
    w=json.loads((HERE/'source_wave04.json').read_text())
    assert w['wave']=='w04' and list(w['ideas'])==['lagbeta']
    assert sum(r['kind']=='repo' for r in w['cards'])==5
    assert [r['doi'] for r in pair(w,'lagbeta')]==['10.1093/rfs/hhi023','10.1093/rfs/3.2.175']
    old=db.execute("select hash,code from source_waves where name='w04'").fetchone()
    if old:
        assert tuple(old)==(digest(w),code())
        return
    for r in w['cards']:
        if r['kind']=='repo':
            r.update(recheck(r))
    (HERE/'source_wave04.json').write_text(json.dumps(w,indent=2)+'\n')
    with db:
        for r in w['cards']:
            db.execute('insert into source_ids values(?,?,?)',(*identity(r),r['source_hash']))
        db.execute('insert into source_waves values(?,?,?,?)',('w04',json.dumps(w),digest(w),code()))
        db.execute('insert into source_ideas values(?,?,?)',('lagbeta','w04',digest(method.PLAN)))

def execute(db,key,p,ask):
    raw,h,pin=db.execute("select body,hash,code from source_waves where name='w04'").fetchone()
    w=json.loads(raw)
    assert digest(w)==h==p['wave_hash'] and pin==code()==p['code']
    prefix='N.sources1.w04.lagbeta.'
    assert key==prefix+p['action'] and p['idea']=='lagbeta'
    spec=dict(wave=h,code=pin,version=4,sources=[r['source_hash'] for r in pair(w,'lagbeta')],
              sign='positive rank slope for signed market lag',plan=method.PLAN)
    def prior(stage):
        return json.loads(db.execute("select result from tasks where id=? and status='done'",(prefix+stage,)).fetchone()[0])
    if p['action']=='propose':
        reply=ask(key,PROMPT,['direction','mechanism','confound','falsification'],{'direction':['increases','decreases','insufficient']})
        ok=reply['direction']=='increases'
        return dict(status='registered',advice='aligned' if ok else 'retired model alternative',proposal=reply,spec=spec,
                    registration=digest([spec,reply]),packet=digest(PROMPT),
                    reason='fixed literature mechanism, no model-selected sign')
    reg=prior('propose')
    token=digest([spec,reg['proposal']])
    assert reg['status']=='registered' and token==reg['registration']
    alt=p['action']=='verify'
    def check():
        if ask.cancelled():
            raise InterruptedError()
    controls=method.controls()
    scores=method.run(alt,check)
    if alt:
        first=prior('score')
        assert first['registration']==token
        compare(first['scores'],scores)
    result='screen only' if all(s['passed'] for s in scores.values()) else 'failed transfer'
    return dict(status=result if alt else 'awaiting replay',registration=token,scores=scores,
                verified=alt,controls=controls,promotion=False)

def compare(first,scores):
    for year,row in scores.items():
        for k,v in row.items():
            if k=='excluded':
                assert first[year][k]==v
            else:
                method.np.testing.assert_allclose(first[year][k],v,atol=1e-8,rtol=0)

if __name__=='__main__':
    admit(sqlite3.connect(HERE/'state/lab.db',timeout=30))
