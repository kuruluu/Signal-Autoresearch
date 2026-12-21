# Local network structure and loss forecasts

Nemotron PDF.679, https://doi.org/10.1371/journal.pone.0292327
Publisher equations 4-7 and 13. Reproduce network statistic exactly
for nonisolates. Raw 21 close log returns, Pearson above .5, no loops.
Q = 1 - 2 sum absolute degree gaps / sum pairwise degree hypotenuses.
Isolates set zero with explicit flag. Viewed US panels. Test incremental
forecast instead of paper's in-sample multiple correlation. Include
Q and positive part above .6. No lag search. Compare base constant,
degree fraction, isolate flag, log 21-day volatility, log 21-day
range RMS, and 21-day log return. Train pooled 2021 only. Freeze for
2022 and 2023. First target next close negative log return floored at
zero, excluding structural events. Second next open through sixth open
loss on cash-inclusive return. Both capped at .1. Missing outcomes
excluded from training and bounded [0,.1] in paired test loss. Clip
predictions to same range. Test equal date MSE reduction using worst
paired loss difference divided by upper base MSE. Require >=1%,
positive halves, centered circular four-date bootstrap 20000 draws
seed 819, four tests adjusted <=.05. Retain original sector schedules.
No trade or promotion.
