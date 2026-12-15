"""Six fixed, non-promoting decisions, automatic scoring and no feedback retries."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
FILES={'credit':'spy_credit_result.json','search':'etf_joint_search_result.json',
       'sessions':'etf_session_split_result.json'}
STAGE='interpret1'


def case(name):
    topic,variant=name.split('.')
    assert variant in ('observed','synthetic')
    src=FILES[topic]
    raw=(HERE/src).read_bytes().replace(b'\r\n',b'\n')
    r=json.loads(raw)
    if topic=='credit':
        value=r['late']['vs_controls']
        threshold=.01
        rule='Does the late relative MSE reduction reach at least 0.010?'
    elif topic=='search':
        value=max(r['means'].values())
        threshold=r['blocks']['8']['cutoff']
        rule=f'Does the best IC gain strictly exceed the simultaneous cutoff {threshold:.6f}?'
    else:
        value=r['sector']['gain']
        threshold=0.
        rule='Is the incremental sector rank correlation strictly positive?'
    if variant=='synthetic':
        value=2*threshold-value
    prompt=f'{rule} Measured value {value:+.6f}. Decide this condition alone. Give the numerical comparison in reason.'
    answer=value>=threshold if topic=='credit' else value>threshold
    assert abs(value-threshold)>.00001
    packet=dict(parent=src,source=src,stage=STAGE,name=name,prompt=prompt,
                sha=hashlib.sha256(raw).hexdigest(),code=hashlib.sha256(Path(__file__).read_bytes().replace(b'\r\n',b'\n')).hexdigest())
    return packet,'yes' if answer else 'no'


def register(db,add):
    for name in ('credit.observed','sessions.synthetic','search.synthetic',
                 'credit.synthetic','search.observed','sessions.observed'):
        p,_=case(name)
        key='N.'+STAGE+'.'+name
        add(db,key,p['parent'],STAGE,p['source'],{k:p[k] for k in ('name','prompt','sha','code')})
        if json.loads(db.execute('select packet from tasks where id=?',(key,)).fetchone()[0])!=p:
            raise ValueError('probe registration conflict')


def execute(key,p,ask):
    expected,answer=case(p['name'])
    if p!=expected or key!='N.'+STAGE+'.'+p['name']:
        raise ValueError('probe drift')
    reply=ask(key,p['prompt'],['decision','reason'],{'decision':['no','yes']})
    return dict(status='interpretation calibration only',name=p['name'],reply=reply,expected=answer,correct=reply['decision']==answer,
                promotion=False,synthetic=p['name'].endswith('.synthetic'))
