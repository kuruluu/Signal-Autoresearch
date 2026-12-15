# Pre-activation operating characteristics of the unsigned SPY test

Design diagnostic only. Do not modify the frozen files, enroll a trial
or inspect forward observations. Recreate the 401 historical forecast
loss pairs from the pre-2013 frozen fit and reconcile original scores.
Generate 2000 histories of 160 decisions for each circular block length
4, 8 and 16 using seed 909. Preserve the paired baseline squared loss,
squared loss reduction and QLIKE reduction sampled together. Test
three mean shifts of both reductions (centered null, half observed
average, full empirical). These are synthetic loss differences, not
new market prices. The half-effect case is a sensitivity to selection.

Apply the proposed rule exactly to each history. Use the same 5000
eight-window circular draws seed 908 per test. Verify compressed counts
against direct resampling. Report the individual statistical rejection
rate, complete acceptance rate and Monte Carlo standard error. Flag
null acceptance above 6% or full-effect acceptance below 80% in any
scenario for independent review. No sample-size optimization, new
endpoints or change to the proposed protocol. Results condition on one
viewed historical distribution, not a guarantee of future power.

## Decision

Exact replay passed. Across block lengths 4, 8 and 16 the full-rule
acceptance rates were 4.20%, 4.15%, 3.75% under the centered null,
27.65%, 26.70%, 26.50% at half effect and 70.60%, 68.05%, 67.35%
at full effect. Conditional Monte Carlo standard errors were about
0.45 points for null and 1.05 points for full. Full-effect significance
alone was 73.95%, 70.10%, 69.35%. The main sensitivity limitation
persists even before additional criteria. No evidence from this one
null design of excess false acceptance. This does not measure the
project-wide false discovery rate.

Flag for review. A non-pass with 160 observations would preclude
promotion but would not reliably exclude a useful effect. Keep the
unsigned package unchanged. Require separate prospective design
review before enrollment. No interim look or opportunistic extension.
