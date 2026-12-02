"""Require a documented methodology review after each three research cycles."""
import json
from datetime import datetime, timezone
from pathlib import Path


def pending_review(cycles, policy, reviews):
    completed=[c['cycle'] for c in cycles if c['cycle']>policy['baseline_cycle']]
    reviewed={r['through_cycle'] for r in reviews}
    boundaries=completed[policy['interval_cycles']-1::policy['interval_cycles']]
    return next((n for n in boundaries if n not in reviewed),None)


def read_records(path):
    return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()] if path.exists() else []


def require_review_complete(base, cycles):
    p=base/'RESEARCH_REVIEW_POLICY.json'
    if not p.exists():return
    policy=json.loads(p.read_text(encoding='utf-8'))
    due=pending_review(cycles,policy,read_records(base/'research_reviews.jsonl'))
    if due is not None:raise ValueError(f'Methodology review due through cycle {due}: stop, report, diagnose, adapt, then resume only if authorized')


def record_review(base, through_cycle, report, diagnoses, adaptations, retest_decisions,
                  evidence, authorization):
    base=Path(base);policy=json.loads((base/'RESEARCH_REVIEW_POLICY.json').read_text())
    cycles=read_records(base/'cycles.jsonl');reviews=read_records(base/'research_reviews.jsonl')
    if pending_review(cycles,policy,reviews)!=through_cycle:raise ValueError('Not the pending review boundary')
    if not report.strip() or not diagnoses or not adaptations or not retest_decisions or not evidence:
        raise ValueError('Review requires report, diagnoses, adaptations/no-change rationale, retest decisions and evidence')
    if authorization not in ('active','paused','stopped'):raise ValueError('Explicit run authorization state required')
    for rel in evidence:
        target=(base/rel).resolve()
        if not target.is_relative_to(base.resolve()) or not target.is_file():raise ValueError('Missing or invalid review evidence')
    item={'through_cycle':through_cycle,'recorded_at_utc':datetime.now(timezone.utc).isoformat(),
          'report':report,'diagnoses':diagnoses,'adaptations':adaptations,
          'retest_decisions':retest_decisions,'evidence':evidence,
          'authorization':authorization,'resume_permitted':authorization=='active'}
    with (base/'research_reviews.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(item,ensure_ascii=False)+'\n')
    return item
