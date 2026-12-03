"""One-command offline experiments, compact records and measured workflow metrics.

Never starts research while paused; never rewrites completed registered outputs.
Full subprocess logs and caches remain local and outside publication selection.
"""
import argparse,hashlib,json,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
from .research_context import lookup
from .research_review import read_records,require_review_complete

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'research/replication_first'


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def local_path(root,name):
    p=(root/name).resolve()
    if not p.is_relative_to(root.resolve()):raise ValueError('Path must stay inside workspace')
    return p


def compact_result(result):
    keys=('status','months','effect_months','strategy_months','gate','historical_gate','effect_gate',
          'sharpe_gate','R2OS','annualized_sharpes','validated_strategy','leaderboard_admission','orders_placed')
    out={k:result[k] for k in keys if k in result}
    for name in ('historical','later','author_output_comparison'):
        if isinstance(result.get(name),dict):
            out[name]={k:v for k,v in result[name].items() if k in keys or k.endswith('_gate')}
    return out


def source_fingerprint(url,access_revision='unchanged'):
    return hashlib.sha256((url+'\n'+access_revision).encode()).hexdigest()


def search_cache(root,query,result_file=None,revision='unchanged'):
    cache=root/'research/data/search_cache';key='search:'+query.strip()
    if not query.strip():raise ValueError('Nonempty search query required')
    if result_file:
        # Caller saves the observed tool result locally; no fresh search is made.
        result=json.loads(local_path(root,result_file).read_text(encoding='utf-8'))
        save_attempt(cache,key,result,revision,retry_days=30)
        return {'status':'search_result_cached','query':query,'cache_key':source_fingerprint(key,revision)}
    prior=cached_attempt(cache,key,revision)
    if not prior:return {'status':'cache_miss','query':query}
    rendered=json.dumps(prior['result'],ensure_ascii=False)
    return {'status':'cached_search_result','query':query,'summary':rendered[:2000],
            'truncated':len(rendered)>2000,'full_local_record':str((cache/(source_fingerprint(key,revision)+'.json')).relative_to(root))}


def cached_attempt(cache,url,access_revision='unchanged',now=None):
    p=cache/(source_fingerprint(url,access_revision)+'.json')
    if not p.exists():return None
    item=json.loads(p.read_text(encoding='utf-8'));now=time.time() if now is None else now
    return item if now<item['retry_after_epoch'] else None


def save_attempt(cache,url,result,access_revision='unchanged',retry_days=7,now=None):
    cache.mkdir(parents=True,exist_ok=True);now=time.time() if now is None else now
    item={'recorded_epoch':now,'retry_after_epoch':now+86400*retry_days,'result':result}
    (cache/(source_fingerprint(url,access_revision)+'.json')).write_text(json.dumps(item),encoding='utf-8')


def fetch_cached(root,paper_id,access_revision='unchanged'):
    """Cache paper access outcomes; keep archive material and failures local."""
    mandate=json.loads((root/'research/replication_first/RESEARCH_MANDATE.json').read_text(encoding='utf-8'))
    if mandate.get('autonomous_run_status')!='active_until_user_pause_or_stop':return {'status':'paused_no_fetch'}
    require_review_complete(root/'research/replication_first',read_records(root/'research/replication_first/cycles.jsonl'))
    records=json.loads((root/'research/catalog_metadata.json').read_text(encoding='utf-8'))
    record=next(r for r in records if r.get('id')==paper_id)
    # Any declared URL/metadata/access change creates a new cache key.
    metadata_hash=hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()
    key='paper:'+paper_id+':'+metadata_hash;cache=root/'research/data/source_attempt_cache'
    previous=cached_attempt(cache,key,access_revision)
    out=root/'research/fulltext';pdf=out/(paper_id+'.pdf');text=out/(paper_id+'.txt')
    if previous:
        saved=previous['result']
        if not saved.get('full_text_accessible'):
            return {'status':'cached_access_failure','id':paper_id,'retry_after_epoch':previous['retry_after_epoch'],'note':'Retry only after expiry or documented source/access revision'}
        if pdf.is_file() and text.is_file() and digest(pdf)==saved['pdf_sha256']:
            return {'status':'cached_verified_source','id':paper_id,'pages':saved.get('pages'),'pdf_sha256':saved['pdf_sha256']}
    from .sources import fetch_paper
    result=fetch_paper(record)
    save_attempt(cache,key,result,access_revision,retry_days=30 if result.get('full_text_accessible') else 7)
    return {'status':'source_retrieved' if result.get('full_text_accessible') else 'access_failed_cached','id':paper_id,
            'pages':result.get('pages'),'attempts_count':len(result.get('attempts',[])),
            'local_details':'research/data/source_attempt_cache'}


