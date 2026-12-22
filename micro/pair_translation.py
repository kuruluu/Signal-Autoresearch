"""Versioned, research-only ETF blend tasks. No orders or model-selected weights."""
import hashlib
import itertools
import json
import translation as tr
from translation import np, panel, diagnostics

PLAN = 'PAIR_TRANSLATION.md'
POLICIES = ('top3', 'buffered', 'retain4')


def frozen():
    return json.loads((tr.HERE/'translation_result.json').read_bytes())


def manifest():
    h = hashlib.sha256()
    for name in (PLAN, 'pair_translation.py', 'translation_result.json',
                 'translation.py', 'panel.py', 'diagnostics.py', 'ledger.py'):
        h.update((tr.HERE/name).read_bytes().replace(b'\r\n', b'\n'))
    eligible = sorted(k for k, v in frozen()['studies'].items() if v['forward_review'])
    for a, b in itertools.combinations(eligible, 2):
        source = a+'_'+b
        parent = PLAN
        for step in ('test', 'replay', 'critique'):
            key = 'N.pair1.'+source+'.'+step
            yield key, dict(stage='pair1', source=source, parent=parent, pair=[a,b],
                            step=step, digest=h.hexdigest())
            parent = key


def refill(db, add):
    for key, p in manifest():
        row = db.execute('select packet,status from tasks where id=?',(key,)).fetchone()
        if not row:
            add(db,key,p['parent'],p['stage'],p['source'],
                {k:p[k] for k in ('pair','step','digest')})
            return key
        if json.loads(row[0]) != p or row[1] != 'done':
            return


def overlap(x,y):
    x,y = [a-a.mean(axis=1,keepdims=True) for a in (x,y)]
    scale = np.linalg.norm(x)*np.linalg.norm(y)
    if not scale or not np.isfinite(scale):
        raise ValueError('degenerate increment')
    return float((x*y).sum()/scale)


def study(db,pair,check):
    check()
    archive = frozen()
    data = panel.panel()
    days = data[1]
    if days[-1] >= '2024' or panel.audit(data)['exclusions']:
        raise ValueError('panel drift')
    t = np.arange(next(i for i,d in enumerate(days) if d>='2019'),len(days)-21,5)
    y = panel.labels(data[2],data[6],t,5)
    test = t[78:]
    scores = {}
    refs = {'control':archive['control']}
    for k in pair:
        check()
        rec = archive['studies'][k]
        reg = json.loads(db.execute('select registration from experiments where id=?',
                                    (rec['trial'],)).fetchone()[0])
        if reg['kind'] != k or reg['protocol'] != panel.PROTOCOL:
            raise ValueError('registration drift')
        s,_ = diagnostics.walk(diagnostics.features(reg,data,t),y)
        np.testing.assert_array_equal(scores.setdefault('control',s['without_'+k]),s['without_'+k])
        scores[k] = s['ridge']
        refs[k] = rec['full']
    a,b = pair
    corr = overlap(scores[a]-scores['control'],scores[b]-scores['control'])
    scores['blend'] = (scores[a]+scores[b])/2
    books, paths = {}, {}
    for name,x in scores.items():
        books[name] = dict(ideal=tr.ideal(x,y[78:]))
        for rule in POLICIES:
            runs = {}
            for cost in (0,5,15):
                check()
                path = []
                r = tr.simulate(data,test,x,rule,cost,returns=path,model=name)
                if name in refs:
                    np.testing.assert_allclose(r['cagr'],refs[name][rule][str(cost)]['cagr'],atol=1e-10,rtol=0)
                np.testing.assert_allclose(np.exp(sum(path))*10000,r['ending'])
                runs[str(cost)] = r
                if cost == 15:
                    paths[name,rule] = path
            books[name][rule] = runs
    comparisons = {}
    for rule in POLICIES:
        new = books['blend'][rule]
        net = new['15']
        margins = {}
        for name in refs:
            old = books[name][rule]
            check()
            margins[name] = dict(
                delta=[new[c]['cagr']-old[c]['cagr'] for c in ('0','5','15')],
                halves=[x-y for x,y in zip(net['halves'],old['15']['halves'])],
                interval=tr.interval(paths['blend',rule],paths[name,rule]))
        comparisons[rule] = dict(margins=margins,screen=bool(
            abs(corr)<.8 and net['cagr']>max(archive['spy']['cagr'],books['control']['retain4']['15']['cagr'])
            and all(min(m['delta'][1:]+m['halves'])>0 for m in margins.values())))
    check()
    return dict(correlation=corr,books=books,comparisons=comparisons,promotion=False)


def execute(db,key,p,ask):
    if dict(manifest()).get(key) != p:
        raise ValueError('unregistered pair')
    def check():
        if ask.cancelled() or db.execute("select value from settings where name='mode'").fetchone()[0]!='run':
            raise InterruptedError('worker guard')
    if p['step']=='test':
        return study(db,p['pair'],check)
    def result(k):
        return json.loads(db.execute("select result from tasks where id=? and status='done'",(k,)).fetchone()[0])
    original = result(key.rsplit('.',1)[0]+'.test')
    if p['step']=='replay':
        if study(db,p['pair'],check)!=original:
            raise ValueError('replay mismatch')
        return dict(reproduced=True)
    if not result(p['parent'])['reproduced']:
        raise ValueError('missing verification')
    check()
    summary = {k:[round(r['ideal']['ic'],5)]+[round(r[j]['15']['cagr'],5) for j in POLICIES]
               for k,r in original['books'].items()}
    prompt = ('Reused ETF history. Each row gives rank IC then stressed annual growth for top3, '
              'buffered rank, retain4. Last row is equal score blend. '+json.dumps(summary)+
              ' Give a specific limitation and a prospective falsification test. No orders.')
    return dict(advice=ask(key,prompt,['limitation','next_test']),promotion=False)
