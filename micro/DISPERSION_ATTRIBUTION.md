# Direction and implementation diagnostics

Freeze after the failed diversification test. Same 251 decision dates,
75 trailing warnings, holdings and dividend rules as dispersion_book.
No new parameters. Is the five-session gross top-three minus nine spread
directional? Compare alert versus quiet mean signed spread and probability
of underperforming. Separately compare unconditional contributions from
positive and negative parts of the spread (negative magnitude reported
positive). Use 5000 synchronized circular eight-decision blocks seed 868,
centered two-sided tails times four. Require adjusted p <= .05 and sign
agreement across halves and excluding windows touching 2020. A magnitude
difference alone cannot establish direction. Report absolute basket losses
as descriptive context. Reconcile prior absolute deviations.

For each overlay minus unchanged top-three terminal dollar gap, bridge
frictionless five-session reinvested targets to zero-cost funded execution,
then to actual fills with fees added back without reinvestment, then net.
Step one includes rounding, settlement, dividend availability and limits.
Step two mixes cost-driven order changes and foregone compounding. Last
step is direct fees on actual trades. Report both existing fee levels.
Reconcile original terminal values and ledger fees. No strategy selection.

## Disposition

dispersion_book.py reproduced after extracting setup. Two runs of
dispersion_attribution.py matched, including checks against prior gaps,
balances and order fees. Compare 75 alert and 176 quiet windows.
Top three minus nine averaged +12.02 bp versus -0.07 bp. Excluding
2020 windows reduced the difference to +0.41 bp. Underperformance
occurred in 45.33% versus 52.27%. Neither signed contrast passed.
Positive-part contribution rose by 34.37 bp (adjusted p .0528),
negative magnitude by 22.28 bp (p .2168). Preserve the former as a
near miss only. This decomposition is consistent with greater dispersion
in both directions. No evidence to reverse the diversification rule.

At 15 bp per side the alert policy ended $1,227.44 below the unshifted
account. Frictionless allocation accounted for -$976.22, zero-cost
execution constraints -$204.32, cost-driven path effects -$60.89 and
direct fee savings +$13.98. At 5 bp the same first two contributions
plus +$45.04 and +$1.96 left -$1,133.54. Rounding is display only.
Most of the gap predates implementation costs. Retire this allocation
rule. Keep the relative-risk indicator separate from directional research.
