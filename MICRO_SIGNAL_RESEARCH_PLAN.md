# Objective

Build an autonomous quantitative research system that delegates a significant majority of research activity to my locally installed NVIDIA Nemotron 3.5 model.

Nemotron has effectively unlimited usage but a very limited context window. Design the entire research infrastructure around this constraint.

The new research objective is to discover, validate, catalogue, and combine a large collection of micro-signals into economically useful trading strategies.

Preserve the existing research project and its accumulated knowledge.

## 1. Define a micro-signal

Begin by researching and establishing a rigorous working definition of a micro-signal.

Use the following initial definition.

A micro-signal is a measurable, reproducible piece of information available at decision time that provides incremental predictive information about future market behavior, potentially conditional on another observable variable.

A micro-signal may predict:

- Return direction
- Expected return magnitude
- Volatility
- Market regime
- Liquidity
- Reversal probability
- Momentum persistence
- Downside risk
- Execution quality
- The reliability of another signal

Individual micro-signals do not need to constitute profitable standalone strategies.

Investigate whether weak signals become economically useful through diversification, conditional application, improved position sizing, trade filtering, or combination with other signals.

Establish appropriate statistical and economic evaluation methods for each signal type.

## 2. Inspect the existing research

The existing project is located at:

C:\Users\kuru\Documents\ChatGPT\quant

GitHub repository:

https://github.com/kuruluu/Signal-Autoresearch

The project has completed 702 recorded research cycles.

Inspect existing research before starting new investigations, including:

- Research handoffs
- Research cycle history
- Methodology reviews
- Paper catalogues
- Historical replications
- Registered hypotheses
- Backtesting infrastructure
- Previously collected market data
- Failed strategies
- Near misses
- Data-access limitations
- Existing statistical utilities
- Alpaca integration

Create a separate workspace for the new research system.

Copy or safely reference reusable research information, code, and permitted datasets. Use shared read-only storage for large datasets where beneficial.

Preserve the original project, historical results, and registrations. Verify migrated files using manifests and checksums.

Never copy credentials into prompts, model context, Git repositories, or research reports.

Keep sealed 2024–2025 market observations inaccessible throughout migration and research.

## 3. Reevaluate previous research

Previous research primarily attempted to discover independently profitable strategies.

Reevaluate every accessible historical result under the new micro-signal objective.

Specifically identify:

- Effects that were statistically promising but economically insufficient.
- Effects that disappeared after transaction costs.
- Effects with conditional predictive ability.
- Effects that improved forecasts without producing profitable trading strategies.
- Effects that may improve risk management.
- Effects that worked during particular market regimes.
- Effects that failed because of insufficient observations.
- Effects rejected because of defective methodology.
- Effects requiring unavailable information.
- Signals that may complement existing signals.

Prioritize previously investigated candidates such as:

- Dividend seasonality
- Bitcoin hourly momentum
- Baltic Dry Index forecasting
- Industry-neutral low-beta effects
- Momentum and reversal
- Earnings announcement drift
- Investor attention
- Market calendar effects
- Volatility forecasting
- Liquidity provision
- Cross-asset relationships

Preserve original conclusions and record new interpretations separately.

Repeated analysis of previously viewed data must remain classified as exploratory.

Produce a searchable catalogue of recovered micro-signals and their supporting evidence.

## 4. Establish the local model infrastructure

Detect and verify the installed NVIDIA Nemotron model.

Determine:

- Exact model and quantization
- Available inference server or runtime
- Actual context window
- Available GPU and system memory
- Inference speed
- Structured-output reliability
- Safe concurrency
- Tool-calling capabilities
- Maximum sustainable workload

Benchmark the model using representative research, coding, extraction, and statistical reasoning tasks.

Adapt the architecture to measured capabilities.

Use existing local inference infrastructure where practical.

Do not assume the model supports a particular API, context length, or concurrency level.

## 5. Research architecture

Implement a persistent Python-based research orchestrator.

The orchestrator should manage:

