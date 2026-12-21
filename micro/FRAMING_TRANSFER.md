# Market framing US transfer 01

Source and limitations in FRAMING_NOISE.md. This transfer tests whether
a smaller absolute difference in ETF slopes predicts superior relative
returns. Use the existing sector and style discovery2 panels, viewed
2019-2023 schedule of 248 decisions per panel, nine names, 20:00 ET.
Use 63 daily open-to-open total returns through decision open with
ex-date cash, zero short-rate proxy, SPY for the market. Longer than
the paper's month to improve sign coverage. Reject missing data, fewer
than four observations per sign, singular fits or zero standard errors.
Use intercept, SPY, positive part of SPY. Control for seven original
direction_pipeline features, full-window linear SPY slope and residual
SD from the piecewise regression. Test negative absolute gap and its
negative absolute t statistic separately. Require both, no selection.
Rank within date, center and standardize each input. Training and
forecast via auto_discovery.forecast with previous immature label
purged. Target total return from next open to sixth open. Require 170
evaluation dates and agreement between independent ridge solvers.
Use exact_replay.score, seed 819, eight-date blocks, 20000 draws and
264 multiplier as in historical screen for comparability. Require
incremental mean rank IC >= .01, positive full and incremental IC
in both halves, positive median slope and adjusted p <= .05 in all
four screens. Diagnostic only. No trading, cost claims or promotion.
