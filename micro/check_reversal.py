"""Independent ranking and missing-outcome checks for stock reversal."""
import stock_reversal as sr
import itertools
import statistics
import json
import numpy as np


def brute(x,b,y):
    def rank(z):
        return [sum(a<t for a in z)+.5*z.count(t) for t in z]
    def rho(a):
        return statistics.correlation(rank(a),rank(y))
    return np.array([rho(x),rho(x)-rho(b)])


def controls():
    x=[1,2,3,3,5,6]
    b=[6,3,4,3,1,5]
    for a,c in itertools.combinations(range(6),2):
        y=[1,2,3,2,4,5]
        y[a]=y[c]=None
        obs,lo,hi=sr.compare(x,b,y)
        clean=[r for r in zip(x,b,y) if r[-1] is not None]
        np.testing.assert_allclose(obs,brute(*zip(*clean)),atol=1e-12)
        for u,v in itertools.product(range(7),repeat=2):
            y[a],y[c]=u,v
            actual=brute(x,b,y)
            assert (lo<=actual+1e-12).all() and (hi>=actual-1e-12).all()
    days=[str(i).zfill(2) for i in range(30)]
    bars={"A":{d:dict(c=i+5,o=i+5,v=1) for i,d in enumerate(days)}}
    first=sr.signals(20,days,bars,["A"],{})
    bars["A"]["21"]["c"]=1e5
    assert first==sr.signals(20,days,bars,["A"],{"A":[("21","21","split")]})
    cash={"A":{"21":50,"22":.5,"26":1}}
    y,reason=sr.outcome("A","21","26",bars,cash,{})
    assert reason=="observed" and abs(y-((31+1.5)/26-1))<1e-12
    assert sr.outcome("A","21","26",bars,cash,{"A":[("22","22","split")]})[0] is None
    bars["A"]["26"]["v"]=0
    assert sr.outcome("A","21","26",bars,cash,{})==(None,"exit")


def verify(repaired=False):
    controls()
    result=sr.run(repaired)
    original=sr.compare
    def checked(x,b,y):
        out=original(x,b,y)
        clean=[r for r in zip(x,b,y) if r[-1] is not None]
        if len(x)<100:
            np.testing.assert_allclose(out[0],brute(*zip(*clean)),atol=1e-12)
        return out
    sr.compare=checked
    try:
        assert result==sr.run(repaired)
    finally:
        sr.compare=original
    path=sr.HERE/("stock_reversal_repaired.json" if repaired else "stock_reversal_result.json")
    if path.exists():
        assert json.loads(path.read_text())==result
    else:
        path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("735 tied and untied completions, independent sector ranks and replay passed")
    print(result["tests"]["h5_step5"])


if __name__=="__main__":
    import sys
    if "--fetch-successors" in sys.argv:
        sr.reconcile(sr.coverage.load()[3],True)
    verify()
    verify(True)
