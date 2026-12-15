# Range alert robustness on the frozen stock forecasts

Preserve all previous positions in the cross-sectional rankings. Reuse
the same dates, sectors and 5% alert outcome from RANGE_RISK.md. This
is sensitivity analysis after selection. No refitting with alternative
parameters and no promotion.

1. Remove each sector from scoring in turn without changing predictions.
Report the lowest and highest precision changes versus controls for the
augmented rule and direct range. Require all omissions positive in both
development and Q4 for a sector-robust description.
2. Split dates by trailing 20-session SPY open-to-open total-return RMS
through t versus the median of its preceding 252 RMS values. Report
both groups and require positive precision gains in both periods and
at least four dates per cell for a stress-robust description.
3. Decompose the original absolute event into up and down 5% events.
Report how often the two sides account for incremental precision over
controls. Test both directions for both models in development with
four-date circular blocks, 5000 draws seed 884, upper tail times four.
Require positive halves, positive Q4 and adjusted p <= .05. Check all
flagged labels observed, reconcile original metrics and additive totals.
Neither a sector omission nor a stress split is independent evidence.

## Stock disposition and separate ETF transfer

Augmented versus controls remained positive under every sector omission,
minimum +1.06 percentage points in development and +0.31 in Q4.
Direct range dipped below zero on a Q4 omission. Both rules cleared
the positive-event screen only. This predicts incidence of large gains,
not expected return. Direct downside improvement missed (p .060).
Only one of 32 dates was high stress, so stress robustness is unresolved.

Freeze a separate chronological transfer to both pinned nine-ETF panels.
Same features, five-session absolute return percentile, 30-day delay,
minimum 12 matured dates, refit separately per panel on the existing
251 decisions. Compare the range-augmented model to controls, excluding
MAX from both. Require 1% MSE reduction overall plus positive gains in
each half, excluding 2020 windows and both stress groups with at least
20 dates each. Test overall and high stress for each panel (four tests)
using 5000 circular eight-date blocks, seed 885, centered upper p times
four <=.05. Preserve calendar positions when computing high-stress means.
No extrapolation to stocks. Reconcile scalar range, bar and label dates.
The stock event threshold is not transferred to ETF prices.

## ETF disposition and review

Both range_robustness.py and range_etf.py replayed exactly. In the
stock output by_side is up then down, regime is quiet then stress.
ETF gains are overall, first half, second half, excluding 2020, quiet
and stress. Adjusted probabilities are overall then stress.

The ETF forecast sample ran from May 6 2019 through December 19 2023.
Of 234 scored dates, 107 were above the prior SPY volatility median.
Range reduced squared error 0.029% overall and 0.267% in stress for
sectors. Style gains were 0.726% overall and 0.573% in stress.
All four adjusted probabilities exceeded .74. No transfer.

Keep sector omission resilience, sparse stock stress coverage and
positive-tail incidence separate. No directional strategy or ETF
application is supported. A meaningful next check needs a different
stock cohort with enough high-volatility dates, and a point-in-time
membership audit. Preserve the original stress rule.
