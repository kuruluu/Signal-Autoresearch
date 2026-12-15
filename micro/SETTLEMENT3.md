# Settlement intervention

Post hoc diagnostic on the large-trades and volume interaction in execution3.
Before running the new scenarios, compare the historical simulation convention
of T+2 cash release with a T+1 counterfactual. All sales become available at
the next modeled opening after the specified session lag. No same-open reuse.
This is an experimental assumption, not a broker guarantee. Keep the same
predictions, decision dates, cost of 15 bp per side, 2 percentage point buffer,
dividend policy, prior-close sizing, cash reservation and daily retries.

Implement an independent funded replay and require original T+2 orders, capital,
costs, idle cash, drawdown and linked SPY exposure attribution to match both
universes. Compare net annualized advantage and linked contributions from
invested exposure, beta tilt, residual weights and fees. Report both halves
and paired date-block intervals at each lag. Require positive halves and
positive lower intervals at both lags in both universes for timing robustness.
Do not tune timing, choose favorable panels, infer predictive skill from this
exercise or promote any strategy. Keep the frozen simulator intact.

## Results

The T+2 reference reproduced the frozen original order histories and exposure
attribution. Two complete runs produced identical aggregate results and 16
identical CSV exports. The T+1 style gap was +1.100 percentage points
annualized, versus +0.597 under T+2. The descriptive paired interval for T+1
was +0.459 to +1.706 points. T+2 included zero. The linked SPY exposure
contribution increased from $223.10 to $404.17 of a $459.37 terminal gap.
The T+1 trial earned 9.954% annually, below SPY at 11.481%, with 22.92%
drawdown. One favorable selected scenario does not establish an edge.

The T+1 sector gap was +0.055 points versus +0.057 with T+2. Both first
halves were negative and both intervals included zero. The robustness rule
failed. Faster cash reuse alone did not eliminate the style advantage.
Timing and whole-share allocation remain plausible mechanical explanations.
No promotion. Reproduce with python micro/settlement3.py in the guarded
paused slot with single-thread BLAS and the existing execution3 exports.
