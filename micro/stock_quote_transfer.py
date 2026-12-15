"""Retrospective 2022 replication with independent QR verification."""
import hashlib
import json
from pathlib import Path
import audit_stock_quote as audit
import stock_quote_forecast as original
import stock_quote_transfer_source as src

STAGE='stockquote2'
VINTAGE='b1ac8ef1e4a66bdaa2ea7db368253ec01209918f42d9291b50d883361be4f955'


def comparator(db,target,rule):
    ref='N.stockquote1.'+target+'.'+rule
    row=db.execute("select packet,result from tasks where id=? and status='done'",(ref,)).fetchone()
    if not row or json.loads(row[0])!=original.packet(target,rule):
        raise ValueError('missing registered comparator')
    return ref,json.loads(row[1])['metrics']


def packet(db,target,rule):
    if target not in original.TARGETS or rule not in original.RULES:
        raise ValueError('unknown transfer')
    h=hashlib.sha256()
    for f in (__file__,'STOCK_QUOTE_TRANSFER.md','stock_quote_transfer_source.py',
              'stock_quote_transfer_plan.py','audit_stock_quote.py','dividend_quote_audit.py'):
        h.update((Path(__file__).parent/f).read_bytes().replace(b'\r\n',b'\n'))
    h.update(original.packet(target,rule)['digest'].encode())
    h.update(json.dumps(comparator(db,target,rule),sort_keys=True,allow_nan=False).encode())
    if (src.ROOT/'digest.txt').read_text()!=VINTAGE:
        raise ValueError('transfer drift')
    h.update(VINTAGE.encode())
    return dict(parent='STOCK_QUOTE_TRANSFER.md',stage=STAGE,source=target,rule=rule,digest=h.hexdigest())


def register(db,add):
    for rule in original.RULES:
        for target in original.TARGETS:
            p=packet(db,target,rule)
            key=f'N.{STAGE}.{target}.{rule}'
            add(db,key,p['parent'],STAGE,target,dict(rule=rule,digest=p['digest']))
            if json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])!=p:
                raise ValueError('registration conflict')


def score(panel,target,rule):
    # Frozen evaluator uses only sorted day groups and Jul/Oct boundaries.
    # Map month/day to its fixed calendar keys in memory, preserving actual
    # dates for independent replay. Never read 2023 quotes here.
    data=[]
    for (day,_),(_,x,y) in sorted(panel.items()):
        if not day.startswith('2022-'):
            raise ValueError('transfer date')
        data.append(('2023'+day[4:],None if x is None else list(x),y))
    metrics=original.evaluate(data,target,rule)
    diagnostic=audit.replay(panel,target,rule,metrics)
    return metrics,diagnostic


def execute(db,key,p,ask):
    target,rule=p['source'],p['rule']
    if p!=packet(db,target,rule) or key!=f'N.{STAGE}.{target}.{rule}':
        raise ValueError('transfer drift')
    ref,previous=comparator(db,target,rule)
    panel=audit.reconstruct(lambda:None,src)
    metrics,diagnostic=score(panel,target,rule)
    a,b=metrics['gain'],previous['gain']
    prompt=f'Are both error reductions strictly positive? 2022 {a:+.12f}, 2023 {b:+.12f}. Explain signs only.'
    reply=ask(key,prompt,['decision','reason'],{'decision':['yes','no']})
    return dict(status='retrospective only',metrics=metrics,diagnostic=diagnostic,
                slope_agreement=bool(metrics['slope']*previous['slope']>0),
                both_positive=min(a,b)>0,reference=ref,reply=reply,
                correct=reply['decision']==('yes' if min(a,b)>0 else 'no'),promotion=False)
