# Friday activity and the weekend deadline

Prior context from ariel_holiday_audit and engine.py closure. This is a
new activity test, not a preholiday return replication. Hypothesis:
pressure to finish trades before the weekend raises Friday transaction
counts and volume versus midweek. Distinguish a regular Friday from
third-Friday expiry and late-month effects. No inference about trader
intent, execution spread or direction from provider counts.

Freeze pinned nine sector daily bars, 2017-18 warmup, 2019-23 evaluation.
For descriptive contrasts use complete Monday-Friday trading weeks only.
Exclude weeks containing July 3 or Dec 24 as a conservative half-day
filter. Thanksgiving week lacks Thursday. Use mean across ETFs of log
Friday activity minus mean log Tuesday-Thursday. Each week is one sample.
Primary ordinary weeks have Friday outside 15-21 and before 25th.
Report all weeks and third Fridays separately. No future session
availability used for the predictive test.

Predict every observed Friday from prior session at 20:00 ET using
calendar Friday known at that time. Baseline forecast log count or
log share volume per fund = prior 20-session mean log. Add per-ETF
mean historical Friday forecast residual over previous 252 sessions,
using only Fridays matching the same ordinary vs other indicator.
Retain shortened and incomplete weeks here. Score ETF-average squared
log error by date. Test two positive ordinary contrasts and two positive
forecast loss gains with centered one-sided circular blocks of eight
weeks, 5000 draws seed 871, p times four <= .05. Require positive
halves and positive excluding 2020. Predictive improvement >=1%.
Verify synthetic Friday injection and zero contrasts, prior-only
feature availability, independent forecast reconstruction. No orders.

## First result and new paired test

Both registered Friday increases failed on 119 ordinary complete weeks.
Mean log changes were -.0403 for counts and -.0685 for volume. Both
forecast losses rose (4.64% counts, 4.15% volume) across 252 Fridays.
Third Fridays showed descriptive log changes +.0317 and +.0644.
Replays matched. No sign reversal or alternative gate on the original.

Freeze follow-up on reused dates. Compare observed Fridays falling on
15-21 with the same month's Friday seven calendar days earlier if both
traded. No substitution for holidays. Calculate log differences in count
and share volume averaged across each of the two panels. Separate March,
June, September and December descriptively. Require positive halves and
positive nonquarter months. Calendar proxy only, no causal expiry claim.

For all observed third Fridays forecast log activity from trailing 20
session mean, adding the fund-specific mean residual on the previous
ten observed third Fridays with 20 prior sessions available. Require
all ten before scoring. Compare against baseline on those same dates.
Across both panels and outcomes test four contrasts and four forecast
improvements using synchronized three-observation circular blocks,
5000 draws seed 872, centered upper p times eight <= .05, positive
halves and nonquarter effects. Require >=1% predictive loss reduction.
Do not treat panels as independent. No orders.

## Disposition and review

Both scripts replayed identically. Across 57 month pairs, geometric
volume differences were +17.0% for sectors and +13.0% for styles,
adjusted p .0016 and .0096. Counts rose 10.5% and 7.4%, respectively,
but only sectors passed (adjusted p .0288 vs .218). Volume increases
were larger in the 20 quarter-month pairs than the other 37.
Across 58 forecasts, ten-event corrections increased squared log error
8.4% and 5.8% for volume and about 10.5% for counts.

Across ordinary weekday contrasts, paired calendar comparisons and
incremental forecasts, the general Friday hypothesis failed. A relative
difference versus the preceding Friday need not improve an absolute
forecast relative to recent activity. Keep the third-Friday pattern
as descriptive. No execution-cost benefit or trading advantage inferred.
Future tests should separate closing activity from opening liquidity and
require direct evidence of price impact or spreads.