- Research queues
- Task scheduling
- Model requests
- Persistent memory
- Experiment registration
- Data retrieval
- Statistical testing
- Result verification
- Research prioritization
- Duplicate detection
- Error recovery
- Checkpointing
- Resource monitoring
- Research reporting
- Graceful shutdown and restart

Use deterministic Python code for calculations, backtesting, statistics, and numerical verification.

Use Nemotron for interpretation, hypothesis generation, information extraction, controlled code generation, and research planning.

Create specialized logical agents where beneficial.

Suggested roles:

1. **Research librarian** — Extracts hypotheses and methods from papers and historical records.
2. **Hypothesis generator** — Develops new testable micro-signals.
3. **Data auditor** — Checks availability, timestamps, missingness, and potential leakage.
4. **Experiment designer** — Defines experiments and registers evaluation criteria.
5. **Implementation agent** — Develops signal calculations and tests.
6. **Statistical evaluator** — Interprets deterministic statistical outputs.
7. **Skeptic** — Searches for methodological flaws and alternative explanations.
8. **Portfolio researcher** — Investigates complementary signal combinations.
9. **Research curator** — Maintains the knowledge base and summarizes findings.
10. **Supervisor** — Prioritizes research and identifies issues requiring Codex intervention.

These roles may use sequential requests to the same local model. Parallelize only where hardware measurements support it.

## 6. Limited-context memory system

Design the system so that no individual model request requires knowledge of the entire project.

Implement external persistent memory using SQLite, structured JSON, compact Markdown or text files, and searchable indexes.

Every research task should receive only:

- Its specific objective
- Relevant constraints
- Relevant prior findings
- Required data definitions
- Expected output format
- Necessary evidence references

Determine request budgets dynamically from the model's measured context capacity.

Reserve sufficient space for output and reasoning.

Implement:

- Automatic document chunking
- Hierarchical summarization
- Retrieval of relevant prior experiments
- Structured task packets
- Stable signal identifiers
- Research dependency tracking
- Compact handoff files
- Automatic context-overflow recovery
- Schema validation
- Provenance linking

Never depend on conversation history as the authoritative research memory.

All summaries must reference underlying evidence so important details can be recovered.

## 7. Micro-signal database

Create a persistent registry containing, at minimum:

- Signal ID
- Signal name
- Signal family
- Hypothesis
- Economic or behavioral mechanism
- Mathematical definition
- Required inputs
- Input availability timestamps
- Applicable instruments
- Prediction horizon
- Expected direction
- Applicable market conditions
- Sample size and effective sample size
- Data quality
- Predictive performance
- Confidence intervals
- Stability across periods
- Sensitivity to parameters
- Execution costs
- Correlation with other signals
- Incremental predictive contribution
- Incremental portfolio contribution
- Known limitations
- Research status
- Source references
- Experiment history
- Previously viewed evaluation periods
- Recommended next investigation

Support multiple versions without overwriting earlier evidence.

Maintain the following classifications:

- Proposed
- Registered
- Data blocked
- Testing
- Invalid test
- Unsupported
- Inconclusive
- Historically reproduced
- Exploratory predictive value
- Conditionally useful
- Independently validated
- Portfolio contributor
- Execution validated
- Retired

## 8. Research directions

Continuously investigate the following families.

### Human behavior

- Loss aversion
- Herding
- Anchoring
- Overreaction
- Underreaction
- Disposition effect
- Recency bias
- Fear and panic
- Investor attention
- Profit-taking
- Break-even behavior
- Institutional incentives

### Trading rules and calendar constraints

- Friday position reduction
- Weekend risk avoidance
- Holiday closures
- Long weekends
- Opening and closing auctions
- Month-end rebalancing
- Quarter-end positioning
- Options expiration
- Index reconstitution
- Fund flows
- Settlement deadlines
- Tax-related selling
- Scheduled economic releases

### Market structure

- Liquidity imbalances
- Abnormal volume
- Bid–ask spreads
- Overnight gaps
- Intraday reversals
- Volatility clustering
- Forced selling
- Cross-market information transmission
- Temporary price pressure

### Cross-asset information

