"""Paired whole-share replay with a settlement delay between sale and purchase."""
import numpy as np
import pandas as pd


def replay(dates, opens, closes, distributions, cost, band, trace):
    if not dates or any(not date.startswith("2026-") for date in dates):
        raise ValueError("This T+1 replay is registered only for 2026")
    shares = np.zeros(2, dtype=int)
    cash, turnover, fees = 10000., 0., 0.
    targets = np.array([.6, .4])
    dividends = []
    equity, drift = [], []
    pending = None
    signal = True
    waiting = 0
    for i, date in enumerate(dates):
        previous_shares = shares.copy()
        previous_fees = fees
        accrual = np.zeros(2)
        prior_close = closes[i-1] if i else opens[i]
        prior_equity = equity[-1] if i else 10000.
        for asset, history in enumerate(distributions):
            if date in history:
                row = history[date]
                accrual[asset] = shares[asset] * row["rate"]
                dividends.append((row["payable_date"], accrual[asset]))
        cash += sum(value for pay, value in dividends if pay < date)
        dividends = [(pay, value) for pay, value in dividends if pay >= date]
        opening = opens[i]
        if pending and pending[0] == i:
            _, proceeds, desired = pending
            cash += proceeds
            pending = None
            signal = True
            settled_target = desired
        else:
            settled_target = None
        if signal and pending is None:
            total = cash + shares @ opening
            desired = (np.floor(total * targets / (opening * (1 + cost))).astype(int)
                       if settled_target is None else settled_target)
            sold = np.maximum(shares - desired, 0)
            sales = sold @ opening
            if sales and settled_target is None:
                shares -= sold
                lag = 1
                pending = (i + lag, sales * (1 - cost), desired)
                turnover += sales
                fees += sales * cost
            else:
                for asset in range(2):
                    price = opening[asset] * (1 + cost)
                    quantity = min(max(desired[asset] - shares[asset], 0), int(cash // price))
                    shares[asset] += quantity
                    cash -= quantity * price
                    turnover += quantity * opening[asset]
                    fees += quantity * opening[asset] * cost
            signal = False
        waiting += pending is not None
        equity.append(float(cash + shares @ closes[i] + sum(v for _, v in dividends)
                            + (pending[1] if pending else 0.)))
        market = previous_shares * (opening - prior_close) + shares * (closes[i] - opening)
        day_fees = fees - previous_fees
        if not np.isclose(equity[-1] - prior_equity, market.sum() + accrual.sum() - day_fees,
                          atol=1e-8, rtol=0):
            raise ValueError("Daily accounting identity failed")
        trace.append(dict(market=market.tolist(), dividends=accrual.tolist(), fees=day_fees,
                          prior_weights=(previous_shares * prior_close / prior_equity).tolist(),
                          date=date))
        weight = shares[0] * closes[i, 0] / equity[-1]
        drift.append(abs(weight - .6))
        if pending is None:
            if band:
                signal = weight <= .55 or weight >= .65
            elif i + 1 < len(dates):
                signal = dates[i + 1][:7] != date[:7]
    curve = np.r_[10000., equity]
    years = (pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days / 365.25
    return dict(cagr=float((curve[-1] / 10000) ** (1 / years) - 1),
                drawdown=float((1 - curve / np.maximum.accumulate(curve)).max()),
                ending_equity=float(curve[-1]), turnover_dollars=float(turnover),
                fees=float(fees), waiting_sessions=int(waiting),
                mean_absolute_spy_weight_drift=float(np.mean(drift))), curve
