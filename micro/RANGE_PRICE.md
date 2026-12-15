# Price sensitivity of 2023 stock range alerts

Freeze for D.range1.price before inspecting new results. Add sector-demeaned
log decision close and a sector-demeaned one-cent increment in basis points
(100 / close) to both the original six controls and the augmented range
model. These are two transformations of price, not independent sources
or observed tick rules. They cannot isolate the causal impact of ticks.

Reuse range_alert exact 20:00 ET decisions, 30-day maturity margin,
expanding OLS on absolute return sector midrank, top fifth within each
sector and absolute five percent t+1 to t+6 open event. Apply unchanged
development gate (>=1 percentage point gain, both halves positive,
four-date circular centered bootstrap p times two <=.05, seed 883,
5000 draws), Q4 and mature Q4 gains positive. Compare adjusted augmented
versus adjusted base and direct range separately. Verify original outputs,
scalar price transformations, QR versus least squares and injected and null
effects. This sensitivity check on viewed data cannot qualify a strategy.

## 2023 and earlier-panel freeze

Original scores and two adjusted replays matched. Adjusted gains versus
controls were 1.563 points development (adjusted p 0.00040), 0.790 Q4
and 1.326 mature Q4. Against direct range they were -0.705, +0.200 and
-0.225 respectively. Pass versus controls only.

Before evaluating earlier prices, apply the same price transformations
and models to RANGE_2022, replaying original results. On all 32 scored
dates require lower paired precision improvement >=1 percentage point,
both chronological halves positive, and adjusted p <=.05 under the
same four-date blocks, two comparisons and seed 883. Report mature
subset and stress split descriptively. No new search.

## 2022 result and decision

The earlier panel reproduced exactly twice. Gain versus adjusted
controls was 1.069 to 1.227 percentage points, adjusted p 0.014,
both halves positive. Lower gain was 1.021 points on 28 stress dates
and 1.407 on just four quiet dates. Versus direct range the difference
was -0.407 to -0.199 points. Pass against controls only.

Across both panels, retain range as a candidate movement alert. Price
transformations do not eliminate its incremental value here. Prefer
direct range as the comparator for future work. Neither panel establishes
out-of-sample directional value, trading gains or independent confirmation.
The earlier concentration limitation remains unresolved.
