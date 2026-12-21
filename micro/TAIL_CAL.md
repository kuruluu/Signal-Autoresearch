# Five-session downside probability

Nemotron 61339, DOI 10.1371/journal.pone.0008243. Mechanism transfer
from a volatility mixture to risk forecasting. The paper does not
supply this SPY trading rule. Fixed Student t with five degrees of
freedom (finite fourth moment) and Gaussian, zero drift, identical
variance from last 20 open-to-open total returns through decision
day open times five. At close predict next open to sixth open simple
total return <= -2%. Every fifth session starting index 505. Expanding
historical frequency benchmark from all overlapping five-day outcomes
ending through decision open. No 2016 straddles, pre-2016 and later
through 2023 scored separately. Compare Brier loss, calibration and
halves. Require >=1% reduction against both controls, positive both
halves, centered eight-observation circular bootstrap 20000 draws,
seed 819, four comparisons Bonferroni <=.05 each. Viewed diagnostic
only. Equal volatility implies identical ordering, so this tests
probability calibration, no trading or promotion.
Synthetic check CDF by integration and forecast scoring on planted
Student and Gaussian paths before historical replay.
