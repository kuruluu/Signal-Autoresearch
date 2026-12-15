# Execution diagnostics 3A

Freeze after selecting large_trades times liquidity among six interactions
on reused data. Both cohorts retain all 170 decisions and original predictors.
This is an audit of a selected observation. No signal admission or tuning.

- Compare fresh simulations at 0, 5 and 15 bp with both sides' existing
  15 bp order histories repriced at each fee. Repricing is terminal accounting
  only. It does not alter holdings or represent a feasible alternative path.
- Compare the five-session refresh to both ten-session offsets at 15 bp with
  five-session share target calculation unchanged. Report drawdown, idle cash,
  turnover, half-period CAGR gaps and paired eight-decision block intervals.
- Assess concentration on the original paths. Omit the largest single positive
  log wealth difference and the strongest contiguous eight-decision window.
  Reannualize over retained dates. Also report the range across all single
  block omissions. These are influence diagnostics with no portfolio refit,
  not tradable exclusions. Preserve every original observation.
- Report within-date magnitude rank accuracy and MSE at original timing,
  plus a fixed stale-score placebo using the last forecast for both sides
  after a common initial forecast. Use no circular shift or future features.

Call the apparent return improvement fragile if it reverses on either panel
at lower costs, in either half or refresh phase, or after one block omission.
Include the same dollar scale and dividend conventions as INTERACTION_TRANSFER.md.
Independent confirmation is still unavailable. Never choose the best phase.

## Findings

The sector result failed the stability checks. Removing the strongest eight
decisions changed the annualized gap from +0.057 to -0.066 percentage points.
Its first half was negative. At zero cost the same trades repriced would
leave $20.98 excess wealth but the actual zero-cost simulation lost $27.47
relative to control. Order paths matter beyond simple fee subtraction.

Style funds retained +0.322 points after the strongest block omission versus
+0.597 points originally. Both ten-session phases were positive. The stale
forecast also had a positive gap in each universe, so evidence for the precise
decision timing is weak. Both original paired intervals included zero. Small
positive magnitude rank changes turned negative in the second half on each
panel. The original nested control isolates incremental contribution better
than the random-rank comparison suggested by D.execution3.calibration.

At 15 bp per side the sector trial earned 9.30% annualized and style 9.58%
versus SPY 11.48% (translation_result.json and direction_transfer_result.json).
The $10,000 simulated books had 16.41% and 23.13% maximum drawdown respectively.
No admission. Diagnose exposure before attributing returns to the interaction.
Reproduce with python micro/execution3.py in a guarded paused slot with
single-thread BLAS. Both runs matched across 24 books and 48 local CSVs.
