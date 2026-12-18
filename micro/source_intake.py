"""Codex-operated public metadata search and static inspection. No credentials."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
import urllib.request as http

HERE=Path(__file__).resolve().parent
GH='https://api.github.com'
CR='https://api.crossref.org/works'
QUERIES=['technical analysis language:R','volatility models arch','portfolio optimization',
         'backtesting python','stock forecasting','algorithmic trading']
PAPERS=['volatility estimation high low open close drift','heterogeneous autoregressive realized volatility',
        'liquidity ETF forecasting trading costs','stock return cross sectional forecasting']


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(obj):
    return hashlib.sha256(obj if isinstance(obj,bytes) else json.dumps(obj,sort_keys=True,ensure_ascii=True).encode()).hexdigest()


def fetch(url,raw=False):
    if not url.startswith((GH+'/',CR,'https://raw.githubusercontent.com/')):
        raise ValueError('unapproved origin')
    with http.urlopen(http.Request(url,headers={'User-Agent':'SignalResearchMetadata/1.0','Cache-Control':'no-cache'}),timeout=20) as res:
        data=res.read(2000001)
    if len(data)>2000000:
        raise ValueError('oversized response')
    return data if raw else json.loads(data)


def search():
    out={'utc':now(),'queries':{},'blocked':{}}
    for q in QUERIES+PAPERS:
        try:
            if q in QUERIES:
                query=q+' stars:>=100 archived:false fork:false'
                items=fetch(GH+'/search/repositories?'+urlencode(dict(q=query,per_page=15)))['items']
                out['queries'][q]=[v['full_name'] for v in items if eligible(v)]
            else:
                items=fetch(CR+'?'+urlencode({'query.title':q,'rows':10,'select':'DOI,title'}))['message']['items']
                out['queries'][q]=[v['DOI'].lower() for v in items if v.get('DOI')]
        except Exception as exc:
            out['blocked'][q]=type(exc).__name__
    return out


def eligible(meta):
    stars=meta.get('stargazers_count')
    return type(stars) is int and stars>=100 and meta.get('archived') is False and meta.get('fork') is False


def verify(name):
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',name):
        raise ValueError('owner/name')
    m=fetch(GH+'/repos/'+name)
    if not eligible(m) or m['full_name']!=name or m['html_url']!='https://github.com/'+name:
        raise ValueError('ineligible or unverified repository')
    return dict(stars=m['stargazers_count'],utc=now(),id=m['id'],name=name,url=m['html_url'],
                branch=m['default_branch'],license=(m.get('license') or {}).get('spdx_id') or 'unknown')


def inspect(name,path):
    if not re.fullmatch(r'[\w./-]+\.(py|R|jl|m)',path) or '..' in path or re.search(r'(?i)fixture|dataset|202[45]|test[s]?/',path):
        raise ValueError('source code only')
    before=verify(name)
    entry=fetch(GH+'/repos/'+name+'/commits?'+urlencode(dict(path=path,sha=before['branch'],per_page=1)))[0]
    sha=entry['sha']
    if not re.fullmatch('[a-f0-9]{40}',sha):
        raise ValueError('commit')
    raw=fetch('https://raw.githubusercontent.com/'+name+'/'+sha+'/'+path,True)
    return dict(kind='repo',before=before,sha=sha,file=path,source_hash=digest(raw),
                permalink=before['url']+'/blob/'+sha+'/'+path,
                file_update=entry['commit']['committer']['date'],change=entry['commit']['message'].splitlines()[0][:120]),raw


def recheck(record):
    first=record['before']
    last=verify(first['name'])
    if any(first[k]!=last[k] for k in ('id','name','branch','license','url')) or first['stars']<100:
        raise ValueError('identity or eligibility changed')
    return dict(record,admission=last)


def paper(doi):
    doi=doi.lower()
    if not re.fullmatch(r'10\.\d+/[a-z0-9./_()-]+',doi):
        raise ValueError('DOI')
    m=fetch(CR+'/'+doi)['message']
    if m['DOI'].lower()!=doi:
        raise ValueError('DOI mismatch')
    return dict(kind='paper',doi=doi,url='https://doi.org/'+doi,title=m['title'][0],
                authors=[a.get('given','')+' '+a['family'] for a in m['author']],
                published=m['published']['date-parts'][0],version=m['type'],utc=now(),
                source_hash=digest(m),references=[r['DOI'].lower() for r in m.get('reference',[]) if 'DOI' in r])


if __name__=='__main__':
    if sys.argv[1:]==['search']:
        print(json.dumps(search(),indent=2))
    elif len(sys.argv)==4 and sys.argv[1]=='inspect':
        record,raw=inspect(*sys.argv[2:])
        print(json.dumps(record,indent=2))
    else:
        raise SystemExit('search | inspect OWNER/REPO FILE')
