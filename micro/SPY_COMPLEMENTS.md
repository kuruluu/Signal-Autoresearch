# Complementary information beyond the five-day SPY range

Freeze before evaluation on previously viewed phase-zero history.
Use the full strong range model in SPY_RANGE_AUDIT as baseline. Three
predefined additions separately and jointly. At 20:00 ET today compute
over the last five sessions including today
1. Log mean squared overnight gap (ex-date cash added to open relative
to preceding close), with 1e-12 variance floor.
2. Fraction of close-to-close total return squared energy from losses,
zero for flat windows.
3. Log mean share volume relative to the preceding 21-session mean.
Motivations are overnight repricing, downside asymmetry and participation.
No expected sign or retrospective selection of feature subsets.

Same original expanding fit, training maturity and 2016 split. Require
>=1% log MSE reduction, both halves positive, positive worst year
omission, QLIKE gain positive, centered upper p times eight <=.05 in
both periods for each contrast. Seed 910, 5000 circular eight-date draws.
Require exact original forecast reconciliation, scalar spot checks,
synthetic null and planted features, input prefix invariance and replay.
No funding or changes to the frozen forward model.

## Disposition

Exactly reproduced all 1036 early and 401 later baseline predictions
within 1e-9. Scalar and synthetic checks and full replay passed. Reject
all additions. Overnight gap gains -0.093% and +0.145%. Volume -0.308%
and +0.025%. Joint +0.882% and +1.265%. Downside fraction +1.377%
and +1.216% with positive QLIKE, both halves and every year omission.
Adjusted p values 0.446 and 0.745 for downside. Preserve as a near
miss on practical magnitude with insufficient statistical support.
The eight-test adjustment does not correct the broader search.
Do not tune, enroll or change the frozen model based on these results.
The six Nemotron critiques are advisory and were not used for selection.
