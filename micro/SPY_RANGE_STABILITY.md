# SPY variance sensitivity to dates and sampling phase

Freeze post-selection audit. Reproduce the strong SPY_RANGE_AUDIT model
(log close and open mean squares at 5/21/63, close return, intercept,
plus log five-day mean squared log high/low). Same inputs, 104 mature
training windows, expanding regressions, original periods, original
20:00 ET clock and next-open five-session variance target. Repeat
independently on each start index 63 through 67 with stride five.
Do not choose a best weekday or pool overlapping evidence.

Within each phase and period measure reduction in squared log error
before and after removing five most favorable paired dates and separately
after removing the most favorable contiguous eight-decision block.
Hold forecasts fixed. Report QLIKE difference, median added coefficient,
fraction improved and paired absolute log error reduction. Require
>=1% initial gain, positive after both omissions, positive QLIKE,
median slope and absolute error gain in every phase and period for
a stability description. Compare phase zero to prior scores, verify
omission arithmetic with direct deletion, check synthetic isolated
and distributed gains. No new significance or funding decision.

## Outcome

All ten period and phase combinations met the stability definition.
Log MSE reductions ranged from 2.35% to 4.66% earlier and 3.29% to
5.30% later. Removing the best five scoring dates left at least 1.76%
and 1.68% respectively. Removing the strongest contiguous eight
decisions left at least 2.06% and 2.60%. Absolute log error fell at
least 1.35% and 1.67%, with positive QLIKE reductions in every case.
All phase-zero summaries reconciled. The independent regression
comparisons, synthetic checks and repeat run passed.

These are overlapping historical samples. Deletions leave training
unchanged. The analysis supports the stability of the variance forecast
across schedules, without changing the rejected portfolio and loss
probability decisions. No best phase selected.
