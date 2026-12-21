# Timing decomposition 01

Freeze after ETF omission and delayed-fill diagnostics. Viewed 170
sector dates 2020-07-22 to 2023-12-06. Use unchanged historical
20:00 forecasts, nine names, full versus refitted reduced model for
each of the three registered additions. No horizon refit or selection.
Require exact reproduction of original full-window gain within 1e-10.

Compare incremental Spearman IC on t+1 to t+3 opens with t+3 to t+6
opens. Primary hypothesis early minus late positive. Reuse total
return accounting, ex-date cash, no reinvestment. Decompose ideal
top-three incremental arithmetic return in bp using original entry
capital for both legs, requiring exact additivity. No assumption
that every trade waited two days. No actual fills or portfolio.
Require positive early gain and positive early minus late in both
halves and one-sided centered circular block p times 3 <= .05 on
the difference. 20000 paired draws, block 8, seed 819. Report 95%
descriptive intervals. Overlapping views are exploratory, no promotion.
