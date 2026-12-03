"""Replay a whole-share benchmark on reconciled local inputs."""
import argparse
import json
from collections import defaultdict
from math import floor
from pathlib import Path

from .cash_ledger import CashLedger


def replay(bars, actions, sessions, capital=10000, cost_rate=.0005):
    dates = [bar["t"][:10] for bar in bars]
    if not dates or dates != list(sessions) or dates != sorted(set(dates)):
        raise ValueError("Bars must match the verified session calendar")
    if dates[-1] > "2023-12-31":
        raise ValueError("Input extends past the registered data cutoff")
    distributions = defaultdict(list)
    for row in actions:
        ex_date, pay = row["ex_date"], row["payable_date"]
        if ex_date not in dates or pay < ex_date:
            raise ValueError("Invalid distribution chronology")
        distributions[ex_date].append((pay, float(row["rate"])))
    account = CashLedger(capital)
    price = bars[0]["o"]
    shares, cost = account.trade(floor(capital / price), price, cost_rate)
    pending = []
    peak, drawdown = capital, 0.0
    for date, bar in zip(dates, bars):
        unsettled = []
        for payable, amount in pending:
            if payable < date:
                account.settle_distribution(amount)
            else:
                unsettled.append((payable, amount))
        pending = unsettled
        for payable, rate in distributions[date]:
            account.accrue_distribution(rate)
            pending.append((payable, shares * rate))
        equity = account.equity(bar["c"])
        peak = max(peak, equity)
        drawdown = max(drawdown, 1 - equity / peak)
    return dict(shares=shares, entry_cost=cost, ending_equity=equity,
                daily_close_max_drawdown=drawdown, sessions=len(dates),
                unsettled_distributions=account.receivable)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local JSON with bars, actions and verified sessions")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    print(json.dumps(replay(data["bars"], data["actions"], data["sessions"]), indent=2))
