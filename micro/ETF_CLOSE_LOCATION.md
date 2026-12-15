# Closing pressure and relative five-session performance

Exploratory registration on previously viewed sector and style ETF panels. Persistent demand may push closes toward daily highs and predict next-week outperformance. At 20:00 ET use five-session mean of (2 close - high - low)/(high - low), zero for flat days. Keep the signed continuation hypothesis. Control for one-day raw close return, momentum, risk and relative dollar volume using existing diagnostics rank ridge. No tuning.

Use both nine-fund panels on direction_transfer's 248 dates through 2023. Forecast total returns from next to sixth open. Use 78 initial dates, one-date embargo and 26-date refits. Compare augmented vs control Spearman IC at each of 170 test dates. Require mean incremental IC >= .01, positive augmented IC and incremental IC in each half, positive median fitted pressure coefficient and one-sided centered eight-date circular bootstrap p times two <=.05 (5000 draws seed 920) in both panels. Shared dates preclude independent confirmation. Verify pinned inputs, scalar formula, synthetic controls, augmented least squares and replay. No portfolio until a pass.

## Disposition

Reject continuation for portfolio translation. Across 170 test dates mean rank IC reached 0.05245 for sectors and 0.05340 for styles. Incremental IC +0.01324 and +0.00089 had adjusted p .523 and .924. Both median fitted coefficients were positive. However the incremental sector result went from +.03412 to -.00765 and style from +.01884 to -.01706. Shared dates make common deterioration possible. Do not invert or optimize. Endpoint, midpoint and flat-bar fixtures, scalar feature and cash labels, two least-squares comparisons per panel and exact replay passed. No trades.
