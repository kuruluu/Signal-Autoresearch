# Dispersion forecasts and concentration risk

Frozen following the baseline decomposition. Reuse 251 dates and the
two panels from dispersion_baseline.py. Decision 20:00 ET. Rank ETFs on
126-interval total return ending at the decision open, alphabetic ties.
For the three leaders, measure absolute deviation of their equal-weight
five-session total return from the equal-nine return, next open to sixth
open. As a separate structural diagnostic average absolute deviations
across all 84 fixed triples before inference. Only dates count as samples.
No transaction costs or execution assumption beyond the target definition.
These are prediction targets, not portfolio simulations.

Compare Spearman rank correlation of realized deviation with (1) the
previous own plus SPY expanding forecast and (2) trailing 20 dispersion.
Test each positive association and the fitted minus trailing difference
for momentum triples in each panel, six tests. Recompute ranks in each
of 5000 synchronized circular eight-decision block samples, seed 867.
Use centered upper tail times six, require adjusted p <= .05, point
estimate >= .05 and positive halves and excluding 2020 windows. Report
the same coefficients descriptively for the 84-triple average. For both
forecasts use the same matured-label upper quartile threshold and report
alert coverage and average deviations inside and outside alerts, without
claiming matched frequency. Reconcile previous warning counts. Require
tie handling, known monotone controls and zero common-shock deviation.
No promotion from reused dates.

## Predictive results and funded diagnostic registration

Sector model and trailing rank correlations were .275 and .312,
respectively (.193 and .224 excluding 2020). Both passed, adjusted
p .0012 each. Styles failed later-half stability. Neither panel showed
fitted superiority. Two runs matched, including previous alert counts.

Freeze sector-only 20-session trailing rule on same dates. At an alert
shift half the top-three portfolio to equal nine. Compare unchanged
top three, equal nine and a constant 15% shift (approximate historical
alert rate times half, hindsight diagnostic). Include separate passive SPY.
Use translation.simulate mechanics with explicit fractional weights,
whole shares rounded down from previous close, $10k, T+2, 102% limits,
5 and 15 bp each side. Use open boundary log returns to compute annual
tracking deviation from funded equal nine. Require 10% relative tracking
reduction over unchanged and constant, no higher close drawdown and
no more than 1 percentage point CAGR sacrifice at both costs. This
is a descriptive policy test, no admission. Reconcile unshifted book
to original simulator. No changes to pinned simulator files.

## Funded disposition and three-task review

dispersion_active.py and dispersion_book.py each replayed exactly.
The outer ledger captured 24 identical CSVs across funded runs. The
private weight adapter retained simulator sizing and reconciled every
unchanged top-three summary field to the standard simulator.

At 15 bp each way, annualized tracking deviation was 7.28% for alerts,
8.88% unchanged and 7.68% constant. The improvement versus constant
was only 5.3%. Alert CAGR was 11.39% versus 12.95%, 13.05%, 14.32%
equal nine and 14.98% passive SPY. Alert drawdown reached 34.50%
versus 30.14% unchanged. Both costs failed. The equal basket itself
drew down 35.97%, so moving closer to it need not reduce loss.
Modeled costs at 15 bp were slightly lower than unchanged ($1545
versus $1559). Fee totals alone cannot explain the deficit.

Across sector prediction, style transfer and funded implementation,
keep sector trailing dispersion as an exploratory tracking-risk input.
Reject automatic diversification as a drawdown rule. No rankings.
Next separate relative risk from downside exposure and measure whether
warnings identify benchmark underperformance or outperformance.
