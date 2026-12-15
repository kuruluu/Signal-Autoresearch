# Natural prevalence stock volume test

Before scoring freeze the two annual universes and daily eligibility of dividend_payment and dividend_transfer, same six-session end buffer. Each eligible stock-date counts once. Keep all names including nonpayers and issuers without prior payments. Flag only the first session strictly after both payment and processing of a positive ordinary domestic original-symbol dividend, within seven calendar days of payment. No prior payment or peer match required. This is a retrospective availability proxy. No selection of other windows.

Use unchanged dividend_forecast predictors, target, OLS, 2022 fit and frozen 2023 evaluation, date-block inference and every original threshold. Exclude invalid input windows, structural actions during the five-session target and incomplete future volume. Report missing counts by flag, require >=99% coverage in both groups. Check indicator against matched flags, feature truncation, target reconstruction, injected and null coefficients, QR and replay. Previously viewed, no live eligibility. Negative findings stay recorded.

## Population readout

An initial string-array maximum failed before scoring. Replaced it with ISO string ordering. Inputs, specification and thresholds unchanged. In the corrected run, 121772 training and 121527 test rows were observed. The 1468 test payment rows accounted for 1.208%. Minimum coverage exceeded 99.86%. The fitted payment coefficient was -.01886.

MSE improvement 0.00680% overall (first half 0.00717%, second 0.00644%), 0.9400% on flagged rows and -0.00266% elsewhere. Relative MAE improvement -0.00152%. One-sided p .0670. The 11.38% improvement over zero change was mostly captured by controls. Reject under the original gate. This comparison changes both training and evaluation weights and broadens the universe. Differences from the paired result cannot be attributed to prevalence alone. A payer-only rule would require a new independently justified test. No claim of executable savings.

Two corrected runs matched exactly, including the original selected-pair replay, timing checks, indicator reconciliation, QR and synthetic controls.
