# Does a range alert matter within the same ticker?

Motivation from the concentration check. A cross-sectional improvement
could reflect stable differences between companies. Freeze before
scoring. Use all 49 range_downside decision dates per annual roster.
Alert is top fifth within sector by prior 21-session mean squared log
high/low through 20:00 ET today, alphabetical ties. Event is absolute
total return >=5% from t+1 open to t+6 open. Use the unchanged parent
membership, corporate action filters and labels.

Estimate a descriptive linear probability coefficient on alert after
partialling out ticker and sector-date fixed effects, continuous
sector rank of 21-day close volatility and top-fifth volatility flag.
Equal weight to sector-dates. Project using all eligible observations
without labels, so unobserved binary events can be bounded exactly
by the sign of each residualized alert weight. Report raw flagged versus
unflagged contrast and fraction of tickers changing alert status.
This full-panel attribution is retrospective and cannot be a live input.

Require lower coefficient >=1 percentage point in both years, positive
contributions in each chronological half and after removing any one
ticker contribution at fixed weights. Use 5000 four-date circular block
draws seed 898, centered upper p times two <=.05. Inference conditional
on full-panel weights, not a correction for all prior searches. Test
planted and null effects, compare small unbalanced projection to dense
least squares, verify orthogonality and replay both panels. No promotion.

## Result and workflow decision

Replayed exactly. The unadjusted event gap was 14.21 to 14.61 percentage
points in 2022 and 14.75 to 14.92 in 2023. With the joint controls,
bounds were -0.420 to +0.111 and +0.622 to +0.754 points respectively.
Adjusted p values 1.000 and 0.687. Only 52.0% and 56.9% of tickers ever
changed alert status. Even the favorable missing-label endpoints miss
the practical gate. Fixed effects and volatility were applied together,
so the reduction cannot be assigned exclusively to ticker identity.
The prior price sensitivity and concentration checks address different
questions. Keep range as a cross-sectional benchmark. No timing upgrade.
Next compare slow risk ranking and fast alerts prospectively within the
historical clock, with explicit switching costs and coverage checks.
