# Probability of a large five-session sector deviation

Registered after the dispersion attribution. This is an exploratory
forecast test on the same 251 decisions. Event = absolute deviation of
the top-three 126-session momentum basket from equal nine >= 1 percentage
point over t+1 open to t+6 open, dividends included. No direction claim.

For each decision fit on the last 252 daily origins ending at t-6 inclusive.
Use Laplace-smoothed rolling prevalence and three logistic models.
Inputs are log 20-session mean SPY squared return, then add log trailing
mean squared daily active return of the current three versus nine (use
each origin's own roster looking back), then add log average daily
cross-sectional sector variance. Floor all mean squares at 1e-12.
All inputs end at the decision open, known by 20:00 ET. Standardize
on training only. Penalize slopes by half squared norm in summed loss.

Primary contrasts in Brier score are SPY vs prevalence, roster plus
SPY vs SPY, full vs roster plus SPY, full vs prevalence. Require 1%
relative reduction, both halves and excluding 2020 windows positive,
centered one-sided p times four <= .05 in synchronized eight-decision
circular blocks, 5000 draws seed 869. Report mean prediction, frequency,
fixed fifth-width reliability bins and log loss. No threshold search.
Check injected and null controls, score equations, cutoff perturbation
and prior portfolio reconciliation. No orders or ranking.

## Disposition and three-part review

Two runs matched. There were 90 events in 251 decisions (35.86%).
The full model averaged 39.00%. In its 60-80% bin it predicted 67.66%
versus 45% observed across only 20 cases. Adding dispersion to the
roster plus SPY increased Brier loss by 5.19%, including increases of
6.19% and 4.34% across halves. No registered contrast passed.
Reproduce with dispersion_probability.py in the guarded idle slot.
The training roster is recomputed at every origin using then-known data.

Together with the signed and funded attribution results, this closes the
current sector overlay investigation. The association with absolute
tracking deviations adds no demonstrated directional, implementation or
incremental probability advantage here. Keep later research focused on
different mechanisms with direct target-history controls.

Nemotron's calibration proposal arrived separately. It proposed same-week
non-alert controls and omitted the requested prevalence benchmark. The
five-session grid supplies at most one decision per regular trading week.
Reject this design. dispersion_review.py flags missing elements for manual
review without modifying task history. Keyword triage cannot validate
research designs. The independent probability protocol above is unchanged.
