# Dollar range transfer 01

Blau and Whitby, DOI 10.1371/journal.pone.0188517. See DOLLAR_RANGE.md
for original design and prior simulation. Freeze a modern proxy before
scoring. Separate viewed 2022 and 2023 static US stock panels as in
range_2022_panel.load and stock_reversal.inputs(repaired=True). Existing
source checks, 252-session history, $5 close and $1M liquidity apply.
Use every fifth decision from first session of each year with six
sessions remaining. Require 45 dates per year, all 11 sectors per date,
at least 12 eligible names per sector. Exclude known structural events
during the 21 returns, using only records posted by decision day.

At 20:00 ET form log of highest trade high minus lowest trade low
during 21 sessions. No quote or exact replication claim. Indicator H
is top floor(n/3) by maximum daily close return over 21 intervals,
ticker ascending tie break. Fit within sector/date. Controls are intercept,
log close, H, H times log close, maximum daily return, 21-session return,
daily return standard deviation and log mean dollar volume. Add log
range and its H interaction. Main statistic is minus the interaction
coefficient. Also require negative combined high-group slope. Cross-check
using log proportional range. Reject singular designs. Average sectors
equally then dates equally. Outcome is total return from next open to
sixth open, clipped at +/-20%. Subtracting common SPY return after
clipping cancels in slopes. Missing or disrupted outcomes are assigned
the full clipped interval with worst-case bounds per coefficient.

Both annual lower means must be positive for each statistic, with
positive halves. Require one-sided centered four-date circular block
p times four <= .05 on each lower series, 20000 draws seed 819.
No trading or promotion. This tests an association only. Costed
portfolio validation and incremental forecasts require new registrations.
