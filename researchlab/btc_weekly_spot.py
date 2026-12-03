"""Fixed UTC weekly spot replay with fees charged in the received asset."""
import numpy as np


def replay(days, closes, fill_prices, exposures, fee, slippage):
    cash, units = 10000., 0.
    equity = [cash]
    trades = 0
    for i, day in enumerate(days):
        if day in exposures:
            price = fill_prices[day]
            if exposures[day] and units == 0:
                units = cash / (price * (1 + slippage)) * (1 - fee)
                cash = 0.
                trades += 1
            elif not exposures[day] and units > 0:
                cash = units * price * (1 - slippage) * (1 - fee)
                units = 0.
                trades += 1
        equity.append(cash + units * closes[i])
    curve = np.asarray(equity)
    return {"net_return": float(curve[-1] / curve[0] - 1),
            "daily_close_drawdown": float((1 - curve / np.maximum.accumulate(curve)).max()),
            "trade_sides": trades}
