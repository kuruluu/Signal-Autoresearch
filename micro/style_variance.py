"""Same forecast horizon and training calendar, two fixed panels."""
import json
import direction_transfer as dt
import sector_attribution as sa
import panel


def run(check):
    assert sa.run(check)==json.loads((sa.tr.HERE/"sector_attribution_result.json").read_bytes())
    style=dt.cohort()[0]
    bars=dt.warmup()
    for group in (dt.src.SYMBOLS[:5],dt.src.SYMBOLS[5:]):
        batch=dt.src.batch(group,"bars")[0]
        for s in group:
            bars[s].extend(batch[s])
    p,days,o,c,events,x,cash,spy=panel.panel()
    start=days.index(style[1][0])
    assert days[start:]==style[1]
    sector=(p,days[start:],o[start:],c[start:],events,{k:v[start:] for k,v in x.items()},cash[start:],spy)
    orig=p.load(panel.DATA/"p06_sector_feasibility_bars.json",panel.BARS)
    check()
    return dict(style=sa.run(check,(style,bars)),aligned_sector=sa.run(check,(sector,orig)))


if __name__=="__main__":
    result=run(sa.tr.idle_check())
    path=sa.tr.HERE/"style_variance_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for k,v in result.items():
        for j,r in v["scores"].items():
            d=v["attribution"][j]
            print(k,j,r["gain"],r["adjusted_p"],r["passes"],d["relative"]["gain"],d["lead"])
