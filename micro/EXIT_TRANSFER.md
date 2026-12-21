# SPY timing transfer 01

After observing market attribution on sector exits, test both panels
on the same 170 dates with no retuning. At 20:00 ET sort previous and
current reduced forecasts into top three. A scheduled exit is in the
former only. Flag date when any exit remains in daily reversal top
three. Ignore actual cash holdings. First evaluation date has no
prior position. Require exact match to all 27 archived sector dates
or stop to diagnose. On dates with exits compare equal-date SPY
open t+1 to open t+3 total returns between flagged and unflagged.
Require >=15 dates per group, positive difference in both halves,
and centered one-sided circular block p times two <=.05 for both
panels. 20000 draws seed 819, eight dates, require >=19900 valid.
Report style-only flagged dates excluding sector flags as sensitivity
and joint overlap. Viewed dates, not independent market confirmation.
No orders or portfolio admission.
