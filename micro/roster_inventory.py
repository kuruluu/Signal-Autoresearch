"""Inventory only. No security values published."""
import csv
import source_intake as s
from publish_result import publish

NAME='datasets/s-and-p-500-companies'
FILE='data/constituents.csv'


def run():
    before=s.verify(NAME)
    out={}
    for year in range(2017,2022):
        q=s.urlencode(dict(path=FILE,until=f'{year-1}-12-28T23:59:59Z',per_page=1))
        commits=s.fetch(s.GH+'/repos/'+NAME+'/commits?'+q)
        if not commits:
            out[str(year)]={'status':'absent'}
            continue
        item=commits[0]
        stamp=item['commit']['committer']['date']
        assert int(stamp[:4])<year
        sha=item['sha']
        raw=s.fetch('https://raw.githubusercontent.com/'+NAME+'/'+sha+'/'+FILE,True)
        rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
        symbols={r.get('Symbol','') for r in rows}
        sectors={r.get('Sector','') for r in rows}
        out[str(year)]=dict(sha=sha,stamp=stamp,digest=s.digest(raw),count=len(rows),
            fields=list(rows[0]),unique=len(symbols),sectors=len(sectors),
            compatible=bool(len(rows)==len(symbols) and '' not in symbols|sectors and len(sectors)==11))
        print(year,stamp,len(rows),len(symbols),len(sectors),flush=True)
    record=s.recheck(dict(before=before,years=out,promotion=False))
    publish(s.HERE/'roster_inventory_result.json',record)


if __name__=='__main__':
    run()
