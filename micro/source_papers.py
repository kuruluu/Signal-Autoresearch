"""Paper-only admission. Reuse immutable source tables and single worker."""
import json
import sqlite3
from source_intake import HERE,digest
from source_wave import identity,pair
import source_impact as method
import check_impact

PROMPT="""Pastor and Stambaugh measure temporary impact with next excess return regressed on current return and signed dollar volume. Campbell et al. suggest liquidity providers require compensation. For a stock with historically negative flow coefficient and a large positive signed flow today, hypothesize next-week relative return after controlling for reversal, volume and risk. Supply direction, mechanism, confound and numerical falsification. Require conditional rank IC >=0.01 in each year for the predicted reversal score. Use insufficient if unsupported."""

def code():
    return digest({f:digest((HERE/(f+'.py')).read_bytes().replace(b'\r\n',b'\n')) for f in
                   ('source_papers','source_impact','check_impact','source_wave','stock_q4',
                    'stock_revisit','stock_reversal','stock_coverage','range_2022_panel','range_2022_source')})

def admit(db):
    w=json.loads((HERE/'source_wave03.json').read_text())
    assert w['wave']=='w03' and list(w['ideas'])==['impact']
    assert all(r['kind']=='paper' for r in w['cards'])
    assert [r['doi'] for r in pair(w,'impact')]==['10.3386/w8462','10.3386/w4193']
    old=db.execute("select hash,code from source_waves where name='w03'").fetchone()
    if old:
        assert tuple(old)==(digest(w),code())
        return
    with db:
        for r in w['cards']:
            db.execute('insert into source_ids values(?,?,?)',(*identity(r),r['source_hash']))
        db.execute('insert into source_waves values(?,?,?,?)',('w03',json.dumps(w),digest(w),code()))
        db.execute('insert into source_ideas values(?,?,?)',('impact','w03',digest(method.PLAN)))

def execute(db,key,p,ask):
    raw,h,pin=db.execute("select body,hash,code from source_waves where name='w03'").fetchone()
    w=json.loads(raw)
    assert digest(w)==h==p['wave_hash'] and pin==code()==p['code']
    prefix='N.sources1.w03.impact.'
    assert key==prefix+p['action'] and p['idea']=='impact'
    spec=dict(wave=h,code=pin,version=3,sources=[r['source_hash'] for r in pair(w,'impact')],
              sign='negative response to positive flow with negative historical gamma',plan=method.PLAN)
    def prior(stage):
        return json.loads(db.execute("select result from tasks where id=? and status='done'",(prefix+stage,)).fetchone()[0])
    if p['action']=='propose':
        reply=ask(key,PROMPT,['direction','mechanism','confound','falsification'],{'direction':['increases','decreases','insufficient']})
        ok=reply['direction']=='decreases'
        return dict(status='registered' if ok else 'declined',proposal=reply,spec=spec,
                    registration=digest([spec,reply]),packet=digest(PROMPT),
                    reason='aligned' if ok else 'unsupported or conflicts with reversal')
    reg=prior('propose')
    token=digest([spec,reg['proposal']])
    assert reg['status']=='registered' and token==reg['registration']
    alt=p['action']=='verify'
    def check():
        if ask.cancelled():
            raise InterruptedError()
    check_impact.test()
    scores=method.run(alt,check)
    if alt:
        first=prior('score')
        assert first['registration']==token
        compare(first['scores'],scores)
    result='screen only' if all(s['passed'] for s in scores.values()) else 'failed transfer'
    return dict(status=result if alt else 'awaiting replay',registration=token,scores=scores,
                verified=alt,controls='planted, null, chronology passed',promotion=False)

def compare(first,scores):
    for year,row in scores.items():
        for k,v in row.items():
            if k=='excluded':
                assert first[year][k]==v
            else:
                method.np.testing.assert_allclose(first[year][k],v,atol=1e-8,rtol=0)

if __name__=='__main__':
    admit(sqlite3.connect(HERE/'state/lab.db',timeout=30))
