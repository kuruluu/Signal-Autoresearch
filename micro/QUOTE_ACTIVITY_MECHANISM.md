# Quote activity mechanism diagnostic

Written after 2023 pooled spread/update gain was observed, before computing
the 2022 forecasts. The two years are exploratory. Run after both replays.
No changes to the earlier gates. No portfolio decisions.

Is message activity predicting within-stock changes or identifying the
stocks that normally have narrower spreads? Reuse only the two frozen
matched panels. Require valid prior and outcome quotes. Fit separately
on Jan-Jun outcome dates in each year. Compare Jul-Dec on identical
rows, restricting to stocks with at least two complete training examples.
Report coverage against all complete test examples, unique stocks, dates,
and both quarterly reductions. Keep the original dates and horizons.

1. Re-estimate the pooled price and spread regression with and without
   log(1 + prior quote updates) on this restricted sample.
2. Include a separate intercept for each stock in both regressions.
   Subtract each stock's training means from its response and features
   before fitting common slopes. Restore training response means for
   forecasts. Do not use second-half values to estimate any means.
3. Measure the incremental reduction in equal-date mean squared log
   half-spread error for both comparisons. For the second comparison
   report a one-sided centered circular bootstrap with ten scored dates,
   5000 draws and seed 935. Adjust across two years with Bonferroni.
   Require at least 70 dates, 60% coverage, adjusted p <= .05, gain >=1%,
   positive gains in both quarters and a negative activity coefficient
   in each year to warrant a later timing experiment. Otherwise report
   inconclusive or unsupported within-stock evidence. Pooled gains alone
   cannot establish timing value.

Synthetic controls must distinguish a stock-specific constant effect from
a time-varying one and prove that changing test labels cannot change fits.
Do not infer realized savings, fills, or profitable trading from this test.
