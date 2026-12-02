"""Append completed research cycles and mirror the current handoff."""
import json
from datetime import datetime,timezone
from .catalog import RESEARCH,ROOT
from .research_review import require_review_complete,pending_review,read_records

def record(cycle,meaningful_progress,findings,evidence,next_step):
    path=RESEARCH/'replication_first'/'cycles.jsonl'
    existing=[]
    if path.exists():
        existing=[json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
        if any(r['cycle']==cycle for r in existing):
            raise ValueError('Cycle already recorded; append a new cycle ID')
    require_review_complete(path.parent,existing)
    item={'cycle':cycle,'recorded_at_utc':datetime.now(timezone.utc).isoformat(),
          'meaningful_progress':meaningful_progress,'findings':findings,'evidence':evidence,
          'next_step':next_step,'continue':meaningful_progress}
    policy_path=path.parent/'RESEARCH_REVIEW_POLICY.json'
    if policy_path.exists():
        policy=json.loads(policy_path.read_text(encoding='utf-8'))
        due=pending_review(existing+[item],policy,read_records(path.parent/'research_reviews.jsonl'))
        if due is not None:
            item['methodology_review_due']=due
            item['continue']=False
            item['next_step']='STOP new research; report, diagnose, adapt and record the required methodology review. Resume only if authorized. Planned next action: '+next_step
    with path.open('a',encoding='utf-8') as f:f.write(json.dumps(item,ensure_ascii=False)+'\n')
    h=RESEARCH/'replication_first'/'HANDOFF.txt'
    with h.open('a',encoding='utf-8') as f:
        f.write(f'\nCYCLE {cycle} UPDATE\nMeaningful progress: {meaningful_progress}\n{findings}\nEvidence: '+', '.join(evidence)+f'\nNext step: {item["next_step"]}\n')
    (ROOT/'SIGNAL_RESEARCH_HANDOFF.txt').write_bytes(h.read_bytes())

