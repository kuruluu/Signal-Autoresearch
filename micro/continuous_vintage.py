"""Check every revised label against the ex-date cash difference."""
import json
import math
import continuous_stock as study
import stock_vintage as vintage
import translation as tr


def run(check):
    study.controls()
    study.cm.controls()
    for replacement in ({},{"X":{"a":2.}}):
        try:
            vintage.additions({"X":{"a":1.}},replacement,"b")
        except ValueError:
            continue
        raise ValueError("mutation was accepted")
    old,new,full,delta=vintage.load(check)
    prior={}
    def store(s,a,b,y):
        assert (s,a,b) not in prior
        prior[s,a,b]=y
    base=study.score(old,check,observe=store)
    assert base==json.loads((tr.HERE/"continuous_stock_result.json").read_bytes())
    changes=[]
    def verify(s,a,b,y):
        previous=prior.pop((s,a,b))
        if y is None:
            assert previous is None
            return
        amount=sum(v for d,v in new[3].get(s,{}).items() if a<d<=b and (s,d) in delta)
        diff=amount/old[1][s][a]["o"]
        assert math.isclose(y-previous,diff,abs_tol=1e-12)
        if amount:
            changes.append((b,diff))
    corrected=study.score(new,check,observe=verify)
    assert not prior and corrected["stock_dates"]==base["stock_dates"]
    return dict(revisions=len(delta),affected=len(changes),
                mature_affected=sum(vintage.mature(b,old[0][-1]) for b,_ in changes),
                maximum_change=max((v for _,v in changes),default=0.),
                corrected=corrected,quarter=study.score(full,check,quarter=True),
                lag=study.score(full,check,quarter=True,margin=True),promotion=False)


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"continuous_vintage_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
