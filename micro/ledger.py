"""Local simulation histories. Publish complete runs only."""
import csv
import json
import re
import tempfile
from collections import deque
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from math import isclose

ROOT = Path(__file__).resolve().parent/"state"/"ledgers"
active = ContextVar("ledger", default=None)


@contextmanager
def capture(task, root=ROOT):
    records = []
    token = active.set(records)
    try:
        yield records
        if records:
            root.mkdir(parents=True, exist_ok=True)
            name = re.sub("[^a-zA-Z0-9_.-]", "_", task)[:72]
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                folder = Path(tmp)
                index = []
                for i, record in enumerate(records, 1):
                    prefix = f"{i:03}-{record.name}"
                    index.append(dict(id=prefix, **record.summary))
                    for kind, rows in record.tables.items():
                        if rows:
                            with (folder/f"{prefix}.{kind}.csv").open("w", newline="") as out:
                                writer = csv.DictWriter(out, fieldnames=rows[0])
                                writer.writeheader()
                                writer.writerows(rows)
                manifest = dict(schema=1, task=task, capital=10000, books=index)
                (folder/"index.json").write_text(json.dumps(manifest, indent=2, allow_nan=False))
                dest = root/(name+"-"+folder.name)
                folder.rename(dest)
                if task=="translation":
                    print(dest)
    finally:
        active.reset(token)


def automatic(fn):
    """Capture standalone real panel runs too. Skip synthetic fixtures."""
    from functools import wraps
    @wraps(fn)
    def wrapper(data,*args,**kwargs):
        if active.get() is not None or not hasattr(data[0],"SYMBOLS"):
            return fn(data,*args,**kwargs)
        with capture(fn.__module__+"."+fn.__name__):
            return fn(data,*args,**kwargs)
    return wrapper


def book(data, name, cost, settlement=2):
    if active.get() is None or data[0] is None:
        return None
    return History(name, cost, data[1], data[0].SYMBOLS, data[4], settlement)


class History:
    def __init__(self, name, cost, days, symbols, events, settlement=2):
        self.name = re.sub("[^a-zA-Z0-9_.-]", "_", name)
        self.days, self.symbols, self.cost = days, symbols, cost
        self.events, self.settlement = events, settlement
        self.lots = [deque() for _ in symbols]
        self.tables = dict(orders=[], matches=[])
        active.get().append(self)

    def day(self, i):
        for j, _, rate in self.events.get(self.days[i], ()):
            for lot in self.lots[j]:
                lot[3] += rate

    def order(self, i, j, qty, px, limit="", missed=False):
        if not qty:
            return
        orders = self.tables["orders"]
        key = len(orders)+1
        q = abs(int(qty))
        date, sym = self.days[i], self.symbols[j]
        gross = 0 if missed else q*px
        orders.append(dict(id=key, session=date, symbol=sym, side="buy" if qty>0 else "sell",
            requested=q, filled=0 if missed else q, status="limit_miss" if missed else "filled",
            buy_limit=limit if qty>0 else "", open=px, price="" if missed else px,
            notional=gross, cost=gross*self.cost, sale_cash_lag_sessions=self.settlement if qty<0 else ""))
        if missed:
            return
        queue = self.lots[j]
        if qty>0:
            queue.append([i, q, px, 0., key])
            return
        while q:
            start, size, price, div, entry = queue[0]
            take = min(size,q)
            fees = take*(price+px)*self.cost
            net = take*(px-price+div)-fees
            self.tables["matches"].append(dict(symbol=sym, entry_id=entry, exit_id=key,
                entry=self.days[start], exit=date, sessions=i-start, shares=take,
                buy_price=price, sell_price=px, dividends=take*div, cost=fees, net_pnl=net,
                net_return=net/(take*price*(1+self.cost))))
            queue[0][1] -= take
            if not queue[0][1]:
                queue.popleft()
            q -= take

    def finish(self, ending):
        orders, matches = self.tables.values()
        if any(self.lots) or not isclose(10000+sum(r["net_pnl"] for r in matches),ending,abs_tol=1e-6,rel_tol=0):
            raise ValueError("unreconciled ledger")
        self.summary = dict(ending=float(ending), bps=round(self.cost*10000,6),
            fills=sum(r["filled"]>0 for r in orders), matches=len(matches),
            missed_shares=sum(r["requested"]-r["filled"] for r in orders),
            turnover=float(sum(r["notional"] for r in orders)), fees=float(sum(r["cost"] for r in orders)))


def spy(ds, prices, spy_data, n, cost, ending, requested=None, limit=""):
    if active.get() is None:
        return
    events = {d:[(0,None,v)] for d,v in spy_data["dividends"].items()}
    h = History("SPY" if requested is not None else "SPY-sizing-proxy", cost, ds, ["SPY"], events)
    h.order(0,0,requested if requested is not None else n,prices[0],limit,not n)
    for i in range(1,len(ds)):
        h.day(i)
    h.order(len(ds)-1,0,-n,prices[-1])
    h.finish(ending)


def exposure(name, days, weights, returns, curve):
    if active.get() is None:
        return
    from types import SimpleNamespace
    rows = [dict(symbol="SPY",entry=days[i],exit=days[i+1],weight=w,total_return=returns[i],
                 starting_nav=curve[i],ending_nav=curve[i+1]) for i,w in enumerate(weights)]
    active.get().append(SimpleNamespace(name=name, tables=dict(exposures=rows),
        summary=dict(type="normalized exposure only",bps=5,ending=float(curve[-1]))))
