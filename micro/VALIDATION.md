# Sector pathway validation, 2026-12-13

## Quoted liquidity

The [frozen liquidity study](LIQUIDITY_V1.md) used historical SIP quotes from nine sector ETFs immediately before 09:35 New York time. The bounded sampler retained the final update before the cutoff. It never substituted an earlier quote when the last was invalid. Of 909 sampled instrument-times, 905 had valid two-sided quotes and four were locked or crossed. Valid updates had median age 0.012 seconds and maximum age 1.925 seconds. Requiring nine valid names left 97 of 101 dates. The model used 12 observations for the initial median and 20 more for initial estimation. Evaluation covered 65 dates and 585 instrument-times. This is one market sample with common shocks.

| Forecast | Mean absolute error in half-spread bp | Error in the most expensive quarter |
| --- | ---: | ---: |
| Trailing 12-sample median | 0.19417 | 0.30624 |
| Median with volatility | 0.19521 | 0.30625 |
| Median with volatility and relative dollar volume | 0.19606 | 0.30869 |

The full model missed the minimum 0.05 bp improvement. Its errors increased against both controls in each chronological half. Leaving out any individual ETF from the loss comparison did not change the sign. These are errors in forecasting quoted costs. They are not realized order costs, nor grounds to reduce existing cost stresses. Fill depth, latency, price impact and quote validity during an actual order remain unresolved. Nothing was traded.

The [saved result](liquidity_result.json) includes coverage, input hashes, annual errors, paired comparisons and synchronized sign sensitivities. The scalar normal-equation calculation agreed with the vector implementation. None of 100 null fixtures and all 100 deliberately strong volume-driven fixtures passed. Timing tests exercised daylight saving time, pagination, boundary exclusion, stale and invalid updates and future invariance. Synthetic success gives no guarantee of power for weak effects.

