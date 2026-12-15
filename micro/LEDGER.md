# Research trade ledger v1

The micro worker wraps each production task in ledger.capture(task_id).
New portfolio engines must record orders from the execution branches, call day before
the session open for ex-date entitlement and finish with liquidated NAV. Use one
History per independent $10,000 book. Use ledger.exposure for normalized allocation
proxies. Forecasts without portfolios have no orders. Standalone panel, preopen and
translation portfolio calls also capture real sector-panel runs. Unrelated legacy
research scripts and broker accounts are outside this worker.

Local micro/state/ledgers contains a unique folder for each completed capture.
The manifest identifies the task, book IDs and summaries. Numeric prefixes distinguish
repeated books. Keep all raw exports local. The translation index includes oracle0,
oracle2 and crosscheck sizing diagnostics. Exclude these from funded comparisons.
The ideal benchmark has no fills. The SPY reference uses the prior open for sizing.

- orders.csv has one row per nonzero reserved order at the session open. Requested
  shares are after affordability limits. Cash-constrained quantities never submitted
  are excluded. A missed limit has zero filled shares, no execution price or cost.
  Bps are all-in modeled costs per side. Settlement lag applies to sale proceeds.
- matches.csv joins local order IDs using FIFO. Partial fills across lots can split
  a single order across rows. Dividends are accrued on ex-date before opening trades.
  Net P&L includes both costs and accrued dividends. Return divides net P&L by
  purchase value including buy cost. Sessions count trading intervals.
- exposures.csv is the SPY normalized weight path with period NAV after modeled
  costs. It makes no share fill or settlement claims.

Reproduce from the repository root with pinned local inputs, single-threaded BLAS,
and the independent worker paused with fresh temperature readings. Run in sequence
and restore the prior worker mode afterwards.

    python micro/translation.py
    python micro/check_translation.py
    python micro/check_ledger.py
    python micro/activity.py

The activity script reads the latest translation folder. Existing historical registrations
and stored outcomes stay unchanged. Preopen source hashes change with instrumentation.
Never bypass an old registration's source check to reclassify it.

## December 2026 replay

July 22 2020 through December 6 2023. Four score models times four allocations
times three costs plus SPY. 41,121 filled orders, 535 missed orders, 35,343 FIFO
matches. These are overlapping counterfactuals with repeated market observations.
Two exports matched byte for byte across the 98 funded CSVs. All aggregate results
matched translation_result.json exactly.
