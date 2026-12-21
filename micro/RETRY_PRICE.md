# Delayed purchase price comparison

Freeze before scoring. Retain all 32 funded books and all delayed
purchases in retry_breadth.py. Infer scheduled date from the preceding
rebalance. Use all 32 books in each archived capture to identify
same-symbol scheduled opens, including unfilled orders with recorded
opens. Reject conflicting prices. No forward or cross-symbol imputation.
Within each account compute matched delayed notional coverage, sum
shares times (fill minus scheduled open), and scale by matched scheduled
notional. Positive means more expensive. Show break-even offset on
unmatched dollars in bp of actual unmatched notional. Decompose by
prior missed bid in the same cycle. Treat repeated captures as checks.
Historical 2020-07-22 to 2023-12-06 only. Fixed shares, no missed
dividends, fees, cash feasibility or changes to subsequent holdings.
This cannot establish causal P&L or justify deployment.

## Observed comparison and post-screen coverage sensitivity

The primary match covered 82.54% to 96.77% of delayed dollars and
showed more expensive delayed purchases in 22 of 32 dependent books.
A post-screen check using FIFO lot durations reproduced every primary
total in both captures. Adding only reference opens from other archived
sector books raised minimum coverage to 89.49%. One sign changed
(control top three at 5 bp), yielding 23 positive costs. No diagnostic
book's own P&L, orders or holdings enter the funded comparison.

Buffered 15 bp accounts, primary / extended matched USD paid above the
scheduled open over the entire period, conditional on observed fills

- Reduced model -176.34 / -128.86
- Daily reversal +224.50 / +293.86
- Intermediate momentum +111.35 / +51.50
- 52-week high +15.66 / +37.48

Missing opens are selected by the orders placed. Dollar totals have
different matched samples. Do not subtract them as causal accounting
effects or add them to prior fee decompositions. For a complete replay
log scheduled opens for all intended purchases before cash reservation.
