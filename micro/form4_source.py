"""Local SEC mirror. No market labels or network access."""
from collections import Counter,defaultdict
from datetime import datetime
from pathlib import Path
import json
import re
import sys
from source_intake import HERE,digest
import range_2022_source as cohorts

ROOT=Path('research/replication_first/inside_routine_audit')
CACHE=HERE/'state/form4_05.json'

def date(value):
    return datetime.strptime(value,'%d-%b-%Y').date()

def extract(check):
    sys.path.append(str(Path('.research-deps').resolve()))
    import pyarrow as pa
    import pyarrow.parquet as pq
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    links=json.loads((ROOT/'insider_raw_identifier_map.json').read_text())
    counts=Counter(int(k) for item in links for k in item['cik_candidates'])
    valid={int(r['cik_candidates'][0]) for r in links if len(r['cik_candidates'])==1 and counts[int(r['cik_candidates'][0])]==1}
    summary=json.loads((ROOT/'quality_summary.json').read_text())
    expected={x['quarter']:x['rows'] for x in summary['quarters']}
    pins={'map':digest(links),'summary':digest(summary)}
    events=set()
    stats=Counter()
    for y,roster in [(2022,cohorts.roster(False)),(2023,cohorts.original.roster())]:
        for q in range(1,5):
            prefix=f'{y}q{q}'
            def rows(name):
                path=ROOT/'insider_raw_quarters'/f'{prefix}_{name}.parquet'
                pins[path.name]=digest(path.read_bytes())
                file=pq.ParquetFile(path)
                assert file.metadata.num_rows==expected[prefix][name]
                for batch in file.iter_batches(batch_size=4096,use_threads=False):
                    check()
                    yield from batch.to_pylist()
            forms={}
            for r in rows('submission'):
                symbol=r['ISSUERTRADINGSYMBOL'] or ''
                if r['DOCUMENT_TYPE']!='4' or symbol not in roster or not re.fullmatch('[A-Z]+',symbol):
                    continue
                cik=int(r['ISSUERCIK'] or 0)
                if cik in valid:
                    forms[r['ACCESSION_NUMBER']]=(date(r['FILING_DATE']),symbol,cik)
            owners=defaultdict(set)
            for r in rows('reportingowner'):
                key=r['ACCESSION_NUMBER']
                if key in forms and r['RPTOWNERCIK']:
                    owners[key].add((r['RPTOWNERCIK'],r['RPTOWNER_RELATIONSHIP'] or ''))
            for r in rows('nonderiv_trans'):
                k=r['ACCESSION_NUMBER']
                if k not in forms or r['TRANS_CODE']!='P' or r['TRANS_ACQUIRED_DISP_CD']!='A':
                    continue
                stats['purchase_rows']+=1
                if len(owners[k])!=1 or not re.search('director|officer',next(iter(owners[k]))[1],re.I):
                    continue
                if str(r['EQUITY_SWAP_INVOLVED'])!='0' or r['DIRECT_INDIRECT_OWNERSHIP']!='D':
                    continue
                if not re.search(r'common|ordinary',r['SECURITY_TITLE'] or '',re.I):
                    continue
                if not all(float(r[x] or 0)>0 for x in ('TRANS_SHARES','TRANS_PRICEPERSHARE')):
                    continue
                d,s,cik=forms[k]
                assert d.year==y
                if r['TRANS_DATE'] and 0<=(d-date(r['TRANS_DATE'])).days<=7:
                    events.add((str(d),s,cik))
    return dict(pins=pins,events=sorted(events),stats=stats)

if __name__=='__main__':
    import translation
    check=translation.idle_check()
    check()
    result=extract(check)
    for year in ('2022','2023'):
        subset=[r for r in result['events'] if r[0].startswith(year)]
        print(year,len(subset),len(set(r[2] for r in subset)),len(set(r[0] for r in subset)))
    print(digest(result),result['stats'])
    check()
    if CACHE.exists():
        assert digest(json.loads(CACHE.read_text()))==digest(result)
    else:
        with CACHE.open('x') as f:
            json.dump(result,f)
