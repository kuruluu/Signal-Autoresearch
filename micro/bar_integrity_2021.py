from identity_2021 import adapter,tr,json,publish,math,Counter


def run():
    check=tr.idle_check()
    check()
    mod=adapter()
    sectors,days,bars,events,pin=mod.load(check)
    ref=json.loads((tr.HERE/'identity_2021_result.json').read_text())
    assert pin==ref['source']
    issues=Counter()
    names=set()
    dates=set()
    counts=Counter()
    for s,b in bars.items():
        for d,r in b.items():
            bad=[k for k in ('o','h','l','c','v') if not math.isfinite(r[k]) or r[k]<=0]
            bad.extend(k+'-outside' for k in ('o','c') if not r['l']<=r[k]<=r['h'])
            if bad:
                names.add(s)
                dates.add(d)
                issues[d[:4]+' '+','.join(bad)]+=1
                counts[s]+=1
    print(issues,counts.most_common(5),len(names),len(dates))
    assert sum(issues.values())==ref['counts']['invalid_bars']
    check()
    publish(tr.HERE/'bar_integrity_2021_result.json',dict(issues=dict(issues),symbols=len(names),
        dates=len(dates),largest_symbol_count=max(counts.values()),promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
