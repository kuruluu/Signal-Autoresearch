# Exposure attribution for execution3

Post-selection diagnostic. Reconstruct all 24 funded books from the two
execution3 exports. Use actual ETF shares after each opening trade, next-open
total returns including cash earned after entry, and a final liquidation stub.
Reconcile daily close-mark drawdown, fees, turnover, missed shares and terminal
wealth. Compare each trial to its own control. No forecast, trade or new fit
on future outcomes.

Multiply each daily return difference by entering trial NAV and the subsequent
growth of the control. This telescopes to the exact terminal dollar gap. Split
daily active weights into total invested exposure times SPY and ETF excess
returns over SPY. Separate excess returns into trailing beta minus one times
SPY and the residual. Estimate each beta from 60 open-to-open returns ending
at the previous session open, before the trading decision. Report normalized
fee differences separately. Final trading costs receive the same linkage.
Also split the residual by average active ETF weights and deviations around
them. Average weights are retrospective descriptions, never a trading rule.
Report per-ETF residual contributions. No statistical alpha claims or selection
based on the best scenario.

## Findings

The original style portfolio's $248.66 advantage comprises $223.10 of
SPY-equivalent invested exposure, $3.03 of relative beta, $11.42 of average
residual ETF weights, $22.32 of varying residual weights and -$11.21 in
linked costs. Components are rounded. The exposure term splits into -$6.22
for the average investment difference and +$229.31 for time variation.
Both halves contributed positively. Five strongest days supplied $130.40
of the exposure term. The largest contiguous eight-decision stretch supplied
$115.08. These are overlapping descriptive breakdowns, not additive adjustments.
The two portfolios differed by over two percentage points in investment on
332 of 850 sessions despite only a 0.132 percentage point mean shortfall.

The $23.89 sector advantage included $30.52 of SPY-equivalent exposure and
-$35.23 of relative beta. Its varying residual allocation contribution changed
sign across cost and refresh comparisons. The style varying residual was
positive across all six scenarios including stale scores. Exposure timing
can arise from rounding, funding and settlement. It cannot establish forecasting
skill. Require explicit daily exposure controls before interpreting these
results as stock selection. No promotions.

Run python micro/exposure3.py in the guarded idle slot with single-thread
numerical libraries after two matching execution3 exports. The code reconciles
all 24 books and both runs of the final breakdown agreed. Daily contributions
are internal. Only aggregates leave the local ledger folder.
