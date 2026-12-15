"""Read-only calibration audit. Never changes research eligibility."""
import json
import re
import sqlite3
from decimal import Decimal
import interpretation_probe as probe

NUM=r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)'
EXPR=re.compile(rf'({NUM})\s*(<=|>=|<|>|=)\s*({NUM})\.?')


def question(prompt):
    value=Decimal(re.search(rf'Measured value ({NUM})\.',prompt)[1])
    rule=prompt.split('?')[0]
    if 'at least' in rule:
        bound=Decimal(rule.split()[-1])
        ok=value>=bound
    elif 'strictly exceed' in rule:
        bound=Decimal(rule.split()[-1])
        ok=value>bound
    elif 'strictly positive' in rule:
        bound=Decimal(0)
        ok=value>bound
    else:
        raise ValueError('unknown condition')
    return value,bound,'yes' if ok else 'no'


def explanation(reason,value,bound):
    # Only a complete standalone comparison can be checked mechanically.
    m=EXPR.fullmatch(reason.strip().replace('?','<=').replace('?','>=').replace('?','-'))
    if not m:
        return 'read_manually'
    a,op,b=m.groups()
    a,b=Decimal(a),Decimal(b)
    if sorted((a,b))!=sorted((value,bound)):
        return 'different_numbers'
    truth={'<':a<b,'>':a>b,'<=':a<=b,'>=':a>=b,'=':a==b}[op]
    return 'true_comparison' if truth else 'false_comparison'


def audit(db):
    report={}
    for topic in probe.FILES:
        for variant in ('observed','synthetic'):
            name=topic+'.'+variant
            packet,expected=probe.case(name)
            value,bound,answer=question(packet['prompt'])
            if answer!=expected:
                raise ValueError('displayed question and underlying answer disagree')
            key='N.interpret1.'+name
            row=db.execute('select status,packet,result from tasks where id=?',(key,)).fetchone()
            if not row:
                report[name]=dict(state='missing')
            elif json.loads(row[1])!=packet:
                report[name]=dict(state='packet_conflict')
            elif row[0]!='done':
                report[name]=dict(state=row[0])
            else:
                r=json.loads(row[2])
                reply=r['reply']
                correct=reply['decision']==answer
                if (r['name']!=name or r['expected']!=answer or r['correct'] is not correct
                        or r['synthetic'] is not (variant=='synthetic') or r['promotion'] is not False
                        or reply['decision'] not in ('yes','no')):
                    report[name]=dict(state='record_conflict')
                    continue
                report[name]=dict(state='scored',correct=correct,reason=reply['reason'],
                                  comparison=explanation(reply['reason'],value,bound))
    return report


if __name__=='__main__':
    with sqlite3.connect((probe.HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True) as db:
        db.execute('begin')
        print(json.dumps(audit(db),indent=2))