- Equities
- Bonds
- Commodities
- Currency markets
- Cryptocurrency
- Interest rates
- Credit spreads
- Volatility markets

### Signal interactions

Investigate whether signals become more informative when conditioned on other signals.

For example:

- Friday selling pressure combined with abnormal volume.
- Oversold conditions combined with improving liquidity.
- Momentum combined with low volatility.
- Earnings surprises combined with limited investor attention.
- Reversal signals combined with identifiable temporary selling pressure.
- Cross-asset divergence combined with changing market regimes.

Treat these as hypotheses requiring evidence.

## 9. Statistical evaluation

Evaluate micro-signals according to their intended prediction target.

Consider:

- Information coefficient
- Rank information coefficient
- Conditional expected returns
- Directional accuracy relative to baseline
- Probability calibration
- Brier score
- Forecast error reduction
- Mutual information where appropriate
- Signal decay
- Monotonicity
- Incremental explanatory power
- Incremental out-of-sample predictive value

Use appropriate methods including:

- Walk-forward validation
- Expanding and rolling windows
- Block bootstrap
- Monte Carlo simulations
- Permutation and placebo tests
- Purging and embargo where outcomes overlap
- Multiple-testing correction
- Statistical power analysis
- Parameter sensitivity analysis
- Regime stability analysis
- Synthetic null and planted-signal experiments

Establish evaluation criteria before inspecting outcomes.

Calibrate the entire research pipeline against false positives and false negatives.

Track every attempted hypothesis, parameter variation, combination, and selection decision.

Avoid automatically discarding weak signals solely because they fail standalone profitability or conventional statistical significance thresholds.

Maintain exploratory candidates separately from validated discoveries.

## 10. Signal combination research

A central objective is discovering whether multiple imperfect predictions can produce a robust combined edge.

Begin with transparent methods:

- Equal-weight signal aggregation
- Standardized signal scores
- Rank aggregation
- Voting systems
- Conditional filters
- Linear regression
- Logistic regression
- Ridge regression
- Elastic net
- Volatility-adjusted weighting

Investigate more complex models only when justified by available independent observations.

Measure:

- Signal redundancy
- Shared economic mechanisms
- Correlation and tail dependence
- Conditional independence
- Marginal contribution
- Interaction effects
- Performance with each signal removed
- Stability of learned weights
- Incremental performance after costs

Compare combined models against simple baselines and their strongest individual components.

Use nested chronological validation so signal selection, normalization, weighting, and hyperparameter selection occur entirely within training data.

Avoid combinatorial brute-force searches that inflate apparent performance.

Reward independent information and robust incremental contribution.

## 11. Economic validation

Maintain the existing capital constraints.

- Starting capital of $10,000.
- All legally accessible instruments and holding periods are eligible.
- Maintain separate maximum-drawdown rankings of 50%, 30%, and 20%.
- Rank eligible strategies by robust net CAGR.

Account for:

- Commissions
- Regulatory fees
- Bid–ask spreads
- Slippage
- Order latency
- Valid trading sessions
- Holidays and early closures
- Settlement restrictions
- Borrow availability
- Financing costs
- Margin requirements
- Dividends
- Corporate actions
- Liquidity constraints
- Realistic order fills
- Position overlap
- Capital availability

Charge transaction costs when actual exposure changes.

Use appropriate continuously held and exposure-matched benchmarks.

Maintain the distinction between predictive information, gross trading performance, and executable net profitability.

Never place live trades.

Existing paper-trading authorization remains limited to a $10,000 aggregate research budget. Keep order submission isolated from model-generated code and require deterministic risk checks.

Never access sealed 2024–2025 observations.

## 12. Continuous autonomous operation

Implement a persistent research loop.

1. Retrieve the highest-priority useful task.
2. Retrieve relevant compact research memory.
3. Check for duplicates and existing evidence.
4. Define or retrieve the hypothesis.
5. Register the experiment.
6. Verify data availability and quality.
7. Implement and validate the calculation.
8. Run deterministic statistical tests.
9. Independently verify important results.
10. Record conclusions and uncertainty.
11. Update the signal registry.
12. Generate follow-up tasks.
13. Save a recoverable checkpoint.
14. Continue automatically.

