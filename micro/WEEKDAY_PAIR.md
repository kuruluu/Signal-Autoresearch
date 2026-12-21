# Weekday momentum transfer

https://www.paris-december.eu/sites/default/files/papers/2024/5590_xz2020_2024_complete.pdf
Same-Weekday Momentum, motivation and formation discussion. Exploratory
adaptation to static US panels and two-session exposures. Avoid
split jumps in historical daily signals by using intraday simple returns.
At 20 ET take previous 220 sessions ending t-21 inclusive. For each
stock subtract average intraday return on remaining weekdays from
average on weekdays of t+1 and t+2. Use exchange calendar, assumed
scheduled closures known (diagnostic). Placebo rotate weekdays by two
modulo five. Residualize sector ranks separately against full formation
mean, volatility and 21-session close return ranks with intercept.
Evaluate t+1 open to t+3 open total return with BASELINE_PANEL and
BASELINE_2021 filters and bounds. No further exclusions. Equal dates
and sectors. Require conservative mean IC >=.02 and positive paired
difference each year, both halves positive for both endpoints.
Centered circular bootstrap blocks four, seed 819, 20000 draws,
six comparisons <=.05 each. Viewed history. No trade or promotion.
