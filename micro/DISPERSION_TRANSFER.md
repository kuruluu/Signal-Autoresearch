# Cross-panel dispersion and active risk

P185 in research/replication_first/p185_dispersion_001 failed validation of
aggregate return predictions. Preserve that disposition. New hypothesis
about a different outcome. Persistent repricing across shared holdings
may cause dispersion among style ETFs to predict sector dispersion beyond
the sector panel's own history and SPY volatility, and vice versa.
The test targets the risk of deviating from an equal-weight basket.
No inference about direction, profitable allocation or paper replication.

Freeze on reused 2019-2023 dates. Use pinned nine-sector and nine-style
panels aligned from 2017-12-29. Daily returns include cash at ex-date open.
Dispersion is population variance across nine open-to-open total returns.
At 20:00 ET on every fifth session from first 2019 session, use inputs
ending at the decision open. Target log mean daily dispersion across
five intervals t+1 open to t+6 open. Complete windows only.

Expanding OLS with intercept. Baseline uses log trailing 5 and 20 mean
daily own dispersion and SPY squared returns over both windows. Add the
other panel's two matching log features. Floor means at 1e-12. Train on
all daily origins with 20 past intervals and label ending by t, at least
200 examples. Compare paired squared log errors. Require relative MSE
reduction >=1%, both chronological halves positive and positive excluding
all test windows touching 2020 (training unchanged). Require centered
one-sided p times two <=.05 using synchronized circular blocks of eight
decisions, 5000 draws seed 864. Descriptive on reused samples only.
Check synthetic null and incremental predictor, independent scalar labels,
and training cutoff. No allocation or ranking.

## Disposition

Two runs of dispersion_transfer.py matched across 251 decisions from
2019-01-02 to 2023-12-19. The synthetic null, injected dependence,
unavailable-label perturbation and scalar reconstruction checks passed.

Adding style dispersion reduced sector log MSE 0.47% overall (adjusted
p .864), but increased error 6.12% in the later half and 3.24% excluding
2020 windows. Adding sector dispersion increased style error 0.80% overall
(adjusted p 1.0), and 0.76% excluding 2020. Reject both additions.
The baseline was a comparator only and has no standalone validation here.
No portfolio experiment warranted. Retain the source failure separately.

## Baseline decomposition registered after the failed cross-panel test

Reuse the same windows, inputs, outcome, checks and fit dates. This is
a new exploratory comparison prompted by the existing baseline. Compare
own plus SPY to SPY alone, own plus SPY to own alone, and own alone
to a trailing 20-interval log mean dispersion forecast with no fitting.
Own and SPY each supply both existing windows. Each panel contributes
three paired tests. Use the same gates with multiplicity factor six
and seed 866. Reconcile the full baseline loss to the previous study
and independently solve each regression using normal equations.
Do not treat the two ETF groups as independent confirmations.

For practical interpretation, flag high dispersion when the own plus
SPY forecast exceeds the 75th percentile of already matured training
labels. Report alert count, realized outcomes above that same threshold
and precision versus unconditional prevalence. No substitute gate.
This measures relative risk for individual holdings versus peers and
does not predict which holding wins. No allocation or ranking.

## Decomposition and methodology review

dispersion_baseline.py reproduced the comparator losses exactly. All
forecast solver checks passed and two runs agreed. Across 251 decisions:

| Reduction in squared log error | Sector | Style |
| --- | ---: | ---: |
| Own plus SPY versus SPY | 21.35% | 36.98% |
| Same comparison excluding 2020 test windows | 13.72% | 27.83% |
| Own plus SPY versus own | 0.48% | -1.28% |
| Own versus trailing 20 | 7.72% | 4.42% |

Only the first comparison cleared all checks (adjusted p .0252 and
.0084). Sector warnings hit 38 of 46 but missed 50 of 88 high outcomes.
Style warnings hit 41 of 55 but missed 42 of 83. These are exploratory
risk indicators. SPY alone omits the target's own persistence. Always
include the simple trailing forecast before crediting model complexity.
Neither this nor the failed cross-panel study demonstrates a gain from
trading. Six advisory designs are registered via dispersion_followup.py.
Next assess coverage, concentration and turnover before portfolio use.
