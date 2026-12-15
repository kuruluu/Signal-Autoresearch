# Quoted cost sensitivity plan

Set during collection before scoring. Verify selected quote validity from stored final updates with explicit UTC instants. For complete events decompose change in half-spread bp into a dollar width and a midpoint denominator component using the symmetric two-order average. Report change in log minimum displayed bid/ask size, same four quotes. No inference on actual depth beyond best prices or executable fills.

For incomplete events allow each missing half-spread to range independently over [0,10] and [0,50] bp while retaining every observed cost. These illustrative stress ranges are assumptions rather than guaranteed bounds. Average all events within date, then all scheduled event dates. Contrast with the original complete-case statistic. Check timing and locked, stale, zero size, empty and malformed synthetic cases. No new admission rules.

## Results

Run dividend_quote_audit.py in the guarded idle slot. The archived inputs are digest pinned. Both runs matched exactly. Independent timestamp checks, synthetic controls and arithmetic reconciliation passed. The dollar-width component contributed +.41987 bp and the midpoint component -.00120 bp. Relative minimum displayed size fell 2.58% geometrically on complete cases. Missing-leg scenarios spanned [-1.548,1.516] and [-6.732,8.589] bp. Neither excludes zero. Retain the failed result without selecting alternate quote times or changing freshness criteria.
