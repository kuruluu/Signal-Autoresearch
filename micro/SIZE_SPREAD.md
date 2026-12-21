# Trade size and next-session liquidity

Viewed stockquote panels 2022 and 2023. Rebuild snapshots at 09:35 ET
five sessions before outcome. At decision close plus four hours add
21-day through-close mean log volume, mean log transactions, mean
squared log range (logged), and intraday return/log volume correlation
to six quote controls in audit_stock_quote. Add SIZE_DIRECTION raw
intraday return versus log shares per transaction correlation. Predict
next open session 09:35 log half spread bp conditional on usable quotes.
Drop incomplete predictor histories and report coverage. Use same
training, scoring, thresholds as STOCK_QUOTE_FORECAST with two tests.
Check estimates via QR and least squares. No fill or admission claim.
