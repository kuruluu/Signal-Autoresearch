"""Bounded research context; full history stays in the append-only cycle ledger."""
import json
from pathlib import Path


def compact_handoff(base, cycles, limit=12000):
    mandate_path=base/'RESEARCH_MANDATE.json'
    mandate=json.loads(mandate_path.read_text(encoding='utf-8')) if mandate_path.exists() else {}
    queue_path=base/'paper_queue.json'
    queue=json.loads(queue_path.read_text(encoding='utf-8')) if queue_path.exists() else {}
    lines=['CURRENT RESEARCH HANDOFF — compact entry point',
           'Read this first. Read specific evidence files only when needed; do not reload the full history.',
           'Authoritative policy: RESEARCH_MANDATE.json; RESEARCH_PLAN_V3.txt; RESEARCH_REVIEW_POLICY.json.',
           'Preserved history: cycles.jsonl and HANDOFF_ARCHIVE_THROUGH_315.txt. Prior frozen registrations/results remain authoritative.',
           'State: '+mandate.get('autonomous_run_status','See active user instructions'),
           'Capital $10,000; separate DD50/DD30/DD20 rankings; no live orders or sealed2024–2025 observations.',
           'User pause/stop overrides continuation. Every3 completed cycles: stop, report, diagnose, adapt, resume only if active.',
           'No mandatory all-sensitivity confidence-bound screen. One preregistered primary method; assess calibration/power and execution separately.',
           'Retest only after documented material defects and linked registration; prior outcomes and multiple searches remain counted.',
           'Canonical aliases: P196=P12 (exploratory protocol deviation); P197=P07 (new dynamic branch, shared paper/history).',
           'No validated funded strategy as of cycle315; do not infer future leaderboard state without checking updated evidence.',
           'Publication: coherent waves to kuruluu/Signal-Autoresearch; exclude secrets/rawrestricteddata/thirdpartypapers.',
           'Next action: '+queue.get('next_action_on_resume','Inspect current queue and user instructions.')]
    for c in cycles[-3:]:
        lines += ['',f"CYCLE {c['cycle']}",c['findings'][:2200],
                  'Evidence: '+', '.join(c.get('evidence',[])),
                  'Next: '+c.get('next_step','')[:1800]]
    text='\n'.join(lines)+'\n'
    if len(text)>limit:raise ValueError('Handoff exceeds context budget; summarize findings before recording')
    return text


def write_handoff(base, root, cycles):
    text=compact_handoff(base,cycles)
    (base/'HANDOFF.txt').write_text(text,encoding='utf-8')
    (root/'SIGNAL_RESEARCH_HANDOFF.txt').write_text(text,encoding='utf-8')


def lookup(root, query):
    """Return only matching catalog records, including queue-only paper branches."""
    normalize=lambda v:''.join(c for c in str(v).lower() if c.isalnum())
    needle=normalize(query);found=[]
    for name in ['research/papers.json','research/catalog_metadata.json','research/replication_first/paper_queue.json']:
        data=json.loads((root/name).read_text(encoding='utf-8'))
        def visit(v):
            if isinstance(v,dict):
                fields={k:v.get(k) for k in ['id','title','query_title','doi','canonical_paper_id','status'] if v.get(k) is not None}
                if fields and any(needle in normalize(x) for x in fields.values()):found.append({'source':name,**fields})
                for x in v.values():
                    if isinstance(x,(dict,list)):visit(x)
            elif isinstance(v,list):
                for x in v:visit(x)
        visit(data)
    return found


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--lookup');args=parser.parse_args()
    root=Path(__file__).resolve().parents[1];base=root/'research/replication_first'
    if args.lookup:
        result=lookup(root,args.lookup)
        print(json.dumps({'matches':result[:30],'total_matches':len(result)},indent=2))
    else:print((base/'HANDOFF.txt').read_text(encoding='utf-8'))
