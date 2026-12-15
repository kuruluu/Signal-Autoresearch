# Does the sign of extreme moves add information beyond range?

Freeze independently of the pending D.maximum_review1.asymmetry reply.
Test absolute t+1 to t+6 total-return percentile as in RANGE_RISK,
same 2022 and 2023 formations and vintages, no pooling. Compare the
range-augmented model (six controls plus 21-day range) with a symmetric
extreme score S added, then add imbalance D. P is sector percentile of
largest positive-part daily close return in the prior 21 sessions
including today. N is percentile of largest loss magnitude across those
same sessions. S=(P+N)/2 and D=(P-N)/2. The unrestricted model should
match separate P and N regression predictions.

Use expanding equal-sector OLS with observed labels and 30-day exit
reporting margin, minimum 12 dates. Evaluate the same 32 forecasts
per year with missing-rank bounds. Reconcile range baseline to earlier
forecasts. Compare S versus range, S+D versus S and S+D versus range.
Conservative relative MSE gain >=1%, both halves positive and positive
on the mature exit subset, centered upper-tail 5000 circular four-date
block p times six <=.05, seed 890. Require both years for each claim.
Check synthetic symmetric and asymmetric shocks. No trading rule or
directional inference. Reused data and small samples remain exploratory.

## Forecast disposition and direct advisory check

Two runs agreed. Conservative joint gain was .031% in 2022 and .058%
in 2023. Conditional imbalance gains were .075% and .059%. All six
failed. Original range-forecast baselines reconciled. No combination.

The completed D.maximum_review1.asymmetry advisory now predicts larger
absolute moves after positive extremes versus negative, given volatility.
The data field repeated constraints. Treat as incomplete. Independently
specify the following direct contrast before estimating. Already viewed
2022 and 2023 outcomes. Group by sign of the largest absolute daily close
return over 21 intervals, dropping exact ties between sides. Within each
sector-date residualize sign and absolute five-session total return on
intercept and percentile ranks of daily volatility and largest absolute
shock magnitude. Code positive as one and negative as zero. Require
at least two stocks per side and nondegenerate residual sign. Report
coverage. Use all eligible outcomes capped at 20% to bound unknowns.
Report the positive-minus-negative partial coefficient in return units.
Sector-equal, then date-equal. Require positive lower means, both halves
and 30-day sensitivity positive and upper tail times two <=.05 per year,
5000 four-date block resamples seed 891. Verify against joint regression.
This is a diagnostic mechanism test after the forecast failed.

## Direct comparison and review

shock_contrast.py matched on two runs. Out of 539 sector-dates per
year, 28 and 10 respectively lacked adequate sign variation or support.
The conditional difference in subsequent capped absolute returns was
between -10.71 and -1.99 bp in 2022 and +0.38 to +4.71 bp in 2023.
Adjusted p values were 1 and .968. The 2023 conservative estimate changed
sign after removing recent exits. Synthetic effect recovery, censoring
bounds, paired parent replays and joint regression checks passed.

Across symmetric, asymmetric and direct comparisons, no reproducible
increment remained. Retire this target combination. Do not reverse
the hypothesis. The advisory checker correctly required manual review.
A hypothesis and statistical rejection rule still need actual data fields.
No allocation or orders.
