# Pre-open timing audit

After inspecting linked exposure returns, test the mechanism on the same
850 sessions. No new validation claim. Use original 15 bp books as primary.
Report 0 and 5 bp, both slower phases and stale scores without selecting.
Use requested orders (including unfilled limit buys), previous holdings,
prior close marks and prior NAV. Never use the upcoming opening price,
fill status or earned overnight dividends to construct the forecast.
Assume all requested orders fill at prior closes for this exposure estimate.
Decompose into the negative share of equity tied up in projected net sales
plus yesterday's net sales (T+2) and the remainder. That remainder includes
rounding, reserves, dividend balances and policy choices. This is a mechanical
proxy, not a causal intervention.

Calculate annualized centered covariance with next open-to-open SPY total
return in basis points. Report both halves, paired circular 40-session
block intervals and one-sided p times 36 (2 panels x 6 arms x 3 series).
Use 5000 resamples and seed 711. Decompose the actual linked SPY contribution
using the same weights as EXPOSURE3.md. Those ex post links are for accounting
only. Require positive halves and adjusted p <= .05 on both primary panels
for a timing lead. Never treat this as evidence for a standalone investment
strategy. Account histories are simulated and forecast availability assumed.

## Results

Across original style books the $223.10 linked SPY term decomposes into
$258.30 from planned exposure and -$35.21 from opening surprises (rounded).
The plan includes $94.50 of projected settlement and $163.81 remaining.
Sector contributions were $32.87 planned, -$2.35 surprise, $46.00 projected
settlement and -$13.13 remaining. These components reconcile to exposure3,
not the entire portfolio gain. They do not measure the causal value of T+2.

Planned exposure covariance was positive in both halves and all six schedules
on both panels, including stale scores. The primary style estimate was 56.9
annualized bp with a descriptive interval of -3.1 to 119.1 bp. The corresponding
sector estimate was 7.8 bp, interval -10.5 to 27.4 bp. The style remainder
interval excluded zero before adjustment but its adjusted p was 0.252.
No test passed. These are covariance diagnostics, not investable returns.
Mechanically induced exposure can also track SPY without fresh forecast skill.

Run python micro/exposure_timing.py twice under the guarded idle slot with
single-thread numerical libraries after execution3 and exposure3. Both runs
matched. Synthetic perturbations of opening prices, cash events and fills
left the contemporaneous forecast unchanged. Positive and negative timing
controls separated. Pre-open NAV rolls to actual opens and both panels
reconcile on all six scenarios. No new market observations or orders.
