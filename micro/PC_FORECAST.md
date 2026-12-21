# Principal-component forecasting audit 01

Ghorbani and Chong, DOI 10.1371/journal.pone.0230124, local article 29
pp. 5-6 and 8-11. Implement equations 4, 7-11, 18-19 and 21 with
50 observed closes, ten future closes, last observed normalization,
unweighted mean on retained rows, newest fully matured row first,
decay 0.98 and discard weights under .001. A row may end on the
decision close. Fix smallest component count explaining 85% of weighted
joint variance. No selection by observed prediction error. This is a
specified variant. Exact original training splits and window selection
have not been reproduced. Reject rank deficiency or ill conditioning.

Verify via weighted SVD plus least squares and independent covariance
eigendecomposition. Test price-unit invariance and mutate all future
closes including the first unknown label. On synthetic additive walks,
compare ten-day MSE with persistence, expanding historical ten-day
drift and trailing averages of 10 and 50. Seed 819, 32 independent
histories, eight nonoverlapping forecast windows per history beginning
at index 420. Equal path weighting, no market outcomes, no trading.