def paper_record(root,query,field=None):
    records=lookup(root,query)
    ids={r['id'] for r in records if r.get('id')}
    ids.update(r['canonical_paper_id'] for r in records if r.get('canonical_paper_id'))
    evidence=[]
    queue=json.loads((root/'research/replication_first/paper_queue.json').read_text(encoding='utf-8'))
    for v in queue.values():
        if isinstance(v,list):
            for r in v:
                if isinstance(r,dict) and r.get('id') in ids:evidence.extend(r.get('evidence',[]))
    result={'identity':records,'evidence':list(dict.fromkeys(evidence)),
            'methods':[p for p in evidence if 'METHOD' in p or 'registration.json' in p],
            'results':[p for p in evidence if p.endswith('results.json')],
            'unresolved':[p for p in evidence if any(s in p for s in ('ERRATA','DISPOSITION','ACCESS','quality'))]}
    packets=root/'research/replication_first/PAPER_RECORDS.json'
    if packets.exists():
        result['structured_records']=[r for r in json.loads(packets.read_text(encoding='utf-8')) if r['canonical_id'] in ids or ids.intersection(r.get('aliases',[]))]
    if field:
        if field not in result:raise ValueError('Unknown paper-record field')
        return {field:result[field]}
    return result


def preflight(root,manifest,execution=False):
    base=root/'research/replication_first';m=json.loads(local_path(root,manifest).read_text(encoding='utf-8'))
    errors=[];warnings=[]
    registration=local_path(root,m['registration'])
    if not registration.is_file() or digest(registration)!=m['registration_sha256']:errors.append('Registration missing or changed')
    if not m.get('inputs'):errors.append('No pinned inputs')
    for name,h in m.get('inputs',{}).items():
        p=local_path(root,name)
        if not p.is_file() or digest(p)!=h:errors.append('Missing/changed input: '+name)
    if not m.get('code'):errors.append('No frozen code hashes')
    for name,h in m.get('code',{}).items():
        p=local_path(root,name)
        if not p.is_file() or digest(p)!=h:errors.append('Missing/changed code: '+name)
    if m.get('mode')!='offline':errors.append('Unified runner supports offline research only; orders require separate validated execution')
    if not m.get('tests') or not all(isinstance(t,str) and t.startswith('tests.') for t in m['tests']):errors.append('Explicit test modules required')
    if not isinstance(m.get('runner'),str) or not m['runner'].startswith('researchlab.'):errors.append('Research module required')
    coverage=m.get('coverage',{})
    if coverage.get('reviewed') is not True:errors.append('Coverage/power/regime precheck not documented')
    if coverage.get('power_status') not in ('measured_adequate','underpowered','not_established'):errors.append('Power status must be explicit')
    if coverage.get('power_status')!='measured_adequate':warnings.append('Power not established: do not interpret uncertainty as absence of effect')
    if coverage.get('data_end','')>'2023-12-31' or not coverage.get('data_end'):errors.append('Safe source endpoint must be documented through at most2023')
    if not coverage.get('limitations') or not coverage.get('regime_coverage'):errors.append('State coverage limitations and relevant event/regime coverage')
    result_path=local_path(root,m['results'])
    if result_path.exists():errors.append('Completed results exist: inspect/reuse; do not rerun')
    if execution:
        mandate=json.loads((base/'RESEARCH_MANDATE.json').read_text(encoding='utf-8'))
        if mandate.get('autonomous_run_status')!='active_until_user_pause_or_stop':errors.append('Research is paused/stopped; explicit resume required')
        try:require_review_complete(base,read_records(base/'cycles.jsonl'))
        except ValueError as e:errors.append(str(e))
    return m,{'ready':not errors,'errors':errors,'warnings':warnings,
              'coverage_note':'Declared coverage metadata is a prerequisite check, not independent proof of input fidelity or power'}


