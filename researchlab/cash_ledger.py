"""Long-only whole-share accounting for regular-session execution studies."""
from dataclasses import dataclass
from math import floor, isfinite


@dataclass
class CashLedger:
    cash: float = 10000.0
    shares: int = 0
    receivable: float = 0.0

    def accrue_distribution(self, per_share):
        if not isfinite(per_share) or per_share < 0:
            raise ValueError("Invalid distribution")
        self.receivable += self.shares * per_share

    def settle_distribution(self, amount):
        if not isfinite(amount) or not 0 <= amount <= self.receivable:
            raise ValueError("Settlement exceeds accrued distributions")
        self.receivable -= amount
        self.cash += amount

    def trade(self, target, price, rate):
        if type(target) is not int or target < 0:
            raise ValueError("Expected nonnegative whole-share target")
        if not isfinite(price) or price <= 0 or not 0 <= rate < 1:
            raise ValueError("Invalid fill price or cost rate")
        change = target - self.shares
        if change > 0:
            change = min(change, floor(self.cash / (price * (1 + rate))))
        cost = abs(change) * price * rate
        cash = self.cash - change * price - cost
        if cash < -1e-8:
            raise ValueError("Trade exceeds cash")
        self.cash = max(0.0, cash)
        self.shares += change
        return change, cost

    def equity(self, mark):
        if not isfinite(mark) or mark <= 0:
            raise ValueError("Invalid equity mark")
        return self.cash + self.shares * mark + self.receivable
