# SPY aggregate range transfer

Cross-sectional range alerts were useful movement comparators but weak
timers. Test a separate market-wide risk forecast. Use pinned Yahoo OHLC
and dividend inputs from MONTH_HISTORY. Decisions every fifth session
from index 63 (zero based), 20:00 ET. First 104 eligible completed
windows for training. Expanding OLS, training exits strictly before
decision. Target log mean squared daily SPY open-to-open total returns
over five intervals from t+1 to t+6. Exclude crossing 2015/2016
windows from scoring. Report 1993-2015 and 2016-2023 separately.
No sealed observations. Both periods previously viewed.

Compare log mean squared close-to-close total returns over trailing
5, 21, 63 sessions plus trailing 21-session compounded total return
and intercept versus adding log mean squared log high/low over five
sessions. Close data through decision session in both arms. Verify
finite positive OHLC and inspect inconsistent rows before forecasts.
Require >=1% log MSE reduction per period, positive halves, positive
after omitting each calendar year, median added slope positive,
mean QLIKE improvement positive using training residual smearing,
centered circular eight-decision bootstrap one-sided p times two
<=.05 with 5000 draws seed 903. Verify scalar labels, QR agreement,
synthetic null and planted effects, future invariance and replay.
Only consider allocation research after both pass. No trade inference.
