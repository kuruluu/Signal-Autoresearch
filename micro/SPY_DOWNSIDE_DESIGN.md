# Standalone downside confirmation feasibility

Design study only. No new observations, registration of a live hypothesis, or changes to frozen range protocol. Simulate a hypothetical new family of two candidate tests with equal Bonferroni shares (one-sided .025 each). Only the downside candidate is simulated. This does not retroactively assign alpha to existing studies.

One readout at 160 nonoverlapping five-session windows. Sole statistical endpoint is average paired log variance squared-error reduction versus the strong range model. Use 5000 circular eight-window bootstrap draws seed 918, centered one-sided p. Practical eligibility additionally requires at least 1% relative MSE reduction and positive QLIKE reduction. Report half signs descriptively. No early looks.

Use earlier and later historical loss distributions separately as simulation templates. For each era and outer circular block length 4, 8, 16 draw 2000 histories with seed 919. Shift loss and QLIKE reductions to centered null, half and full empirical effect. Include a conditional unadjusted .05 sensitivity only. Check direct vs compressed bootstrap and replay. A design warrants further review only if every template has statistical null rate <=3.5% and full-effect practical plus statistical passage >=80%. This screening tolerance includes simulation noise and is not proof of error control. Preserve selection caveats and avoid tuning duration.

## Decision

Decline enrollment. Across the six templates the full-effect passage rate was 10.95% to 14.50%, half-effect 5.05% to 7.80%. Even raw significance at .05 alone reached only 16.95% to 23.45% under the full effect. Statistical null rejection ranged from 2.00% to 4.25%, exceeding the 3.5% screening tolerance for earlier-history blocks of 8 and 16. This sensitivity audit cannot establish actual future performance or rule out weak effects. No threshold edits or extensions on the same data.

The initial run stopped before scoring when outer draws had source-history length. The corrected implementation draws exactly 160 windows from the entire era. Two corrected runs matched, with direct bootstrap checks and original aggregate replay.
