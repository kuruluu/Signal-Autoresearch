"""Match local ssrn-<abstract ID>.pdf files to the project or Crossref."""
import csv,json,re,hashlib,sys
from pathlib import Path
import paper_inbox as inbox
import source_intake as sources

def lookup(number):
    if not re.fullmatch('[0-9]{4,10}',number):
        raise ValueError('invalid abstract number')
    doi='10.2139/ssrn.'+number
    with (sources.HERE.parent/'research/papers.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if row['doi'].lower()==doi:
                return dict(title=row['title'],prior=row['id'],authors=row['authors'])
    for f in sorted(sources.HERE.glob('source_wave*.json')):
        for row in json.loads(f.read_text()).get('cards',[]):
            if row.get('doi','').lower()==doi:
                return dict(title=row['title'],prior=f.stem,authors=row['authors'])
    row=sources.paper(doi)
    return dict(title=row['title'],authors=row['authors'])

def prepare(f):
    if f.is_symlink() or f.parent.resolve()!=inbox.BOX.resolve() or f.stat().st_size>20000000:
        raise ValueError('invalid inbox file')
    n=re.fullmatch(r'ssrn-(\d{4,10})\.pdf',f.name).group(1)
    dest=f.with_suffix('.json')
    if dest.exists():
        return
    m=lookup(n)
    m.update(doi='10.2139/ssrn.'+n,ssrn=n,url='https://papers.ssrn.com/sol3/papers.cfm?abstract_id='+n,
             license='local personal research, reuse rights not verified',retrieved=sources.now(),
             sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    with dest.open('x') as s:
        json.dump(m,s,indent=2)

if __name__=='__main__':
    inbox.BOX.mkdir(exist_ok=True,parents=True)
    for f in inbox.BOX.glob('ssrn-*.pdf'):
        prepare(f)
    print('Metadata prepared. Run paper_inbox.py --scan with the worker paused.')
