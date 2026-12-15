# Relative exposure on falling SPY sessions
Exploratory on viewed sector and style ETF panels. Four tests. On each
fifth trading session from first 2019 session, at 20:00 ET use returns
through that open. Use 126 prior daily open-to-open arithmetic total returns
(cash on ex-date). End 2023. Predict relative sensitivity to falling SPY
over five daily intervals from t+1 to t+6 opens. Predictions made for every
window. Score only negative SPY intervals, with zero loss on other intervals.
SPY direction is unknown at decision. This is conditional risk estimation,
never a direction or trade signal.

Cross-sectionally demean daily fund returns. Minimize pooled squared
errors of these returns minus predicted relative exposure times realized
SPY return on down days. Estimates use expanding OLS on fully matured
windows ending strictly before t, updated every decision. ETF intercepts,
21 and 126 day betas (uncentered sum of products / sum SPY squares) and
log ratios of ETF to SPY RMS over both horizons. Demean features across
funds. Test one addition at a time. Asymmetry is 126-day downside minus
upside beta. Recency is 5-day minus 21-day beta. A positive coefficient
is expected for each. SPY outcomes used for loss only outside training.

Train from first 2019 decision, score 2021-23. Equal decision loss summed
over intervals and funds. Require >=140 test windows, >=1% reduction,
positive reduction in both chronological halves, positive median added
slope and adjusted p <=.05. Centered circular bootstrap of paired loss
differences, eight decisions, 5000 draws seed 763, Bonferroni four.
Require both panels to pass for follow-up. Synthetic planted effects,
no-effect controls and chronology perturbation. No portfolio promotion.