For reproduction, run micro/quote_source.py once with authorized credentials, then micro/check_liquidity.py offline while the inference worker is checkpointed. The acquisition command uses the [historical quote API](https://docs.alpaca.markets/us/reference/stockquotesingle-1) and the multi-symbol route. Restricted last updates stay in ignored local storage. This independent study is outside the worker's queue counts.

## Dated stock cohort

The [December 2022 coverage audit](STOCK_COVERAGE_V1.md) recovered a dated secondary list of 503 security classes in 11 sectors. The [aggregate results](stock_coverage_result.json) cover 438 sessions through September 2023. Of 220,314 expected symbol-days, 331 lacked a bar and 141 had zero volume. The remaining 219,842 had positive open, close and volume. All 503 histories remain in the cohort. Six were incomplete.

Two implementations agreed on the daily eligibility sets and exclusion counts for 187 formation sessions. The future-price checks found three unusable entry observations and eighteen unusable exit observations among 90,360 eligible symbol-decisions with mature clocks. These gaps affect four symbols. They include dated zero-volume bars. Never treat a carried price as a fill. No selection by full-period survival was applied.

Historical mapping versus alternate literal ticker requests agreed on open, close and volume for 830 overlapping observations across eleven transitions. One when-issued transition had no overlap. A recycled symbol also appears in the action records. Matching vendor queries cannot verify issuer identity independently. Action counts describe distinct records returned by the endpoint, including events involving a roster company as acquirer. Do not mechanically apply every record to its shareholders.

From the root, use micro/stock_source.py to acquire the registered batches, micro/stock_coverage.py --fetch-literal to freeze formation sets and micro/check_stock.py --fetch-literal to compare alternate symbols. Omit the flag on repeat checks. Use a checkpointed worker and authorized credentials for acquisition. Both checks run offline from the cache. No raw inputs, identifiers from the API or per-security eligibility logs are published.

This supports a fixed-cohort exploratory study. It does not clear the full stock eligibility gate. Delisting proceeds, class-level identifiers, historical reclassifications, unresolved corporate actions and tradability at each gap still require review. No stock returns or performance were scored in this audit.

## Stock reversal extension

The subsequent [registered study](STOCK_REVERSAL_V1.md) tested a five-session loser rebound against 20-session strength within fixed sectors. The [initial result](stock_reversal_result.json) omitted three 2023 dividends reported under successor symbols. A [documented repair](STOCK_REVERSAL_REPAIR.md) matched the security identifiers and repeated all comparisons. Use the [corrected result](stock_reversal_repaired.json) for interpretation. Both runs represent one exploratory study. The original coverage audit and its static universe remain unchanged.

| Horizon and stride in sessions | Decisions | Observed reversal IC | Observed gain over momentum | Gain bounds from unresolved outcomes |
| --- | ---: | ---: | ---: | ---: |
| 5 and 5, primary | 37 | −0.00368 | −0.00582 | −0.00972 to −0.00160 |
| 1 and 5 | 37 | −0.00840 | 0.03485 | 0.03407 to 0.03601 |
| 20 and 5 | 34 | −0.00850 | −0.01440 | −0.02956 to 0.00233 |
| 5 and 1, overlapping | 181 | 0.00197 | 0.00331 | −0.00076 to 0.00749 |

The primary comparison includes 18,406 observed outcomes and 17 unknowns, comprising 13 corporate action windows, one unusable entry and three unusable exits. No complete-case survival screen was applied. Conditioning on the supplied data, even the conservative upper bound missed the 0.02 gain floor. Time uncertainty is larger. The descriptive block envelope for the primary gain spans −0.0754 to 0.0597 with just nine complete four-decision blocks. The one-session contrast beat a negative comparator but its own IC was negative and it failed the stability screen. Do not switch the main horizon.

For each group, write the rank correlation difference as a dot product of the difference of normalized forecast ranks and centered outcome ranks divided by the outcome rank norm. Each unknown pair contributes at most half the absolute difference in forecast weights to the numerator. The observed midrank norm bounds the denominator below because inserting names cannot shrink distances between observed ranks. The untied full norm bounds it above. The resulting bounds can be wider than the attainable range. They cover only identified missing labels, conditional on reported actions and valid observed prices.

Run micro/check_reversal.py --fetch-successors with the authorized historical cache to acquire the four successor action histories. Subsequent runs are offline without the flag. The replay checks all 735 small tied and untied completions, independent pairwise sector ranks, future invariance, distribution timing and exact reproducibility. There is no portfolio test or ranking admission because unresolved cash flows and fills preclude a reliable ledger. This offline study is separate from worker funnel counts.

## Evidence lineage

Cycles 359–366 record a retrospective transfer of price proximity to nine sector funds. The earlier monthly transfer failed its economic threshold. The five-session extension uses the formula in the [original registration](../research/replication_first/p06_sector_feasibility/REGISTRATION.txt). It was first run in an isolated integration fixture. All later replays use viewed observations.

Nemotron's first synthesis N.sector-1.b599241730b280 recognized the rule but abstained and copied an adjustment audit into its falsification field. Preserve that abstention. The independent Python source compiler reads the original numerator, maximum window and ranking direction. Its child R1 proposes a distinct five-session extension and links trial sector-1.f15136360079f02b. This is not a free-form model discovery.

Across 248 common decision dates from 2019-01-02 through 2023-11-28, mean rank IC was −0.03337. The paired difference vs 126-session momentum was −0.04231 with descriptive block interval [−0.08339, −0.00254]. Both halves were negative. There were 33 dates with ties. Average five-session gross returns rose from 0.235% for the highest group to 0.336% for the lowest. Reversing the sign after inspection would be a new search.

| Annualized growth | No cost | 5 bp | 15 bp | 15 bp delayed |
| --- | ---: | ---: | ---: | ---: |
| Top three | 8.38% | 7.03% | 4.34% | 5.35% |
| Retention band | 8.29% | 7.51% | 5.91% | 4.98% |
| Momentum | 13.71% | 13.05% | 11.52% | 10.08% |
| Equal basket | 13.75% | 13.64% | 13.45% | 13.56% |

The stress account lost 32.38% peak to trough on daily marks. No positive break-even cost versus momentum appeared across the tested costs. SPY held with a 5 bp assumption earned 14.57% on open marks. The 90% allocation is a fixed exposure sensitivity. Neither SPY series is matched to realized invested weights. A lagged daily print, T+2 cash release assumption and possible price revisions limit interpretation. The simulated costs include all trading frictions in a single allowance. The study does not establish real fill quality.

Run micro/reproduce.py with local authorized inputs to check [the saved result](sector_result.json). It compares all result fields by digest, the scalar rank and entitlement calculation against the vectorized calculation, and the stress ledger before liquidation against the existing P06 replay. Repeating an experiment does not provide independent market confirmation.

The running worker completed H0698.0 between proposal and audit. The registered trial and full result digest matched the offline replay. Its verification step returned unsupported. Review 33 mentioned an October column from the unrelated shipping study. That recommendation does not apply to ETF prices. No statistical change was made.

The secondary attribution used the last 170 decisions after a 78-decision burn-in. Adding proximity to a ridge model with momentum, risk and relative dollar volume increased mean rank IC from 0.0261 to 0.0475, while annualized growth at 15 bp fell from 13.69% to 12.15%. This viewed-sample discrepancy demonstrates why forecast contribution and implementation costs require separate checks. The regression can change the sign on proximity. It cannot rescue the prespecified positive standalone hypothesis.

## Dividend provenance

Cycles 664–669 document a prior-information timing audit and an archived portfolio reconstruction. The historical 1927–2011 difference was 33.24 bp monthly. The 132 months in 2012–2022 averaged 8.50 bp with an interval spanning zero. A second vintage supplied twelve 2023 months but failed the frozen overlap identity tolerance. No splice or rescore. See the [interpretation](../research/replication_first/dividend_month_audit/INTERPRETATION.txt) and [disposition](../research/replication_first/dividend_month_audit/DISPOSITION.txt). Reopen only with verified overlapping vintage or a newly registered constituent reconstruction. Estimate the expected month solely from prior distribution history available by formation. Realized ex-dates may determine earned cash only.

## Nemotron transfer wave

Two constrained model decisions progressed through registration, scoring, scalar verification, exact replay and ablation without manual queue edits. The worker selected no modifier in both cases. This is evidence that the implementation can dispatch distinct hypotheses. It does not establish that model reasoning is reliable. In particular, neither generated rationale is accepted as a factual claim about the paper.

| Source and new test | Five-session IC | Change vs momentum, descriptive 95% interval | Net CAGR at 15 bp | Disposition |
| --- | ---: | ---: | ---: | --- |
| Cycles 325, 327–329, peer-relative five-session reversal | −0.0163 | −0.0253 [−0.0991, 0.0456] | −7.94% | Inconclusive, economically poor |
| Cycle 200, strength from t−126 to t−21 | 0.0041 | −0.0048 [−0.0259, 0.0177] | 11.95% | Unsupported at the registered minimum |

The SPY decline study failed its whole-share settlement replay. Its ETF extension ranks recent relative losers using only completed sessions. The second study motivates separating intermediate and recent performance. The transfer changes both horizon and universe. Original methods and constituent data remain unavailable for exact replication.

The skipped-period variant beat momentum by 0.43 percentage points at stress costs, below the 1-point hurdle, and trailed the basket by 1.50 points. In the separate attribution window, the ridge specification with reversal earned 5.55% and with skipped momentum earned 6.09%, compared with 13.69% when either addition was omitted. These use overlapping samples, so count them as one market history. Neither merits promotion. The [aggregate manifest](transfer_results.json) is checked against the local ledger by micro/verified_trials.py.

## Synthetic and extraction checks

### Downside shock risk forecast

The worker completed the [registered five-session risk test](RISK_V1.md), scalar calculation and exact replay. The [result](risk_result.json) matched the isolated workflow. On 248 reused dates, giving losses three times the weight of gains worsened mean QLIKE by 0.02513. Both halves deteriorated. Removing the common daily sector move increased the deterioration to 0.02842. This result concerns the fixed weighting rule, not all asymmetric volatility models.

| Lowest-risk portfolio, 15 bp | Annualized growth | Annualized volatility | Maximum drawdown |
| --- | ---: | ---: | ---: |
| Symmetric | 9.75% | 16.87% | 28.28% |
| Downside weighted | 7.00% | 16.86% | 31.02% |
| Downside weighted with retention | 9.15% | 17.22% | 31.11% |
| Equal sector basket | 13.45% | 20.14% | 36.22% |

Under one extra session of delay the downside rule earned 7.88% vs 9.27% symmetric, with slightly higher volatility. Neither risk contribution screen passed. Zero of 100 synthetic symmetric fixtures and all 100 strong downside-dependent fixtures cleared the forecast gate. The fixtures generate future variance directly from their designated predictor. This tests implementation and sensitivity under a favorable data-generating process, not realistic power.

### Source audit exception

Trial sector-1.e563d27fe9574a99 selected the skipped-strength by volatility interaction. The original model response omitted condition, required inputs, a falsification rule and a parent citation. The numerical result is preserved as a search attempt only. Its paired IC gain was 0.0275 with descriptive interval [−0.0248, 0.0785], and stressed net CAGR trailed momentum by 0.055 percentage points. No inference about the original low-beta study follows. The proposal audit quarantines the record without deleting the trial or its observations.

### Selection across ensemble variants

The [registered comparison](SELECTION_V1.md) covered 112 related contrasts on the same 170 forward decisions. All earlier ensemble results reproduced. Momentum was the strongest training-selected component in each of seven joint-model folds. The six-feature ridge increased average IC from 0.0052 to 0.0338 but reduced stressed annual growth from 11.00% to 4.51%. Equal ranks earned 3.03% and the funded basket earned 13.37%. Removing price proximity improved ridge growth to 7.41%. No variant qualifies.

The first bootstrap rejected 10 of 100 null families and 92 of 1,000 on a second run at nominal 5%. Its [estimates and intervals](selection_results.json) are preserved for diagnosis only. The [prespecified repair](SELECTION_V2.md) compared synchronized block signs on the identical 112 contrasts. The smallest [adjusted p value](sign_results.json) was 0.5481. Neither positive ranking gain nor positive growth gain survived selection adjustment.

| Calibration per 1,000 families of 12 | Null families flagged | Strong shifts detected | Weak shifts detected |
| --- | ---: | ---: | ---: |
| Shared shocks | 57 | 969 | 24 |
| Shared shocks and lagged dependence | 54 | 821 | 19 |

The repair passed these simulated controls only. It assumes sign symmetry and independent blocks. The simulation does not prove those assumptions for market paths or calibrate the entire discovery process. Low power prevents ruling out small effects. Keep all dates exploratory.

For serial offline reproduction run micro/selection.py, micro/check_selection.py --extended and micro/block_sign.py with authorized local data and the worker checkpointed. The joint test is an offline review of the frozen wave. Later candidate searches require a new versioned family.

### Individual designs

The calibration script uses seeds 0–39 in each scenario, nine assets and 246 decisions with correlated nuisance predictors. Column two measures positive mean IC. The next two measure passing the statistical gate and additionally passing the stress portfolio gate.

| Simulation | Correct positive direction | Statistical | Joint |
| --- | ---: | ---: | ---: |
| Null | 14/40 positive | 0/40 | 0/40 |
| Weak | 40/40 | 0/40 | 0/40 |
| Conditional | 40/40 | 40/40 | 40/40 |

Forty draws give coarse resolution. Weak effects require more evidence. Do not loosen gates, discard the weak cases or interpret the conditional power as a realistic hit rate. These fixtures use simplified opening paths and do not exercise inference or corporate-action ingestion. Tests separately reject future and stale clocks, invalid units and missing inputs, and check forward invariance, interruption recovery and registration deduplication.

Reference set SHA-256 880c9e58b87df0ab84fde931c516b131508b4a2d35fc7d6b67a0895037bceb06 identifies a reviewed regression set, not a blind holdout. On eight identical archived evaluation excerpts the original feature names covered eight study topics with five repeated strings. The later standalone names covered one. Grouped source retrieval covered eight with three additional momentum tags for BTC. Duplicate strings do not alone prove duplicate claims. This small comparison measures topic recovery only. Full factual grading, independent blind validation and prospective confirmation remain open.
