"""Quote-priced whole-share allocation replay."""
import numpy as np


def replay(dates, closes, distributions, quote_pair, fee, band):
    shares = np.zeros(2, dtype=int)
    cash = 10000.
    target_weights = np.array([.6, .4])
    dividends = []
    curve = [cash]
    due = True
    locked = None
    proceeds = 0.
    deferred = caps = fills = 0
    fees = turnover = 0.
    for i, date in enumerate(dates):
        cash += proceeds
        proceeds = 0.
        for asset, history in enumerate(distributions):
            if date in history:
                row = history[date]
                dividends.append((row["payable_date"], shares[asset] * row["rate"]))
        cash += sum(amount for pay, amount in dividends if pay < date)
        dividends = [(pay, amount) for pay, amount in dividends if pay >= date]
        if due:
            quotes = quote_pair(date)
            if any(q is None for q in quotes):
                deferred += 1
            else:
                bid = np.array([q["bp"] for q in quotes])
                ask = np.array([q["ap"] for q in quotes])
                mid = (bid + ask) / 2
                desired = (locked if locked is not None else
                           np.floor((cash + shares @ mid) * target_weights / (mid * (1 + fee))).astype(int))
                sale = np.maximum(shares - desired, 0) if locked is None else np.zeros(2, dtype=int)
                if sale.any():
                    sold = np.minimum(sale, [q["bs"] for q in quotes])
                    caps += int(np.count_nonzero(sold < sale))
                    shares -= sold
                    notional = float(sold @ bid)
                    fees += notional * fee
                    turnover += notional
                    fills += int(np.count_nonzero(sold))
                    proceeds = notional * (1 - fee)
                    locked = desired
                else:
                    for asset, q in enumerate(quotes):
                        price = ask[asset] * (1 + fee)
                        affordable = min(max(0, desired[asset] - shares[asset]), int(cash // price))
                        quantity = min(affordable, q["as"])
                        caps += int(quantity < affordable)
                        shares[asset] += quantity
                        cash -= quantity * price
                        turnover += quantity * ask[asset]
                        fees += quantity * ask[asset] * fee
                        fills += int(quantity > 0)
                    locked = None
                    due = False
        mark = float(cash + shares @ closes[i] + proceeds + sum(x[1] for x in dividends))
        curve.append(mark)
        if not due:
            weight = shares[0] * closes[i, 0] / mark
            due = (weight <= .55 or weight >= .65) if band else (
                i + 1 < len(dates) and dates[i+1][:7] != date[:7])
    values = np.array(curve)
    return dict(net_return=float(values[-1] / values[0] - 1),
                drawdown=float(np.max(1 - values / np.maximum.accumulate(values))),
                fills=fills, depth_caps=caps, deferred_sessions=deferred,
                turnover_dollars=float(turnover), fees=float(fees)), values
