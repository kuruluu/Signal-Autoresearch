# Reviewed paper and GitHub waves

Read PAPER_GITHUB_RESEARCH_METAPROMPT.md and MICRO_SIGNAL_RESEARCH_PLAN.md before starting. Codex owns the public search, paper reading, static inspection, overlap review and adapter design. Nemotron has one local inference slot. Its responses have no access to Python execution or trading. No network is needed in the worker. Run commands at project root using the project Python, one numerical thread and normal assertions.

## Intake

1. Run `python micro/source_intake.py search`. Preserve query results and failures. Search references and implementation citations in both directions. Returned names and DOIs are leads only. Target five distinct papers and five qualifying codebases. Count missing sources explicitly. Search over different families when a wave runs dry.
2. Call source_intake.paper(doi) and review original texts separately. Record access, timing, formulas, controls, limitations and cross-links. Call source_intake.inspect(owner_name,path) for every code review. It checks public GitHub metadata before downloading pinned source bytes into memory. Read only relevant methods as data. Do not run them. No fixtures, archives or market observations. Verify the last substantive file change separately. Keep metadata and own notes only. The CLI inspect command prints metadata only. No private API headers.
3. Start a new wave file modeled on source_wave01.json. Search the existing tasks, history, trials and methodology notes for mechanism, inputs, horizon and conditional comparison. Use source_overlap.audit on aligned predictor vectors and source_overlap.matches for the historical text search. Run python micro/source_overlap.py for the first wave. Match inversions, monotonic ranks, alternate window lengths and shared ancestry manually. Reject reparameterizations without a documented defect. Exact IDs, normalized titles, content hashes and adapter keys have uniqueness constraints. Cross-references are lineage, never independent votes. Existing sources can be cited in notes without re-admitting them. New experiments need reviewed Python adapters, test fixtures and a frozen search family. Never edit a registered adapter while work is pending. Version new adapters separately and retain the original Git revision for replay.
4. Run `python micro/check_sources.py` and `python micro/lab.py test`. Register via `python micro/source_wave.py source_wave01.json` substituting the new filename. This refreshes the second GitHub check on first admission, then atomically inserts the whole wave. An exact rerun is harmless. A conflict aborts intake. For a source that fails eligibility, remove the blocked link before a new admission, retain its paper independently and log the reason.
5. The existing worker picks up registered ideas on refill. One proposal per idea. Insufficient evidence or a sign conflict retires that idea only. Errors use the normal retry and thermal recovery paths. Completed proposals freeze the source, code and design before the next task. Scores must survive separate feature reconstruction and a centered normal-equation fit. The existing three-task review includes these tasks. Exhaustion is recorded under sources.exhausted.WAVE. Other eligible work can continue. New external sourcing requires Codex review.
6. Export `python micro/source_report.py snapshot source_wave01.json` as JSON. Replay with `python micro/source_report.py replay source_wave01.json source_wave01_result.json` on the wave revision with the project's hash-pinned SPY, event and VIX files installed locally. Update SOURCE_HANDOFF.txt with decisions and blockers. Never commit raw inputs, worker state or credentials.

## Wave 01 evidence supplement

The source cards preserve the information at registration. These additional checks do not alter the design.

