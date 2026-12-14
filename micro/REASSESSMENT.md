# Detection v2 evidence review

Read DETECTION_V2.md before new research. Do not overwrite historical classifications. The former dashboard returned constant zero counts regardless of evidence. No qualifying prospective test was found on reconstruction. The new counts come from a separate reviewed ledger. A research task, paper, replay, feature and portfolio are different units.

## Scope

The frozen inventory in reassessment_v2.json indexes 702 findings across 298 source groups. Input, design, precision and economics flags are overlapping text searches for manual routing only. Compressed words, negations and references to other studies can mislead these searches. No claim of 702 independent replications. attempts_v2.json separately covers the 69 synthesis decisions through the checkpoint. Five blocked, one abstained, two numerically tested with faulty attribution and 61 inconclusive before scoring. Of those 61, 54 had no direct lexical match under the restricted source search. Never count these as negative market evidence. Future synthesis limits operators by cited cycle and leaves missing matches blocked. A word match does not establish economic relevance.

Review of all seven remaining matches

- P02 audit and liquid screen (130–132) share one hypothesis. The later gross 13.58% arithmetic spread justified a new stock transfer, without assuming execution.
- P04 (118–119) distant reversal lost precision in the liquid subset. Five-session reversal is a different hypothesis. Do not reuse that trial as a rejection.
- P147 (200) intermediate momentum already has an exploratory sector proxy. Preserve the distinction from a native replication.
- P119 (94) weekly crypto and the hourly BTC study (692–696) require their own calendars, horizons and costs. No direct sector counterpart.
- Mixed research group (4,13) contains P01 aggregate returns with missing constituents and P50 with adverse later persistence. Neither supports another sector formula.

## Numerical rechecks

All five completed ranking trials were recalculated over 248 dates. Two implementations of the projection agree. Reversal and skipped momentum missed the screen. The high feature had negative standalone residual IC (−0.0516), yet including it improved ridge IC by 0.02147 in aggregate with five positive folds out of seven. Stressed CAGR fell 1.53 percentage points. Retain for combination research only. Pressure and strength passed the residual screen numerically but remain quarantined. P124 seasonality does not justify volume times reversal and P172 low beta does not establish momentum times volatility. Require new independent rationales and new registrations before further use. The downside risk study uses forecast losses, so is outside the ranking screen. Its recorded forecast losses did not improve.

Four price-based transfers use 37 previously viewed stock dates and 17,865 observed labels plus 16 unresolved. Lower residual IC bounds account for missing ranks, not sampling uncertainty. P02 and P06 pass with +0.0189 and +0.0122, respectively. Descriptive block errors of 0.0272 and 0.0379 exceed both estimates. P19/P172 and P28 proxies return −0.0186 and −0.0180. None establish investability. A shared short panel, raw prices, dated membership and unresolved actions limit inference. Prioritize longer independent stock coverage, point-in-time actions, delisting payoffs and paired costed ablations. Do not promote a stock transfer through the ETF ledger.

Other dispositions

- P19 (97), P28 (101–104), P172 (241–242) retain historical results separately, including the earlier log convention correction. Low volatility is not a substitute for the original construction.
- P118 (92,415–417) had smaller drawdown and a 0.45 percentage point growth advantage after timing repair. Keep as a risk-overlay question. The registered return test still failed.
- P121 (134), P123 (138–140) and P148 (203–204) warrant point-in-time fundamentals or release data and investable subset tests. Positive broad historical results alone do not resolve turnover or selection.
- P46 (60–61) reproduced the native contrast approximately but the ETF estimate missed the gate. The reference to the next paper in cycle 61 cannot support an interaction. P124 (143) later seasonality remains imprecise.
- Treasury calendar (494) retains the paired comparison, not just the positive late interval. Dividend archaeology (667–669) failed overlap. Do not splice.
- VIX (677) shows a small uncertain futures improvement with adverse ETF transfer. BDI (701–702) pooled forecast improvement was unstable and stress results depended on comparator turnover. Retain both as unresolved.

## Audit and operation

### Forward scoring clarification for combinations

No forward registrations existed when this clarification was implemented. Use one endpoint per trial. A combination IC lead requires the paired ridge endpoint, including when it also passed the residual screen. Residual-only leads keep the residual test described below. An economic-only referral has no directional IC endpoint here. Model-generated pilot formulas and quarantined sources remain excluded.

For a combination, generate the fit with paired_ridge.train(registration) from the pinned sector development panel. Use 248 previously viewed decisions through 2023, five-session total-return labels centered by date, standardized midranks and penalty 25. This prospective model freezes both sets of coefficients for the whole forward window. It differs from the rolling historical diagnostic. The full design uses the columns in the fit, with the signed candidate last. The ablation refits without the last column on exactly the same dates. Pass fit to both spec and freeze. Freeze replays training before accepting a registration. The review digest binds the model, inputs, sign, endpoint and schedule.

For this route only, pass a nine-by-four array of raw feature values in panel symbol order to log, with the frozen model digest and the dated input artifact SHA-256. The last column includes the registered direction. Both forecasts are computed and logged together before entry. Preserve the source files locally for independent timing, coverage and input verification. The ledger cannot authenticate external prices or the reviewer's identity. Never pull a warm-up overlapping the sealed period.

Settlement replays both forecasts and compares full IC minus ablated IC against the same return ranks, without normalizing the difference. Each paired difference is between −2 and 2. The 160 dates, 20 blocks, 54 contrasts, 0.02 mean threshold, positive halves, independent review and funded portfolio gates remain unchanged. Include the ablated portfolio and the registered market control in the execution review. No automatic account actions or historical promotions.

Run from project root with micro on the Python path, using the single-thread research environment. Run reassess.py to rebuild ETF and archive aggregates from local evidence, audit_attempts.py for the checkpoint inventory, discovery.calibrate() and stock_revisit.run() for the other JSON objects. Compare before replacing a checkpoint. check_detection.py uses an in-memory copy and artificial positive and negative controls. verify_path.py checks integration. Keep raw data and the database local.

The screen referred 36/40 weak and 6/40 null simulations, then 192/200 weak and 48/200 null on separate seeds. Conditional referrals were 40/40 and 200/200. This measures exploratory sensitivity under planted scenarios, not expected profitability. The old gate compared against a strong baseline and asked a different question. Do not compare referral rates as confirmation rates.

forward.py is a manual review API. Use transactions. An external independent reviewer checks source, direction, exact formula, first eligible exchange calendar, timestamps, symbol order, paired total returns, corporate actions and no reuse. Bind approval to digest(spec(...)) before freeze. Log normalized signed residuals in panel order before each entry with log. A missed date prevents completion. After maturity bind approval to digest(evidence(...)) and call settle once. Include optional funded evidence at settlement, with robust stressed net growth versus both controls, worst drawdown as a positive fraction and the execution artifact digest. Retain source and execution artifacts locally. Review identity, exchange schedule, external data and funded metrics require human verification. Hashes bind content but do not authenticate identity. No unattended admission, automatic forward feed or orders. The sign test assumes symmetric independent blocks. A new model, window, direction or combination requires a new registration and family accounting.
