# Does sector synchronization forecast SPY risk?

Unlike earlier dispersion targets, forecast SPY's own next five daily
open-to-open total returns' log mean square. Synchronization might reduce
diversification before aggregate volatility rises. One directional test.
No trading or leverage. Pinned nine-sector ETF panel and SPY, no exclusions,
cash at ex-date open. Decision 20:00 ET t, data through t open only,
label uses t+1 to t+6 opens, first training use strictly after t+6.
Every fifth session starting first 2019 session through last eligible
2023 date, 251 decisions. Use every fifth session backwards too for
training from the first available 63-day history in 2017.

Compare expanding OLS with intercept, log mean squared SPY daily returns
over 5, 21 and 63 sessions, trailing 21-day cumulative SPY return and
log mean squared returns across nine sectors over 21 sessions. Add mean
off-diagonal 21-session Pearson correlation among sectors. No tuning.
Primary paired log MSE reduction >=1%, positive median new coefficient,
positive chronological halves and excluding 2020 scoring dates, centered
one-sided circular eight-date bootstrap p <=.05 (5000 draws, seed 897).
Secondary report variance forecast loss QLIKE using exp of predictions
times each model's training mean exponentiated residual. Require positive
mean QLIKE improvement. Reused data, no global selection correction,
no independent confirmation. Check alternate correlation formula, fitted
values, planted and null effects, time alignment and exact replay.

## Outcome and diagnostic freeze

Reject. Both runs gave 1.127% MSE reduction overall, -1.151% first half,
4.560% second half, 4.486% excluding 2020. QLIKE improved by 0.00117.
Median conditional coefficient was -1.441, contrary to the hypothesis.
Centered p was 0.288. Do not reverse the signal or remove crisis dates.

Post hoc diagnostic only. For each training window compare the marginal
correlation coefficient slope to the SPY-history-controlled slope and
the full slope, with independent residual regression identity. Report
median fraction of sector correlation variance explained by full controls
and descriptive annual contributions to the full paired loss difference.
No model reselection.

## Diagnostic result

Median marginal slope +3.874, after SPY controls -1.498, with sector
variance -1.441. All 251 overlapping training windows showed the same
sign reversal. Controls explained a median 85.5% of correlation variance.
The marginal relationship overlaps strongly with SPY's own risk history.
Conditional variation may capture a different phenomenon. This does not
establish causality. Only 2020 had a negative annual paired sum (-4.125),
large enough to reverse first-half results. Retain all years. Independent
residual slopes and exact replays passed. No portfolio translation.
