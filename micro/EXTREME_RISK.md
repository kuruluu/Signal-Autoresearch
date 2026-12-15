# Extreme daily moves as stock risk predictors

Freeze after the failed directional MAX experiment. Use its same cohort,
decision clock, sector eligibility, 21 daily close returns and five-session
labels. Separate experiments for largest positive move (maximum daily
return) and largest adverse move (negative minimum daily return).
Predict absolute total return and loss magnitude max(-return,0) from
t+1 open through t+6 open. Treat gains as tied zero losses.

Within each sector residualize each centered extreme rank on an intercept
and ranks of daily volatility, mean squared negative daily return,
21-session price return and absolute last five-session price return.
Compare with raw ranks as descriptive context. Use zero contribution for
constant targets if fully observed and [-1,1] for constant observed values
with an unknown outcome. Retain other rank bounds including missing data.
Apply maximum_return.summarize at five sessions to each of the four
residual tests. Same four-test correction, minimum .02, positive halves
and leave-one-sector checks. Require positive Q4 lower means both overall
and excluding the last 30 days of exits. Reconcile original and corrected
cash labels and parent counts. Verify injected effects, orthogonality,
censored ties, and zero-loss limits. This is a reused exploratory sample.
A raw correlation cannot qualify a new feature. No orders or allocation.

## Screen and next frozen diagnostic

Only maximum gain for absolute movement passed. Lower partial rank
correlation .03191 Jan-Sep and .02945 Q4, .03828 on the eight earlier
Q4 dates. Four-test adjusted p .0008 in development. The downside-only
test failed. Replayed twice. Subsequent model comparison is selected,
with no fresh confirmation dates.

Freeze an expanding pooled regression for within-sector percentile rank
of five-session absolute total return. Use the same 37 plus 12 dates,
with training labels eligible only once exit open has passed. Require
12 completed training dates. Train on observed cases within cells,
target midrank divided by observed count (zero-based plus half). Give
each sector-date equal weight. Corrected historical labels may include
delayed cash, so embargo all training exits for 30 calendar days.
Features are sector percentile ranks of original four controls plus
mean absolute five-session close moves over four nonoverlapping trailing
windows, and log ratio of most recent dollar volume to prior 20 mean.
Add maximum daily return rank alone. Refit OLS with intercept per date,
no clipping. Evaluate paired squared error difference using worst and
best possible percentile of each stock including missing outcomes.
For observed ties use midranks and allow missing stocks above or below.
For missing stocks allow the full unit interval. Report conservative
relative gain against observed-case baseline MSE as scale. Require >=1%
lower gain, both halves positive, positive Q4 and 30-day Q4 subset,
one-sided centered four-date block p <=.05 seed 881, 5000 draws on
Jan-Sep only. This selection-conditional statistic does not correct the
earlier search. No portfolio decisions.

## Forecast results and methodology review

Run extreme_risk.py and extreme_forecast.py with the guarded single
worker slot. Both reproduced exactly. Both replay maximum_return.py
through an optional observation callback, checking the frozen parent.

After the training delay there were 20 Jan-Sep test dates. Error
reduction in observed cases was 0.236%, conservative range 0.220% to
0.250%, conditional p .0144. Both halves were positive. Q4 observed
reduction was -0.019% with range -0.052% to +0.010%. The first eight
Q4 dates also spanned zero. The 30-day reporting margin reduces known
revision risk but cannot establish exact publication times.

Across the absolute, downside and incremental tests, retain maximum
gain as a descriptive risk association only. It missed the practical
1% requirement and Q4 stability. No evidence to change allocations.
Preserve direct trailing target history and activity in future risk
comparators. No reinterpretation of absolute moves as expected losses.
