# Incremental loss prediction from the worst day

D.maximum_review1.downside proposed the direction and two controls.
Codex supplies this independent rejection rule before testing. The old
extreme risk analysis tested residual rank association. Here forecast
sector midrank of max(0,-total return) from next open to sixth open.
Compare expanding OLS with and without the sector percentile of largest
one-day loss (negative part) across 21 close returns. Base uses the six
extreme_forecast controls, 21-day range, and percentile of average loss
across four nonoverlapping five-session close returns ending today.
No signed profit inference. Tie all zero losses.

Follow shock_balance membership, 20:00 ET clock, 30-day maturity margin,
equal sector-date weights, two yearly panels independently. Require 32
forecasts per year after 12 mature dates. Reject unless lower relative
MSE improvement >=1%, positive halves and mature subset, positive median
added coefficient and one-sided centered four-date circular block p times
two <=.05 in each year. Use 5000 draws seed 895. Bound missing test ranks
conditional on fitted predictions. Test synthetic null and injected gain,
compare least squares to QR, reproduce membership and replay. Reused data
only. This adjustment covers the two annual tests, not prior searches.

## Decision

Reject. Observed MSE reduction was 0.0547% in 2022 and -0.0118% in
2023. Even the optimistic bounds fell below 0.08% in both years. The
median partial coefficient reversed sign (-0.0448 then +0.0088).
Adjusted p values were 0.656 and 1.000. There were 21 and 8 unknown
test labels respectively. Historical membership replay, synthetic
controls, QR comparison and exact result replay passed. No inversion,
portfolio change or independent confirmation request. Future tests
should distinguish shock composition from standalone shock size.
