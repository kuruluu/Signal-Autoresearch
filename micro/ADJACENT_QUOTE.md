# Adjacent-session 2021 spread transfer

Freeze before acquisition. New 2021 quote schedule on viewed daily
bars. PANEL_2021 formations, four names per sector by ascending SHA256
of date pipe symbol, excluding two renamed roster symbols with
post-snapshot renames identified from historical action metadata
to avoid literal ticker ambiguity. Static exclusion for audit only.
At decision evening use 09:35 ET quote that day for next session
09:35 ET log half spread. Same ten-second SIP window, strict prior
five-second freshness as DAILY_QUOTE. Compare six quote inputs alone
vs adding four archived daily terms. Train on first 25 dates, test
last 25, equal date MAE in bp from exponentiated forecasts.
Require >=80% prior and conditional outcome coverage, >=22 test dates,
>=1% MAE improvement, positive both halves, removal of three best
dates and widest 1% of spreads. Centered circular four-date bootstrap
20000 draws seed 935 p<=.05. Additional descriptive log MSE. This is
an exploratory schedule transfer. No forward confirmation or trading.
