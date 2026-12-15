# Historical implementation check for the combined risk forecast

Freeze before inspection. Reproduce SPY_VIX and SPY_VIX_ABLATION and
retain identical fit windows. Reset $10,000 per period and scenario.
Apply SPY_RANGE_BOOK without tuning. Use pre-open whole-share cash
orders, 15% annual risk target capped at 100% exposure, dividends
accrued but never spent, T+3 sale cash, 102% prior decision close
buy limit, all-in costs 0/5/15 bp plus delayed execution at 15 bp.
Liquidate at the final open. Compare return-history, range, lagged
VIX and joint forecasts plus passive SPY. Reject any missing decisions.
Orders and FIFO histories local only. No broker calls.

Use the previous gate versus return history and both single additions
separately. Require at least one percentage point lower annual volatility,
no worse maximum drawdown and at most one point annual CAGR sacrifice
for both 15 bp schedules in both periods. Require all contrasts to
claim incremental utility. Report 5th and 95th percentiles of paired
annual volatility reduction for the return-history comparison using
5000 circular 40-session block draws, seed 912. Resample matched daily
net returns, descriptive only. This is a post-selection implementation
diagnostic. No strategy ranking, threshold change or funding.

## Decision

Reject the combined sizing rule. All 40 books, 80 CSVs and manifest
matched byte for byte across two runs. Independent compounding from
daily returns and FIFO proceeds reconciled to final equity.

At 15 bp next open versus history, early annualized volatility fell
13.211% to 12.924% and drawdown fell 35.741% to 35.225%. CAGR fell
6.745% to 6.352%. The 90% paired volatility reduction interval was
0.066 to 0.516 percentage points, below the 1-point hurdle. VIX alone
had slightly lower volatility than the pair.

Later volatility rose 12.378% to 12.407%, drawdown rose 21.582% to
22.240%, and CAGR fell 10.150% to 9.531%. Costs rose from $404 to
$546. The volatility reduction interval was -0.281 to 0.218 points.
At zero cost CAGR still fell in both periods and later volatility
still rose. Neither delayed case passed. No evidence here for a
funded upgrade over the price-history allocation. The archive is
viewed, and no drawdown ranking is updated.
