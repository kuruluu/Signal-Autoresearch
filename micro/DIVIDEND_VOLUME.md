# Dividend payment volume attribution

Descriptive check on the exact observed 2022 and 2023 count pairs. No new signal gate. Decompose relative share volume per session into relative transactions per session and shares per transaction. Compare five sessions after decision with the preceding twenty ending on decision. Calculate shares per transaction as aggregate shares divided by aggregate trades within each window. Use log ratios and subtract the matched peer. Require additivity and reconciliation of every count gap, no new exclusions. Report both calendar halves, equal-date and pair-weighted means, synchronized descriptive 95% intervals on pair-weighted means (5000 circular 20-session draws seed 929, include empty decision dates and exclude six-session end buffer). Test synthetic offset and common-scale controls. These ratios of vendor fields do not establish trade-level size, impact, spreads or fill quality.

## Results

All 8636 observed pair identities and original count gaps matched. Synthetic offset, scale and replay checks passed. Geometric relative changes in percent with descriptive pair-weighted intervals follow.

| Year | Count | Volume | Shares per transaction |
|---|---|---|---|
| 2022 | -1.29 [-2.41,-0.15] | -2.76 [-4.17,-1.33] | -1.48 [-2.29,-0.81] |
| 2023 | -1.68 [-2.61,-0.83] | -3.08 [-4.48,-1.70] | -1.42 [-2.19,-0.57] |

Both components contributed to lower relative volume in all four half-years. Equal-date volume gaps were -1.64% and -2.42%. The components are mechanically related. Do not count them as separate confirmations. The result warrants a test of whether payment information improves future volume forecasts beyond historical volume and calendar controls. It does not establish an execution advantage or revive the failed activity rule.