Every three completed research cycles:

- Stop new experiments temporarily.
- Summarize findings.
- Diagnose methodological problems.
- Examine representative successful and failed tests.
- Check for false-positive and false-negative risks.
- Adapt methodology when evidence justifies it.
- Revisit affected experiments under new registrations.
- Resume automatically unless manually paused.

Prevent endless retries, repeated hypotheses, meaningless research cycles, and repeated downloading of unchanged data.

If useful work is exhausted, enter an idle state and periodically reassess available research opportunities.

Provide simple commands to start, pause, resume, inspect, and stop the system.

Support recovery after application crashes, model failures, and computer restarts.

## 13. Codex usage optimization

Target at least 90% of routine research requests being handled locally by Nemotron, subject to measured reliability.

Reserve Codex primarily for:

- Infrastructure development
- Difficult statistical problems
- Methodology reviews
- Debugging persistent failures
- Independent verification of promising discoveries
- Research direction changes
- Reviewing candidates approaching economic validation

The local system must operate independently while Codex is unavailable.

Generate a compact CODEX_HANDOFF.txt containing only meaningful developments, unresolved issues, and recommended decisions.

Do not automatically consume paid APIs or Codex quota.

Maintain statistics on local model requests, estimated avoided cloud usage, processing time, hardware utilization, failed tasks, and completed experiments.

## 14. Security and reliability

Treat downloaded documents, research papers, and model-generated content as untrusted inputs.

Use controlled execution environments for generated code.

Prevent model-generated code from:

- Reading credentials directly
- Accessing sealed datasets
- Placing live orders
- Modifying system configuration
- Deleting historical research
- Publishing restricted datasets
- Executing unrestricted shell commands

Use narrow, validated interfaces for market data and experiment execution.

Validate all important numerical conclusions independently of language-model assertions.

## 15. Research dashboard and deliverables

Create a lightweight local dashboard displaying:

- Current research activity
- Pending experiments
- Completed experiments
- Number of distinct micro-signals
- Signal classifications
- Promising discoveries
- Signal correlations
- Combination performance
- Drawdown rankings
- Data limitations
- Model utilization
- Research progress over time
- Recent methodology changes

Maintain human-readable files including:

- MICRO_SIGNAL_DEFINITION.txt
- RESEARCH_MANDATE.txt
- RESEARCH_HANDOFF.txt
- CODEX_HANDOFF.txt
- SIGNAL_CATALOGUE.txt
- PROMISING_SIGNALS.txt
- FAILED_HYPOTHESES.txt
- SIGNAL_INTERACTIONS.txt
- DATA_REQUIREMENTS.txt
- METHODOLOGY_REVIEWS.txt
- RESEARCH_PROGRESS.txt

Commit and push coherent waves of meaningful progress to kuruluu/Signal-Autoresearch.

Preserve existing history and exclude secrets, restricted datasets, model weights, and unnecessary generated files.

## 16. Initial implementation sequence

Complete these steps in order:

1. Inspect and benchmark Nemotron.
2. Inventory the existing research project.
3. Establish the new workspace and safe data migration.
4. Define micro-signals and their evaluation framework.
5. Implement persistent memory and task orchestration.
6. Process the historical research from all 702 recorded cycles.
7. Extract and catalogue potential micro-signals.
8. Validate the pipeline using synthetic experiments with known answers.
9. Demonstrate a complete research cycle using Nemotron.
10. Demonstrate recovery from a failed model request and an interrupted experiment.
11. Begin new micro-signal discovery.
12. Begin controlled signal combination experiments.
13. Launch continuous autonomous local research after successful verification.

Do not stop after designing the architecture or writing documentation. Implement, test, and verify the working system.

The ultimate objective is to discover reproducible incremental information that can be combined into a robust, executable trading advantage.

Prioritize research quality, novelty, complementary information, and economic usefulness over the number of experiments completed.