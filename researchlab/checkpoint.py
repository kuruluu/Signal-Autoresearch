"""Publish only explicitly selected code, registrations and aggregate findings."""
import argparse,json,os,subprocess
from pathlib import Path
from paperlab.credentials import read_credentials

ROOT=Path(__file__).resolve().parents[1]
ROOT_FILES={'.gitignore','README.md','SIGNAL_RESEARCH_HANDOFF.txt','SIGNAL_SIMILARITIES.txt',
            'config.json','pyproject.toml','research.ps1','run.ps1'}
RESEARCH_FILES={'research/README.md','research/observed_periods.json','research/protocol.json',
                *{'research/replication_first/commodity_currency_audit/' + name for name in (
                    'DBB_ISSUER_AUDIT.txt','DBB_RECONCILIATION.json','INPUT_QUALITY.json',
                    'INPUT_AUDIT.txt','FORECAST_RESULTS.json','FORECAST_FINDINGS.txt')},
                'research/replication_first/dividend_month_audit/VINTAGE_COVERAGE.json',
                'research/replication_first/ramadan_audit/FUND_COVERAGE.json',
                *{'research/replication_first/vix_slope_audit/' + name for name in (
                    'SOURCE_COVERAGE.json','ALIGNMENT_AUDIT.txt','FUND_COVERAGE.json',
                    'QUOTE_PILOT.json','TRANSFER_REGISTRATION.txt','INPUT_QUALITY.json',
                    'TRANSFER_RESULTS.json','TRANSFER_FINDINGS.txt','VERIFICATION.json')},
                *{'research/replication_first/treasury_purchase_flow_audit/' + name for name in (
                    'OPERATION_COVERAGE.json','SCHEDULE_COVERAGE.json','SCHEDULE_AUDIT.txt',
                    'DISCLOSURE_COVERAGE.json')},
                *{'research/replication_first/btc_hourly_predictability_audit/' + name for name in (
                    'DATA_COVERAGE.json','ALIGNMENT_AUDIT.txt','INPUT_QUALITY.json',
                    'BAR_ALIGNMENT_CHECK.json','VERIFICATION.json')},
                *{'research/replication_first/baltic_dry_equity_audit/' + name for name in (
                    'DATA_COVERAGE.json','TIMING_COVERAGE.json','INPUT_QUALITY.json','VERIFICATION.json')},
                *{f'research/replication_first/{directory}/' + name
                  for directory in ('fx_fixing_audit','fx_fixing_post_london_audit') for name in (
                    'TICK_PILOT.json','CLOCK_AUDIT.txt','CLOCK_COVERAGE.json','DENSITY_FINDINGS.txt',
                    'SOURCE_GAP_AUDIT.json','INPUT_QUALITY.json','VERIFICATION.json')},
                'research/replication_first/macro_release_audit/RELEASE_DATES.txt',
                'research/replication_first/muni_cef_january_audit/roster_screen.json',
                'research/replication_first/muni_cef_january_audit/ACTION_AUDIT.txt',
                'research/replication_first/soy_wasde_audit/calendar_quality.json',
                *{'research/replication_first/cot_hedging_pressure_audit/' + name for name in (
                    'ACCESS_PLAN.txt','RELEASE_COVERAGE.txt','WTI_TRANSFER.txt','ANNUAL_COVERAGE.json',
                    'API_DATE_COVERAGE.json','USO_ACCESS.txt','USO_PRICE_COVERAGE.json',
                    'EARLY_USO_COVERAGE.json','VINTAGE_PROBE.txt','EXPLORATORY_REGISTRATION.txt',
                    'EXCEPTION_FREEZE.txt','EXPLORATORY_RESULTS.json')},
                'research/replication_first/fallen_angel_audit/INDEX_ACCESS.txt',
                *{'research/replication_first/activist_13d_audit/' + name for name in (
                    'ROSTER.txt','METADATA_QUALITY.json','SUBJECT_QUALITY.json','SUBJECT_AUDIT.txt',
                    'IDENTIFIER_AUDIT.txt','HISTORICAL_PRICE_COVERAGE.json','PRICE_ACCESS.txt',
                    'MAPPING_QUALITY.json','MAPPING_AUDIT.txt','PRICE_INPUT_QUALITY.json',
                    'PRICE_INPUT_AUDIT.txt','ACTION_QUALITY.json','ENTITLEMENT_QUALITY.json',
                    'ENTITLEMENT_AUDIT.txt','EVENT_MANIFEST.json')},
                *{'research/replication_first/leveraged_rebalance_audit/' + name for name in (
                    'ARCHIVE_PROBE.json','ARCHIVE_QUALITY.json','SPLIT_QUALITY.json',
                    'SHARE_AUDIT.txt','INPUT_QUALITY.json','INPUT_AUDIT.txt')},
                *{'research/replication_first/variance_premium_audit/' + name for name in (
                    'AUTHOR_DATA_QUALITY.json','MODERN_ACCESS.txt','MODERN_COVERAGE.json',
                    'MODERN_REGISTRATION.txt','MODERN_INPUT_QUALITY.json','MODERN_RESULTS.json',
                    'MODERN_VERIFICATION.json')},
                *{'research/replication_first/gold_safe_haven_audit/' + name for name in (
                    'DATA_COVERAGE.json','DIVIDEND_PROBE.json','DIVIDEND_LEDGER.json',
                    'DIVIDEND_AUDIT.txt','INPUT_QUALITY.json')},
                *{'research/replication_first/short_volume_audit/' + name for name in (
                    'FILE_PROBE.json','VOLUME_QUALITY.json','PRICE_QUALITY.json','PRICE_AUDIT.txt',
                    'ENTITLEMENT_AUDIT.txt','ACTION_AUDIT.txt')},
                *{'research/replication_first/sunshine_audit/' + name for name in (
                    'QUALITY_PROBE.json','RAW_COVERAGE.json','PROXY_COVERAGE.json',
                    'PROXY_AUDIT.txt','INPUT_QUALITY.json')},
                *{'research/replication_first/friday_earnings_audit/' + name for name in (
                    'IDENTIFIER_AUDIT.txt','ROSTER_ACCESS.txt','PILOT_ROSTER.txt',
                    'PILOT_COVERAGE.json','FRIDAY_VALIDATION.txt','NEWS_COVERAGE.json')},
                *{'research/replication_first/inside_routine_audit/' + name for name in (
                    'ISSUER_MAP_AUDIT.txt','PAIR_COVERAGE.txt','MATCH_AUDIT.txt',
                    'identifier_quality.json','event_quality.json','market_quality.json')}}
