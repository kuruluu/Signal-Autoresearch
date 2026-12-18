"""Wave 02 adapter using the version-one registry and queue."""
import json
import sqlite3
from source_intake import HERE,digest,recheck
import source_wave as base
import source_chl as test

def code():
    modules=('source_next','source_chl','source_wave','source_intake','audit_stock_quote',
        'dividend_quote_audit','stock_quote_transfer_source','dividend_quote_source',
        'quote_source','stock_q4','stock_reversal','range_2022_panel','range_2022_source')
    return digest({m:digest((HERE/(m+'.py')).read_bytes().replace(b'\r\n',b'\n')) for m in modules})

def admit(db):
    path=HERE/'source_wave02.json'
    w=json.loads(path.read_text())
    assert w['wave']=='w02'
    old=db.execute("select hash,code from source_waves where name='w02'").fetchone()
    if old:
        assert tuple(old)==(digest(w),code())
        return
    for r in w['cards']:
        if r['kind']=='repo':
            r.update(recheck(r))
    paper,repo=base.pair(w,'chl')
    assert paper['doi']=='10.1093/rfs/hhx084' and paper['doi'] in repo['related']
    assert repo['before']['name']=='eguidotti/bidask'
    path.write_text(json.dumps(w,indent=2)+'\n')
    with db:
        for r in w['cards']:
            db.execute('insert into source_ids values(?,?,?)',(*base.identity(r),r['source_hash']))
        db.execute('insert into source_waves values(?,?,?,?)',('w02',json.dumps(w),digest(w),code()))
        db.execute('insert into source_ideas values(?,?,?)',('chl','w02',digest(test.PLAN)))

def execute(db,key,p,ask):
    raw,h,pin=db.execute("select body,hash,code from source_waves where name='w02'").fetchone()
    w=json.loads(raw)
    assert digest(w)==h==p['wave_hash'] and pin==code()==p['code']
    prefix='N.sources1.w02.chl.'
    assert key==prefix+p['action'] and p['idea']=='chl'
    spec=dict(wave=h,code=pin,version=2,sources=[r['source_hash'] for r in base.pair(w,'chl')],
              sign='positive',plan=test.PLAN,formula='mean 20000 sqrt(max(0,(logCprev-Mprev)(logCprev-M))) where M=(logH+logL)/2')
    def prior(stage):
        return json.loads(db.execute("select result from tasks where id=? and status='done'",(prefix+stage,)).fetchone()[0])
    if p['action']=='propose':
        prompt=('Abdi and Ranaldo estimate trading frictions using daily high, low and close. '
                'Bidask AR2 averages positive-root spread estimates from adjacent daily midranges and prior close. '
                'Hypothesize whether high 20-day AR2 increases or decreases next morning quoted width conditional on prior width, price, depth, updates, imbalance, range and volume. '
                'Give a causal mechanism, omitted confound and measurable rejection using 1% MSE reduction in both years. Use insufficient if unsupported.')
        reply=ask(key,prompt,['direction','mechanism','confound','falsification'],{'direction':['increases','decreases','insufficient']})
        ok=reply['direction']=='increases'
        return dict(status='registered' if ok else 'declined',proposal=reply,spec=spec,
                    registration=digest([spec,reply]),packet=digest(prompt),
                    reason='aligned' if ok else 'unsupported or incompatible with positive sign')
    reg=prior('propose')
    token=digest([spec,reg['proposal']])
    assert reg['status']=='registered' and token==reg['registration']
    alt=p['action']=='verify'
    def check():
        if ask.cancelled():
            raise InterruptedError()
    controls=test.controls()
    scores=test.run(alt,check)
    if alt:
        first=prior('score')
        assert first['registration']==token
        compare(first['scores'],scores)
    result='screen only' if all(s['passed'] for s in scores.values()) else 'failed transfer'
    if not all(s['coverage_ok'] for s in scores.values()):
        result='coverage blocked'
    return dict(status=result if alt else 'awaiting replay',registration=token,scores=scores,
                verified=alt,controls=controls,promotion=False)

def compare(first,scores):
    for year,row in scores.items():
        for k,v in row.items():
            if v is None:
                assert first[year][k] is None
                continue
            test.np.testing.assert_allclose(first[year][k],v,atol=1e-8,rtol=0)

if __name__=='__main__':
    admit(sqlite3.connect(HERE/'state/lab.db',timeout=30))
