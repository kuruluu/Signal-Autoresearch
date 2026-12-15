# Relative recovery after a large intraday loss

Freeze before testing. Use the two pinned nine-ETF panels separately on
identical eligible sessions from January 2019 through six sessions before
year-end 2023. Existing retrospective membership and reused dates apply.
At 20:00 ET select ETFs with open-to-close move <= -1% rounded to 12
decimals. Compare equal-weight subsequent arithmetic total return from
next open to sixth open against remaining peers within each panel. Give
one vote per date with both groups. Uniform selloffs have no relative
contrast. Common additive market shocks cancel, unequal betas may remain.

Use 5000 synchronized circular 20-session block draws of calendar rows,
including no-contrast sessions, seed 863. Report centered one-sided p
times four across two panels and full vs excluding decisions or outcomes
in 2020. Require >=100 contrast dates, both chronological halves positive,
adjusted p <= .05 on both samples per panel. Report selected minus SPY and
fraction of positive dates as descriptions. Synthetic checks for common
shocks, injected return and missing contrasts. No funded result or ranking.
If relative recovery fails, separate this from timing broad market rebounds.

## Disposition and three-test review

Run selloff_peers.py with the guarded idle slot. Two runs matched and
the synthetic controls passed. Gross five-session spreads in basis points:

| Group | Dates | Spread | 95% block interval | Adjusted p |
| --- | ---: | ---: | ---: | ---: |
| Sector | 559 | 16.44 | -4.62 to 37.45 | .264 |
| Sector excluding 2020 | 418 | 13.82 | -9.15 to 37.58 | .526 |
| Style | 271 | 13.93 | -5.43 to 34.25 | .337 |
| Style excluding 2020 | 208 | 3.79 | -13.15 to 22.10 | 1.000 |

All four failed. The later half averaged only 8.08 bp for sectors and
1.66 bp for styles. The shift test in OVERNIGHT_TRANSFER.md supported
SPY timing overall. The conditional sign test missed the robustness
threshold outside 2020. The relative test here provides no reliable
selection advantage. Neither relative spread is a portfolio return.
Retain the three tests as related evidence, avoid threshold tuning and
move on from standalone five-session ETF reversal. A future combination
should test incremental value on separate evidence before allocating.