OWN_RECORDS={'registration.json','results.json','result.json','completion.json','INTERPRETATION.txt',
             'DISPOSITION.txt','AUDIT.txt','METHOD_AUDIT.txt','TARGETS.txt','PREDICTOR_AUDIT.txt',
             'ABORTED_INPUT_CHECK.txt','CONTROL_TIMING.txt','ACCESS_AUDIT.txt','INPUT_RECOVERY.txt',
             'RETURN_INPUT_AUDIT.txt','INPUT_ALTERNATIVE_AUDIT.txt','ERRATA.txt','analysis_freeze.json','quality_summary.json',
             'registration_addendum.json','REGISTRATION.txt','RESULTS.json','VERIFICATION.txt'}


def allowed(path):
    rel=path.relative_to(ROOT).as_posix()
    if rel in ROOT_FILES or rel in RESEARCH_FILES:return True
    if rel.startswith(('paperlab/','researchlab/','tests/')):
        return path.suffix=='.py' and '__pycache__' not in path.parts
    if rel.startswith('research/replication_first/'):
        if path.parent==ROOT/'research/replication_first':
            return path.suffix in ('.txt','.md','.json','.jsonl')
        return path.name in OWN_RECORDS
    return False


def selected():
    files=sorted(p for p in ROOT.rglob('*') if p.is_file() and allowed(p))
    # Match real locally configured secrets without ever printing their values.
    secrets=[s.encode() for s in read_credentials().values() if s and len(s)>=8]
    for path in files:
        raw=path.read_bytes()
        if any(secret in raw for secret in secrets):
            raise ValueError('Credential detected in selected checkpoint file: '+str(path.relative_to(ROOT)))
    return files


def autonomous_commit_env():
    """Use the repository owner's configured identity, as requested by the user."""
    env=os.environ.copy()
    identity={key:subprocess.check_output(
        ['git','config','--local','--get',f'user.{key}'],cwd=ROOT,
        text=True).strip() for key in ('name','email')}
    if not all(identity.values()):
        raise ValueError('Repository-local Git author name and email are required')
    for role in ('AUTHOR','COMMITTER'):
        env[f'GIT_{role}_NAME']=identity['name']
        env[f'GIT_{role}_EMAIL']=identity['email']
    return env


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--commit',action='store_true')
    parser.add_argument('--push',action='store_true');parser.add_argument('--message',default='Record notable research progress')
    args=parser.parse_args();files=selected()
    print(json.dumps({'selected_files':len(files),'excluded':'Credentials, raw market observations, third-party papers/text, account logs, binaries and downloaded archives'},indent=2))
    if not args.commit:return
    # Feed literal, NUL-delimited paths on stdin to avoid Windows' command-line limit.
    paths=b''.join(str(p.relative_to(ROOT)).encode('utf-8')+b'\0' for p in files)
    subprocess.run(['git','--literal-pathspecs','add','--pathspec-from-file=-','--pathspec-file-nul'],
                   input=paths,cwd=ROOT,check=True)
    staged=subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=ROOT).decode().split('\0')
    if any(not allowed(ROOT/p) for p in staged if p):raise ValueError('Unapproved staged file; inspect index before committing')
    changed=subprocess.run(['git','diff','--cached','--quiet'],cwd=ROOT).returncode
    if changed:subprocess.run(['git','commit','-m',args.message],cwd=ROOT,check=True,
                              env=autonomous_commit_env())
    else:print('No checkpoint changes.')
    if args.push:
        remote=subprocess.check_output(['git','remote','get-url','origin'],cwd=ROOT).decode().strip()
        if remote not in ('https://github.com/kuruluu/Signal-Autoresearch.git','git@github.com:kuruluu/Signal-Autoresearch.git'):
            raise ValueError('Expected authorized kuruluu/Signal-Autoresearch remote')
        subprocess.run(['git','push','-u','origin','HEAD'],cwd=ROOT,check=True)


if __name__=='__main__':main()

