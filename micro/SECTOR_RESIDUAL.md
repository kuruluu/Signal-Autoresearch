# Market-adjusted ETF continuation

New exploratory mechanism on viewed sector data. Sector-specific repricing
may persist after accounting for a sector's usual exposure to SPY.
At 20:00 ET every fifth session use only open-to-open total returns
including cash on ex-date opens. Pinned nine sectors and SPY from panel,
same 248 dates as translation before training. Forecast within-sector-ETF
rank of total return from next open to sixth open. Never use sealed dates.

Estimate each ETF's SPY slope with intercept on 126 daily observations
ending 21 sessions before decision. Score the sum of daily ETF returns
minus slope times SPY returns over that window, divided by residual
standard deviation. Do not subtract fitted intercept (the numerator
equals 126 times that intercept). Require positive residual variation.

Expanding pooled OLS on centered within-date midranks. Baseline includes
same-window arithmetic sum of returns, its standard deviation and last
21-session arithmetic sum. Add only the adjusted score. Train on dates
whose sixth open strictly precedes the decision. Score last 170 dates.
Require mean paired Spearman improvement >=.02, positive full mean IC,
positive halves, positive gain excluding 2020, positive median added
coefficient, and centered circular eight-date block one-sided p <=.05
(5000 draws seed 901). Check independent regression identity, synthetic
market exposures and future invariance. Replay exactly. Proceed to
cash-funded simulation only on passing. No independent confirmation.

## Decision

Reject continuation. On 170 scored dates (July 21 2020 through
November 28 2023) mean rank correlation moved from -0.00853 to
+0.00020. The 0.00873 gain was below 0.02 and centered p was 0.270.
Half gains were 0.00588 and 0.01157. Excluding 2020 gave 0.01066.
Median added coefficient was negative (-0.04378), inconsistent with
the mechanism. Exact replay and controls passed. The main effect was
to offset a weak negative baseline. Do not invert or fund this rule.
