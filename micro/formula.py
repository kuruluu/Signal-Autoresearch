"""Closed JSON grammar. Clock units are exchange sessions at 20:00 ET."""
import hashlib
import json
import numpy as np

UNITS = {"close":"USD", "volume":"shares", "dollar":"USD/day"}
ALIASES = {"price":"close", "avg":"mean", "demean":"peer"}
WINDOW = {"lag","sum","mean","std","max"}
BINARY = {"diff","ratio","interaction"}


def ranks(x):
    a, b = x[..., :, None], x[..., None, :]
    return ((a>b).sum(-1) + .5*(a==b).sum(-1)) / x.shape[-1] - .5


def canonical(node, depth=0):
    if depth > 9:
        raise ValueError("depth")
    if type(node) is str:
        key = ALIASES.get(node,node)
        if key not in UNITS:
            raise ValueError("input")
        return key
    if type(node) is not list or not node or type(node[0]) is not str:
        raise ValueError("syntax")
    op = ALIASES.get(node[0],node[0])
    if op not in WINDOW | BINARY | {"peer","rank","clip","neg"} or len(node)!= (3 if op in WINDOW | BINARY else 2):
        raise ValueError("arity")
    x = canonical(node[1],depth+1)
    if op in WINDOW:
        n = node[2]
        if type(n) is not int or not 1<=n<=252 or (op=="std" and n<2):
            raise ValueError("window")
        return [op,x,n]
    if op in BINARY:
        y = canonical(node[2],depth+1)
        if op=="interaction":
            if any(type(t)!=list or t[0]!="rank" for t in (x,y)):
                raise ValueError("only centered rank interactions")
            x,y = sorted([x,y],key=str)
        return [op,x,y]
    if type(x)==list and x[0]==op:
        return x[1] if op=="neg" else x
    return [op,x]


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,allow_nan=False).encode()).hexdigest()


def identity(tree):
    x = canonical(tree)
    while isinstance(x,list) and x[0] in ("neg","rank","peer"):
        x = x[1]
    if isinstance(x,list) and x[0] in ("diff","ratio"):
        x = [x[0],*sorted(x[1:],key=str)]
    return digest(x)


def compute(tree, inputs, clocks):
    shape = inputs["close"].shape
    dates = np.broadcast_to(np.arange(shape[0])[:,None],shape)

    def visit(x):
        if isinstance(x,str):
            a,t = inputs[x], clocks[x]
            if a.shape!=shape or t.shape!=shape or not np.isfinite(a).all() or (a<=0).any():
                raise ValueError("missing or invalid field")
            if not np.array_equal(t,dates):
                raise ValueError("stale or late field")
            return a,t,UNITS[x],0
        op = x[0]
        a,t,u,w = visit(x[1])
        if op in WINDOW:
            n=x[2]
            k=n if op=="lag" else n-1
            if w+k>=len(a):
                raise ValueError("warmup")
            def trailing(z,method):
                if op=="lag":
                    return np.roll(z,k,axis=0)
                windows=np.lib.stride_tricks.sliding_window_view(z,n,axis=0)
                return np.pad(method(windows,axis=-1),((k,0),(0,0)))
            a,t,w=trailing(a,getattr(np,op,None)),trailing(t,np.max),w+k
        elif op in BINARY:
            b,s,v,h=visit(x[2])
            if u!=v:
                raise ValueError("units")
            t,w=np.maximum(t,s),max(w,h)
            if op=="diff":
                a=a-b
            elif op=="ratio":
                if (b[w:]<=0).any():
                    raise ValueError("denominator")
                a,u=np.divide(a,b,out=np.zeros_like(a,dtype=float),where=b>0),"scalar"
            else:
                a=a*b
        elif op in ("rank","peer"):
            t=np.broadcast_to(t.max(1,keepdims=True),shape)
            if op=="rank":
                a,u=ranks(a),"scalar"
            else:
                a=a-a.mean(1,keepdims=True)
        elif op=="neg":
            a=-a
        else:
            if u!="scalar":
                raise ValueError("clip")
            a=a.clip(-1,1)
        if not np.isfinite(a[w:]).all() or (t[w:]>dates[w:]).any():
            raise ValueError("unavailable")
        return a,t,u,w

    with np.errstate(over="raise",invalid="raise"):
        a,t,u,w=visit(canonical(tree))
    if u!="scalar":
        raise ValueError("dimensioned score")
    a=a.astype(float)
    a[:w]=np.nan
    return a,t,w


def expression(kind):
    def relative(n):
        return ["ratio","close",["lag","close",n]]
    risk=["std",relative(1),20]
    surprise=["peer",relative(5)]
    skip=["ratio",["lag","close",21],["lag","close",126]]
    volume=["ratio","dollar",["mean","dollar",20]]
    def cross(a,b):
        return ["interaction",["rank",a],["rank",b]]
    return {"high":["ratio","close",["max","close",252]],"skip":skip,
              "intermediate12":["ratio",["lag","close",126],["lag","close",252]],
              "day_reversal":relative(1),"defensive60":["std",relative(1),60],
            "momentum":relative(126),"reversal":["neg",surprise],"risk":risk,
            "volume":volume,"pressure":cross(surprise,volume),
            "liquidity":cross(surprise,risk),"strength":cross(skip,risk)}[kind]
