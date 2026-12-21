import importlib.util
import json
from collections import Counter
import range_2022_source as prior
import source_intake as intake
from publish_result import publish
from range_2022_source import tr


def adapter():
    spec=importlib.util.spec_from_file_location('history_2021',prior.__file__)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    inv=json.loads((tr.HERE/'roster_inventory_result.json').read_text())
    item=inv['years']['2021']
    mod.SHA=item['sha']
    mod.HASH=item['digest']
    for x,end in [(mod.src,'2021-12-31'),(mod.actions,'2022-03-31')]:
        x.FIRST='2020-01-02'
        x.LAST=end
        x.ASOF='2020-08-24'
        x.ROOT=mod.original.ROOT.parent/'stock_2021'
    return mod


def run():
    check=tr.idle_check()
    check()
    mod=adapter()
    if not (mod.src.ROOT/'roster.csv').exists():
        inv=json.loads((tr.HERE/'roster_inventory_result.json').read_text())
        intake.recheck(inv)
    sectors,days,bars,events,pin=mod.load(check,True)
    assert days[0]=='2020-01-02' and days[-1]=='2021-12-31'
    renames=[e for (k,_),e in events.items() if k=='name_changes' and
             e['old_symbol'] in sectors and mod.src.ASOF<e['process_date']<=mod.src.LAST]
    out={}
    for year in ('2020','2021'):
        check()
        dates=[d for d in days if d.startswith(year)]
        counts=[sum(bool(mod.coverage.usable(b.get(d))) for d in dates) for b in bars.values()]
        out[year]=dict(days=len(dates),full=counts.count(len(dates)),absent=counts.count(0),
                       at_least_95pct=sum(n>=.95*len(dates) for n in counts),usable=sum(counts))
    check()
    publish(tr.HERE/'coverage_2021_result.json',dict(pin=pin,years=out,roster=len(sectors),
        actions=dict(Counter(k for k,_ in events)),renames=len(renames),
        same_identifier=sum(bool(e.get('old_cusip')) and e['old_cusip']==e.get('new_cusip') for e in renames),
        promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