def run(root,manifest):
    m,check=preflight(root,manifest,execution=True)
    if not check['ready']:return {'status':'blocked_before_execution',**check}
    key=digest(local_path(root,manifest))[:20];out=root/'research/data/pipeline_runs'/key
    out.mkdir(parents=True,exist_ok=True)
    # Exclusive marker prevents concurrent or accidental repeat execution.
    marker=out/'run.json'
    state={'status':'started','manifest':manifest,'started_utc':datetime.now(timezone.utc).isoformat()}
    try:
        with marker.open('x',encoding='utf-8') as f:json.dump(state,f)
    except FileExistsError:return {'status':'existing_run_not_restarted','record':str(marker.relative_to(root))}
    start=time.monotonic();status='failed';exception=None
    try:
        with (out/'tests.log').open('w',encoding='utf-8') as log:
            subprocess.run([sys.executable,'-m','unittest',*m['tests'],'-q'],cwd=root,stdout=log,stderr=subprocess.STDOUT,check=True)
        _,recheck=preflight(root,manifest,execution=True)
        if not recheck['ready']:raise ValueError('Inputs, authorization or review state changed after tests; inspect preflight')
        with (out/'experiment.log').open('w',encoding='utf-8') as log:
            subprocess.run([sys.executable,'-m',m['runner']],cwd=root,stdout=log,stderr=subprocess.STDOUT,check=True)
        if local_path(root,m['results']).is_file():status='completed'
        else:exception='Runner terminated without expected results; inspect its completion/diagnostic file before deciding next action'
    except subprocess.CalledProcessError as e:exception=f'Process exited with code {e.returncode}; inspect local logs'
    except ValueError as e:exception=str(e)
    finally:
        state.update(status=status,elapsed_seconds=round(time.monotonic()-start,3),exception=exception)
        marker.write_text(json.dumps(state,indent=2),encoding='utf-8')
    result={'status':status,'elapsed_seconds':state['elapsed_seconds'],'logs':str(out.relative_to(root)),'exception':exception}
    if status=='completed':result['summary']=compact_result(json.loads(local_path(root,m['results']).read_text(encoding='utf-8')))
    # Actual per-run token counts are unavailable here; never manufacture them.
    metrics=root/'research/data/pipeline_metrics.jsonl'
    with metrics.open('a',encoding='utf-8') as f:f.write(json.dumps({**state,'input_tokens':None,'output_tokens':None,'reasoning_tokens':None})+'\n')
    return result


def scorecard(root):
    base=root/'research/replication_first';cycles=read_records(base/'cycles.jsonl')
    reviews=read_records(base/'research_reviews.jsonl');last=reviews[-1]['through_cycle'] if reviews else 315
    recent=[r for r in cycles if r['cycle']>last]
    return {'through_cycle':cycles[-1]['cycle'] if cycles else None,'cycles_since_review':len(recent),
            'findings':[{'cycle':r['cycle'],'finding':r['findings'][:700]} for r in recent[-3:]],
            'defects':'Review source definitions, code, chronology, benchmarks and trial accounting; record evidence.',
            'calibration':'Record measured null/power diagnostics or explicitly not measured; no inference from bootstrap path count.',
            'retest_decisions':'List specific defect, affected positives/negatives/near misses and linked preregistration, or justified no retest.',
            'next_actions':'Record adaptations or no-change rationale, authorization state and next experiment.',
            'usage':'Per-experiment LLM token breakdown unavailable unless supplied from actual usage records; numerical runtime is not model-token usage.'}


def usage_report(root):
    runs=read_records(root/'research/data/pipeline_metrics.jsonl')
    # Optional actual usage exports: totals must identify source and outcome.
    usage=read_records(root/'research/data/actual_model_usage.jsonl')
    known=[r for r in usage if r.get('source') and isinstance(r.get('total_tokens'),int) and r['total_tokens']>=0]
    total=sum(r['total_tokens'] for r in known)
    outcomes={r['outcome_id'] for r in known if r.get('outcome_id') and r.get('outcome_type') in ('completed_investigation','resolved_blocker')}
    return {'runner_attempts':len(runs),'runner_completions':sum(r.get('status')=='completed' for r in runs),
            'actual_usage_records':len(known),'recorded_tokens':total if known else None,
            'useful_outcomes_with_usage':len(outcomes),
            'recorded_tokens_per_useful_outcome':total/len(outcomes) if outcomes else None,
            'limitation':'Only supplied actual usage records are counted; this is not total account billing or a causal savings estimate. A completed runner is not necessarily a completed investigation.'}


def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('paper');a.add_argument('query');a.add_argument('--field')
    a=sub.add_parser('fetch');a.add_argument('paper_id');a.add_argument('--access-revision',default='unchanged')
    a=sub.add_parser('search-cache');a.add_argument('query');a.add_argument('--result-file');a.add_argument('--revision',default='unchanged')
    for name in ('preflight','run'):sub.add_parser(name).add_argument('manifest')
    sub.add_parser('scorecard')
    sub.add_parser('usage')
    sub.add_parser('inspect').add_argument('results')
    args=p.parse_args()
    if args.action=='paper':result=paper_record(ROOT,args.query,args.field)
    elif args.action=='fetch':result=fetch_cached(ROOT,args.paper_id,args.access_revision)
    elif args.action=='search-cache':result=search_cache(ROOT,args.query,args.result_file,args.revision)
    elif args.action=='preflight':result=preflight(ROOT,args.manifest)[1]
    elif args.action=='run':result=run(ROOT,args.manifest)
    elif args.action=='inspect':result=compact_result(json.loads(local_path(ROOT,args.results).read_text(encoding='utf-8')))
    elif args.action=='usage':result=usage_report(ROOT)
    else:result=scorecard(ROOT)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
