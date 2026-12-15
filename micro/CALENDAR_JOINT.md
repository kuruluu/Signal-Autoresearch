# Calendar complementarity diagnostic

Register before joint fit. All six standalone forecasts on overlapping dates are already viewed. Use the unchanged 2019-20 training, 2021-23 test schedule, inputs, labels and controls of CALENDAR_VOLUME. Add all three flags together with no interactions. Compare full to baseline and each model omitting one flag. No subset selection, quarter conditioning or alternative date rules.

Require >=0.5% overall MSE gain against baseline, positive gains in both halves against each comparator, positive slopes, and centered one-sided circular bootstrap p times eight <=.05 for each comparison in both panels. Same 5000 draws and 20-date blocks, seed 931. Report annual gains and MAE reduction. Verify OLS using QR and independent residual projection, synthetic null and planted controls, and exact reconciliation of the six original statistics. Post-selection only. No portfolio or forward admission.

## Disposition and review

The combined model reduced MSE by 1.420% for sectors and .518% for styles but adjusted p was .590 and 1.000. Style deteriorated in the second half. Both panels deteriorated in 2023 (-.512% sector, -2.092% style). Reject joint admission. Each fit passed numerical checks and both runs matched.

Relative to a model already containing both month boundary flags, third Friday reduced MSE by .966% and .383%, with positive halves and adjusted p .0448 and .0112 respectively. This specific comparison passed within the diagnostic family. The sector contribution was negative in 2023 (-.590%). These are conditional comparisons on previously selected history. The first and last flags did not independently meet the paired requirements. Do not infer trading value or drop controls based on these results.

Across standalone, concentration and joint diagnostics, the next material question is whether the conditional Friday pattern transfers to another time period or a separate asset panel. Retain the original failure and require prespecification before testing any such transfer. Both first-weekday worker completions matched the six-model audit and Nemotron correctly judged both numerical comparisons.
