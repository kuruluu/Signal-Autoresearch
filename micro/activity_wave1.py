"""Fixed exploratory tests followed by bounded local design tasks."""
import json
import sqlite3
import numpy as np
import activity
import translation

HERE=translation.HERE
OUT=HERE/"activity_wave1_result.json"
SPEC="activity_wave1"


def matrices(check):
    days,t,x,y,spy=activity.inputs_for_study(check)
    price=np.array([spy["opens"][d] for d in days])
    cash=np.cumsum([spy["dividends"].get(d,0) for d in days])
    market=(price[1:]+np.diff(cash))/price[:-1]-1
    regime=np.array([market[i-20:i].std() for i in t])
    vol,move,volume,count=x.transpose(2,0,1)
    flag=(count>=np.log(1.5)).astype(float)
    base=np.concatenate([x[:,:,:3],np.broadcast_to(np.eye(9),(len(t),9,9)),
                         np.broadcast_to(regime[:,None,None],(*y.shape,1))],axis=2)
    features={
        "burst":flag,
        "relative_count":count-count.mean(1,keepdims=True),
        "small_trades":np.maximum(count-volume,0),
        "large_trades":np.maximum(volume-count,0),
        "quiet_burst":flag*(move<vol),
        "breadth":np.broadcast_to(flag.mean(1,keepdims=True),y.shape)}
    return t,y,base,features


def evaluate(check):
    t,y,base,features=matrices(check)
    def loss(a):
        pred=activity.forecast(a,abs(y))
        return ((abs(y[78:])-pred)**2).mean(1)
    baseline=loss(base)
    results={}
    for name,f in features.items():
        check()
        delta=(baseline-loss(np.dstack((base,f))))/baseline.mean()
        if not np.isfinite(delta).all():
            raise ValueError(name)
        results[name]=activity.describe(delta)
    check()
    return results


def register(results):
    with sqlite3.connect(HERE/"state/lab.db",timeout=15) as db:
        db.execute("begin immediate")
        for name,r in results.items():
            for kind,goal in [
                ("replicate","Design an independent falsification on a different liquid US ETF universe, specifying the required point-in-time data and a rejection rule."),
                ("risk","Design a cash-only risk sizing test against matched exposure, with lagged execution and 15bp per side costs. No directional claim.")]:
                key=f"D.{SPEC}.{name}.{kind}"
                packet=dict(parent=SPEC+"."+name,definition=DEFS[name],role=goal,
                    limitation="Exploratory, reused pre-2024 sector ETFs. No promotion or orders. Forecast absolute next-open to five sessions later total return. Controls: ticker, SPY volatility, ETF volatility, day move, share volume surprise.",
                    relative_MSE_reduction=r)
                raw=json.dumps(packet,allow_nan=False)
                db.execute("insert or ignore into tasks(id,priority,packet) values(?,20,?)",(key,raw))
                if db.execute("select packet from tasks where id=?",(key,)).fetchone()[0]!=raw:
                    raise ValueError("registration drift")


DEFS=dict(burst="Transactions >=150% of previous 20-session average",
    relative_count="Log transaction surprise relative to sector peer mean",
    small_trades="Positive excess log transaction surprise over log volume surprise",
    large_trades="Positive excess log volume surprise over log transaction surprise",
    quiet_burst="150% transaction burst and absolute day move below trailing 20-session volatility",
    breadth="Fraction of nine sectors above or at 150% transaction threshold")

if __name__=="__main__":
    import sys
    check=translation.idle_check()
    result=evaluate(check)
    if result!=evaluate(check):
        raise ValueError("replay mismatch")
    raw=json.dumps(result,indent=2,allow_nan=False)
    if OUT.exists() and json.loads(OUT.read_text())!=result:
        raise ValueError("frozen result drift")
    if not OUT.exists():
        OUT.write_text(raw+"\n")
    print(raw)
    if sys.argv[1:]==["--register"]:
        check()
        register(result)
