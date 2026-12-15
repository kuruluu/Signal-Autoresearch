# Maximum daily return and subsequent relative performance

[Bali, Cakici and Whitelaw (2011)](https://www.sciencedirect.com/science/article/abs/pii/S0304405X1000190X)
reported a negative relation between the previous month's maximum daily
return and subsequent returns. Test the mechanism on a static liquid US
stock cohort in 2023. This short, already viewed panel, sector matching,
rolling windows and price-only signals limit comparison with the paper.

Freeze prior to scoring. At 20:00 ET every fifth session starting January
3 and separately October 2, rank negative maximum simple daily close
return over the last 21 intervals within each of 11 sectors. Exclude
known structural events including ambiguous cash in those intervals.
Use prior stock coverage eligibility. Residualize centered ranks on
an intercept and ranks of same-window volatility and compounded return.
Test both raw and residual scores versus ranked total returns at next
open through five and twenty intervals later. No dividend predictor.
Retain uncertain outcomes via stock_pair.bounds. Equal sectors then
equal dates. Require mean lower correlation >=.02, positive halves and
each sector omission, centered upper tail times four <=.05 on 5000
circular blocks of four dates for five sessions or eight dates for
twenty sessions, seed 878. Use corrected Jan-Sep labels as primary,
original as sensitivity. Require positive Q4 lower means as a separate
direction check and report Q4 exits with 30 days of reporting margin.
No Q4 significance inference, no pooling. Compare synthetic tied ranks,
known negative MAX effect, residual orthogonality and scalar computation.
No funding, orders, alternate signs or window selection.

## Results and review

maximum_return.py matched on two runs. At five sessions, 18,394 observed
labels included 85 revisions. At twenty, overlapping windows generated
16,857 observed labels with 183 revisions. The four Jan-Sep correlations
were negative even at the favorable endpoint. Lower limits were -.0150
raw and -.0097 residual at five sessions, -.0220 and -.0252 at twenty.
All four failed. Reverting to original cash did not change any conclusion.

Full fourth-quarter signs were negative. Excluding exits in the last
30 days left only eight and five dates respectively, with positive
residual means. This changes the time period as well as reporting margin,
so the difference cannot be attributed to delayed cash. Retire the return
rule without inversion. Keep the forecast of future downside magnitude
as a separate hypothesis. No observed probability or ranking benefit
has been established.

## Advisory quality check

The asymmetry advisory predicted lower relative returns instead of
absolute movement. Preserve it as off target. maximum_review.py reports
lexical target mismatches. With --register it enqueues one clarification
per flagged original. Two registrations created one task for asymmetry.
The check requires manual interpretation and does not approve proposals,
modify prior results or run automatically with the worker.