- [Rogers and Satchell, introduction](https://scispace.com/pdf/estimating-variance-from-high-low-and-closing-prices-15isxra3qf.pdf) considers drift in a continuous Brownian log-price model. Parkinson and Garman-Klass are direct predecessors. The [TTR estimator](https://github.com/joshuaulrich/TTR/blob/e6a5ee8bef7aa4d2059788da6f398ba8625dafff/R/volatility.R) gives related methods from the same family. Five days of intraday shape conditional on range is the new component. Parkinson scaling alone disappears into a log intercept. The simulation has discrete extrema, so compare drift sensitivity and retain level bias.
- [Corsi, Figure 8 and Tables 4-5](https://statmath.wu.ac.at/~hauser/LVs/FinEtricsQF/References/Corsi2009JFinEtrics_LMmodelRealizedVola.pdf) uses USD/CHF Dec 1989-Jul 2003, S&P 500 futures Jan 1990-Jul 2007 and Treasury bond futures Jan 1990-Oct 2003. Comparators include AR(1), AR(3) and ARFIMA. The rolling forecast window is 1,000 observations. Fractional integration used full-sample estimation, which we exclude. [HARX](https://github.com/bashtage/arch/blob/b416227788ea6a806e2033b02d3542b85e017fba/arch/univariate/mean.py#L478) illustrates multiple horizons. GitHub reports NOASSERTION for its [license](https://github.com/bashtage/arch/blob/b416227788ea6a806e2033b02d3542b85e017fba/LICENSE.md). No source copied. Exact intraday inputs unavailable. Test only the latest daily innovation conditional on existing longer horizons.
- Existing spy_range and spy_vix_ablation already test width and lagged volatility. Historical worker searches found no prior named RS or HAR-RV study. Both transfers target risk, with a common variance-persistence mechanism and shared benchmark. No direct directional return claim. The family correction is local to this exploratory wave. Earlier research and reused history preclude independent confirmation. Single-instrument sensitivity remains blocked until matching additional inputs are registered.
- Any surviving screen requires a separate portfolio registration using the standard ledger and execution constraints, SPY, cash and simpler risk controls. Charge spread, commission, slippage and financing, enforce sessions, fills, settlement, dividends and corporate actions. Keep aggregate paper capital at $10,000 and rank robust net CAGR separately under 50%, 30% and 20% drawdown. No live orders. Keep sealed observations inaccessible.

## Wave 02

Read source_wave02.json, source_chl.PLAN and SOURCE_HANDOFF.txt. Wave 02 uses
source_next.py for admission and execution. The original registry and refill
function remain in force. Run check_chl.py before admission. Run source_next.py
only for w02. Snapshot as for wave 01. Separate offline replay of the large
stock panels requires a guarded idle maintenance slot. Automatic verification
already runs inside the worker with independent scalar features and QR fits.

[Abdi and Ranaldo](https://academic.oup.com/rfs/article/30/12/4437/4047344)
compare a daily spread estimator with an effective spread benchmark from TAQ.
The [AR2 implementation](https://github.com/eguidotti/bidask/blob/e827b09275298ba1bbd0c07f4d43c2270570beb4/python/bidask/_ar.py)
truncates each negative daily product before taking roots and averaging.
Its shared origin counts once. The frictionless midpoint and symmetric
bid-ask bounce controls test the formula. The historical transfer predicts
a single next-morning quoted half-width, which differs from an effective
spread paid by actual trades. Historical fill data for the original benchmark
are unavailable. Do not use predicted widths directly as realized trade costs.

Roll and Corwin-Schultz are competing spread estimators in the same family.
EDGE postdates both panels. Amihud measures price impact and merits separate
conditional review. TCA, OHLC field parsing and rolling windows are infrastructure.
The smart-money gap definition at the central bar reads the next bar. Quarantine
that timestamp. No external executable content was imported.

Matched payer and peer samples inherit previous universe and event selection.
Prior quotes and contemporaneous market information overlap previous stock
experiments. The incremental CHL predictor is distinct from size, updates,
imbalance, turnover and simple high-low width. No retrospective promotion.

## Wave 03

Five papers, zero repositories admitted. Public GitHub metadata reached its
limit before the required independent admission check. The connector does not
supply stargazers_count. Search results remain unverified leads. No external
code informs the study. Registry admission is via source_papers.py, with
check_impact.py as the synthetic preflight. The worker performs direct
projections and independent least squares on the same frozen inputs. Offline
replay uses the guarded idle command in source_report.py.

[Pastor and Stambaugh, equation 1](https://www.nber.org/system/files/working_papers/w8462/w8462.pdf)
estimate next-day excess returns conditional on raw return and signed dollar
volume. [Campbell, Grossman and Wang](https://www.nber.org/papers/w4193)
supply the mechanism. Treat these as linked evidence. A negative historical
impact slope is the first check. Its predictive use for a five-session holding
period is a separate hypothesis. A current-sector median replaces the CRSP
index and the prior 60 pairs replace a calendar month. Volume uses closing
price times shares. Current constituents of each eligible cell are used for
its trailing medians. Raw closes can reflect ex-dividend drops. These are
proxies and not a reproduction of aggregate liquidity risk pricing.

The sample is viewed. The two cross-sections follow their own pinned rosters.
Each includes 49 nonoverlapping decision dates and all 11 sectors. Minimum
peer counts were 19 and 21 after the structural filter. Existing transaction
count tests condition on contemporaneous print size. This registration asks
whether the stock's own historical response to signed volume matters beyond
those tests, including after removing signed flow and slope individually.
Maturity ends before the decision return. Missing outcomes retain rank bounds.
The gain field here is the lower conditional rank correlation, not MSE.
Both projections share the rank-bound routine and the same bars. A positive
screen still requires instrument influence, selection across prior waves,
fresh data and execution checks against SPY before any portfolio promotion.

## Wave 04

Six paper records including the P165 revisit. Five repositories rechecked at
admission. Reviewed code is infrastructure only. See source_wave04.json for
queries, licenses, point-in-time star checks and commit links. A separate
finance_ml file could not be pinned and is excluded. The vectorbt license
was unresolved. No code imports, external scripts, or copied implementations.

- [Hou and Moskowitz](https://spinup-000d1a-wp-offload-media.s3.amazonaws.com/faculty/wp-content/uploads/sites/3/2019/09/MarketFrictionsPriceDelayandtheCross-SectionofExpectedReturns.pdf)
  use CRSP common stocks July 1963-Dec 2001, Wednesday weeks and annual June
  estimates with four market lags. Existing P165 external long-run decile
  results remain unchanged. This transfer asks about the signed one-week
  response, conditional on contemporaneous beta and total delay. The predictor
  uses the latest SPY return, excluded from every slope fit. The reversed
  history comparison is diagnostic only. Lag variance ratios can be unstable
  for small R squared. Raw prices may contain dividend drops.
- [Lo and MacKinlay](https://www.finance.martinsewell.com/stylized-facts/dependence/LoMacKinlay1990.pdf)
  Table 1 uses weekly indexes July 1962-Dec 1987. Own-return controls help
  distinguish reversal from cross-security effects.
- [Chordia and Swaminathan](https://www.cis.upenn.edu/~mkearns/finread/Chordia_lead_lag.pdf)
  use size quartiles with their NYSE/AMEX sample in 1963-96. The archive lacks
  equivalent share turnover and size inputs. Retain LEADER_DIFFUSION failure.
- [Cohen and Frazzini](https://pages.stern.nyu.edu/~afrazzin/pdf/Economic%20Links%20and%20Predictable%20Returns%20-%20Cohen%20and%20Frazzini.pdf)
  use 1980-2004 principal customer data with six-month reporting delay.
  Blocked pending vintage links. No sector proxy.
- [Hou working paper](https://doi.org/10.2139/ssrn.463005) links to the
  industry lead-lag publication. Count once. Hong et al. remains an abstract
  lead with market rather than stock targets.

Run check_lag.py for planted, null, timing and solver checks. source_four.py
registers the fixed mechanism. The proposal records the model interpretation.
Any conflicting model alternative is retired without scoring. Python tests
the separately frozen design irrespective of advisory prose. Offline replay
via source_report.py replay source_wave04.json source_wave04_result.json in
a guarded idle slot. No automatic deployment. A passing result would still
need individual security influence, vintage audit and portfolio review.

## Wave 05

Six paper records, including the prior routine-insider study. Five verified
EDGAR libraries are infrastructure only. Never use a present-day ticker lookup
as historical identity evidence. Review and source links in source_wave05.json.

[Brochet](https://doi.org/10.2308/accr.2010.85.2.419) motivates separate filing
activity and post-disclosure return tests. The archive has no pre-reform panel.
[Jeng et al.](https://www.nber.org/papers/w6913) start at transaction time.
An outsider cannot assume those prices. [Cohen et al.](https://www.nber.org/papers/w16454)
distinguish routine trading. Preserve the previous 11-issuer coverage failure.
This wave has no routine classification. It tests all qualifying direct
purchases by officers or directors, so administrative trades may dilute effects.

Only use existing SEC mirror extracts and local identifier mapping in the
guarded slot. The 2018 schedule map is a candidate match. Historical filing
symbols must also match an eligible stock. One symbol per security does not
guarantee historical identity, and a P code can include private transactions.
No acceptance timestamps. The first decision follows one full session.
Missing or amended forms do not change older decisions. Event screening
uses original non-derivative purchase rows and ignores later amendments.
Issuer matches are provisional. No trading or strategy endorsement.

Run form4_source.py in the guarded idle slot to build the local cache, then
check_purchase.py --extract for the pinned cache comparison. Only a digest
and aggregate counts leave local state. Source admission uses source_five.py.
A new data revision needs a separate registration. Source report replay uses
the same frozen inputs with independent rank and dividend arithmetic.
Activity is the matched log-volume difference on decision day and does not
measure exact announcement-time response. Signed wins give one point per
peer beaten and minus one per loss or missing outcome. Equal date weighting,
ten-session calendar blocks, no raw trade histories for forecasts.

Correction w05b. The w05 scorer stopped at log zero in a candidate peer.
The failure and all attempts are retained. No aggregate from w05 was
published. The registered w05b amendment requires valid positive volume
inputs and prices. It references the prior cards and original proposal,
with no new source votes or inference calls. Run source_five_b.py for
idempotent amendment admission. Replay the corrected result using
source_report.py replay source_wave05b.json source_wave05b_result.json
in a guarded idle slot. Neither batch creates orders.
