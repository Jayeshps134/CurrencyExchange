# FX Spot Investigation — Workflow Graph

> **Companion to**: `orchestration/workflow.json`
> **Purpose**: Human-readable decomposition of the investigation pipeline into 5 phases, 15 nodes, edges, and error strategies.

---

## Overview

The investigation pipeline is a directed acyclic graph (DAG) with **5 phases** and **15 nodes**. Each node represents one unit of computation: data fetching, analysis, comparison, or report writing. Nodes declare their inputs, outputs, error strategy, and conditional activation rules.

| Phase | ID | Nodes | Parallelism |
|-------|-----|-------|-------------|
| 0 | Input Validation | 1 | None |
| 1 | Data Acquisition | 3 | Source fetches in parallel |
| 2 | Core Analysis | 3 | Full parallel |
| 3 | Comparison, Intelligence & Verdict | 5 | Research runs parallel to Phase 2 |
| 4 | LLM Commentary | 2 | Conditional — one or none runs |
| 5 | Report Generation | 1 | None (final aggregator) |

---

## Phase 0 — Input Validation

### Node: `validate_inputs`

**Purpose**: Ensure all user-provided inputs are present and valid before the pipeline begins.

**Inputs**:
- `raw_inputs` (user-provided) — validated against `orchestration/contracts/input_schema.json`

**Output**: `validated_input` — a clean, validated input object matching `input_schema.json`.

**Error strategy**: `fail` — no valid inputs means no investigation.

**Required fields by exception type**:

| Field | Stale | Tail |
|-------|-------|------|
| `pair` (format: XXX/XXX) | ✓ | ✓ |
| `period_days` (integer >= 1) | ✓ | ✓ |
| `cobdate` (YYYY-MM-DD) | ✓ | ✓ |
| `exception_type` (stale/tail) | ✓ | ✓ |
| `reported_staleness_days` | ✓ | — |
| `reported_longest_days` | ✓ | — |
| `reported_current_days` | ✓ | — |
| `reported_daily_move` | — | ✓ |
| `reported_upper_tail` | — | ✓ |
| `reported_lower_tail` | — | ✓ |
| `enable_web_search` (default: true) | optional | optional |
| `enable_llm` (default: true) | optional | optional |
| `llm_provider` (default: claude) | optional | optional |

**Dependencies**: none (entry point).

---

## Phase 1 — Data Acquisition

Phase 1 fetches historical FX rates from two independent sources. Both fetches **run in parallel** — they have no dependency on each other.

### Parallel Group: `parallel_data_fetch`

#### Node: `fetch_frankfurter`

**Purpose**: Fetch FX history from the Frankfurter API (primary source of record).

**Inputs**: `validated_input` (pair, period_days, cobdate → computed as start_date = cobdate - period_days).

**Output**: `frankfurter_data` — DataFrame-compatible rows with `date` (string) and `rate` (float) columns, plus coverage metadata.

**Contract**: `orchestration/contracts/frankfurter_output.json`

**Error strategy**: `fallback` — returns empty DataFrame on failure. Downstream modules are designed to handle empty data gracefully.

**Function**: `data_sources.frankfurter.get_fx_history()`

---

#### Node: `fetch_yahoo`

**Purpose**: Fetch FX history from Yahoo Finance (secondary validation source).

**Inputs**: Same as `fetch_frankfurter`.

**Output**: `yahoo_data` — same shape as Frankfurter output.

**Contract**: `orchestration/contracts/yahoo_output.json`

**Error strategy**: `fallback` — returns empty DataFrame on failure.

**Function**: `data_sources.yahoo.get_fx_history()`

---

### Barrier Node

#### Node: `source_coverage`

**Purpose**: Compute data coverage report for each source: expected vs actual data points, date ranges, and missing records.

**Inputs**: `frankfurter_data`, `yahoo_data`, `validated_input`.

**Output**: Coverage metadata for both sources (expected_days, actual_days, missing_days, data_start, data_end).

**Error strategy**: `skip` — if data is empty, coverage still reports the expected counts with zeros for actual.

**Dependencies**: `fetch_frankfurter`, `fetch_yahoo` (waits for both).

---

## Phase 2 — Core Analysis

Phase 2 computes the core metrics and generates visualizations. All four nodes **run in parallel** — they share inputs (the fetched DataFrames) but have no data dependency on each other.

### Parallel Group: `parallel_core_analysis`

#### Node: `compute_staleness`

**Purpose**: Compute staleness metrics for both data sources. A data point is stale when `rate[t] == rate[t-1]`. Always runs regardless of `exception_type`.

**Inputs**: `frankfurter_data`, `yahoo_data`.

**Output**: Per-source staleness metrics — total_days, stale_days, staleness_pct, longest_streak_days, current_streak_days, longest_streak_pct, current_streak_pct.

**Contract**: `orchestration/contracts/staleness_output.json`

**Error strategy**: `fallback` — returns all-zero metrics on empty data.

**Function**: `analysis.staleness.calculate_staleness()`

---

#### Node: `compute_tailness`

**Purpose**: Compute tail exception metrics for both data sources. Measures daily shock distribution (`abs(rate[t] - rate[t-1])`) and classifies the COB day as a tail event or not. Always runs regardless of `exception_type`.

**Inputs**: `frankfurter_data`, `yahoo_data`, `validated_input` (for cobdate).

**Output**: Per-source tail metrics — shock statistics, P1/P99 thresholds, COB shock, percentile, z-score, tail classification.

**Contract**: `orchestration/contracts/tailness_output.json`

**Error strategy**: `fallback` — returns default zero/negative metrics on empty data.

**Function**: `analysis.tailness.calculate_tailness()`

---

#### Node: `generate_charts`

**Purpose**: Generate time series overlay chart and tail distribution histogram. Both charts saved as PNG files.

**Inputs**: `frankfurter_data`, `yahoo_data`, `validated_input`.

**Outputs**: File paths: `chart_path` (time series), `tail_chart_path` (tail distribution, nullable).

**Error strategy**: `skip` — charts are cosmetic; the report can proceed without them.

**Function**: `analysis.plotting.plot_combined()`, `analysis.plotting.plot_tail_analysis()`

---

#### Node: `research_currency`

**Purpose**: Research currency intelligence: regime, capital controls, central bank intervention, liquidity, holiday risk, and recent market events. Combines a static knowledge base with optional web search augmentation.

**Inputs**: `validated_input` (pair → base/quote currencies).

**Output**: Currency intelligence with static KB fields and optional web-sourced fields.

**Contract**: `orchestration/contracts/currency_intelligence_output.json`

**Error strategy**: `fallback` — returns static KB only; web search is best-effort.

**Function**: `intelligence.currency_research.research_currency()`

---

## Phase 3 — Comparison, Intelligence & Verdict

Phase 3 compares reported metrics against source-computed values and produces a deterministic verdict. Which comparison path is taken depends on `exception_type`.

### Conditional Path: `stale`

#### Node: `compare_metrics`

**Purpose**: Compare user-reported staleness metrics against Frankfurter and Yahoo computed metrics. Computes absolute deviations for all three metrics.

**Inputs**: `validated_input` (reported metrics), `staleness_metrics`.

**Output**: Comparison with reported, Frankfurter, and Yahoo values plus deviation fields.

**Contract**: `orchestration/contracts/comparison_output.json` (staleness_comparison variant)

**Error strategy**: `skip`.

**Function**: `analysis.comparison.compare_metrics()`

---

### Conditional Path: `tail`

#### Node: `compare_tail_metrics`

**Purpose**: Compare user-reported tail parameters (daily move, upper/lower thresholds) against source-computed values.

**Inputs**: `validated_input` (reported tail params), `tailness_metrics`.

**Output**: Comparison with reported, Frankfurter, and Yahoo values plus deviation fields.

**Contract**: `orchestration/contracts/comparison_output.json` (tail_comparison variant)

**Error strategy**: `skip`.

**Function**: `analysis.tailness.compare_tail_metrics()`

---

### Shared Intelligence (always runs)

#### Node: `research_currency` (already in Phase 2)

Runs in parallel with core analysis. Feeds into both verdict engines.

---

### Verdict Nodes

#### Node: `evaluate_stale_verdict`

**Purpose**: Deterministic staleness verdict. Scores source agreement (0–2), currency characteristics (0–3), and web corroboration (0–3) for a total out of 8. Applies override: if BOTH sources exceed MODERATE_DEVIATION, verdict is NON-GENUINE.

**Inputs**: `comparison` (from `compare_metrics`), `intelligence` (from `research_currency`).

**Output**: Verdict with 5-tier classification, confidence level, score, and reasoning.

**Contract**: `orchestration/contracts/verdict_output.json`

**Error strategy**: `fallback` — returns INCONCLUSIVE with LOW confidence.

**Function**: `analysis.verdict_engine.evaluate_verdict()`

**Thresholds**:
| Score | Verdict |
|-------|---------|
| >= 6 | GENUINE |
| >= 4 | LIKELY GENUINE |
| == 3 | INCONCLUSIVE |
| >= 1 | LIKELY NON-GENUINE |
| 0 | NON-GENUINE |

**Override**: If `staleness_diff_frankfurter_days > 7 AND staleness_diff_yahoo_days > 7` → NON-GENUINE.

---

#### Node: `evaluate_tail_verdict`

**Purpose**: Deterministic tail exception verdict. Uses relative percentage thresholds for comparison: < 15% = close, 15–30% = moderate, > 50% = override.

**Inputs**: `tail_comparison` (from `compare_tail_metrics`).

**Output**: Same verdict shape as stale verdict.

**Contract**: `orchestration/contracts/verdict_output.json`

**Error strategy**: `fallback` — returns INCONCLUSIVE with LOW confidence.

**Function**: `analysis.tailness.evaluate_tail_verdict()`

---

## Phase 4 — LLM Commentary

Phase 4 is entirely optional. Only runs when `enable_llm = true` in the investigation input. The LLM **never calculates metrics** and **never overrides the deterministic verdict** — it only interprets results and provides additional context.

### Node: `llm_stale_commentary`

**Purpose**: Generate interpretive LLM commentary on staleness investigation results.

**Inputs**: All prior outputs — validated_input, source_coverage, staleness_metrics, comparison results, currency intelligence, verdict, and charts (encoded for vision-capable providers).

**Output**: LLM commentary dict with fields: `summary`, `source_agreement_analysis`, `regime_context`, `market_conditions`, `anomaly_assessment`, `confidence`, `options_tone` (or flat string for non-vision providers).

**Error strategy**: `skip` — returns None; report omits the LLM section.

**Provider support**: Claude (vision-capable, Anthropic SDK) and DeepSeek (OpenAI-compatible, no vision).

**Function**: `analysis.llm_investigator.llm_investigate()`

---

### Node: `llm_tail_commentary`

**Purpose**: Generate interpretive LLM commentary on tail exception results.

**Inputs**: All prior tail-specific outputs plus charts.

**Output**: Tail-specific LLM commentary.

**Error strategy**: `skip`.

**Function**: `analysis.llm_investigator.tail_llm_investigate()`

---

## Phase 5 — Report Generation

### Node: `build_report`

**Purpose**: Assemble all investigation data into a structured markdown report. Writes to `reports/{base}_{quote}_{cobdate}.md`.

**Inputs**: ALL prior node outputs — validated_input, source_coverage, staleness_metrics, tailness_metrics, comparison results, currency intelligence, verdict, LLM commentary, chart paths.

**Output**: Report file path, full markdown content, metadata (pair, exception_type, cobdate, timestamps).

**Contract**: `orchestration/contracts/report_output.json`

**Error strategy**: `fail` — if the report cannot be assembled and written, the investigation is considered incomplete.

**Function**: `main.build_markdown()`

**Report structure**:
1. Header (pair, COB date, exception type)
2. Data Coverage (expected vs actual per source)
3. Reported Metrics (user-provided values)
4. Source Metrics (Frankfurter + Yahoo computed values)
5. Comparison & Deviations (if applicable)
6. Currency Intelligence (from research)
7. Web Research (if enabled, with citations)
8. Verdict (classification, confidence, score, reasoning)
9. LLM Commentary (if enabled)
10. Charts (referenced as embedded images)

---

## Edge Summary (Data Flow)

| From | To | Data Passed |
|------|----|-------------|
| `validate_inputs` | `fetch_frankfurter`, `fetch_yahoo`, `research_currency`, `source_coverage` | Validated config params |
| `fetch_frankfurter` | `source_coverage`, `compute_staleness`, `compute_tailness`, `generate_charts` | Raw date/rate rows |
| `fetch_yahoo` | `source_coverage`, `compute_staleness`, `compute_tailness`, `generate_charts` | Raw date/rate rows |
| `compute_staleness` | `compare_metrics`, `build_report` | Staleness metrics per source |
| `compute_tailness` | `compare_tail_metrics`, `build_report` | Tail metrics per source |
| `generate_charts` | `llm_*_commentary`, `build_report` | Chart file paths |
| `research_currency` | `evaluate_*_verdict`, `llm_*_commentary`, `build_report` | Currency intelligence object |
| `compare_metrics` | `evaluate_stale_verdict` | Comparison with deviations |
| `compare_tail_metrics` | `evaluate_tail_verdict` | Tail comparison with deviations |
| `evaluate_stale_verdict` | `llm_stale_commentary`, `build_report` | Verdict with reasoning |
| `evaluate_tail_verdict` | `llm_tail_commentary`, `build_report` | Verdict with reasoning |
| `llm_stale_commentary` | `build_report` | LLM commentary (or null) |
| `llm_tail_commentary` | `build_report` | LLM commentary (or null) |
| `source_coverage` | `llm_*_commentary`, `build_report` | Coverage reports |

---

## Error Strategy Summary

| Strategy | Meaning | Applied To |
|----------|---------|------------|
| **fail** | Blocking error — investigation stops | `validate_inputs`, `build_report` |
| **fallback** | Return default/empty data; pipeline continues | `fetch_frankfurter`, `fetch_yahoo`, `compute_staleness`, `compute_tailness`, `research_currency`, `evaluate_*_verdict` |
| **skip** | Return null; downstream handles absence | `source_coverage`, `generate_charts`, `compare_metrics`, `compare_tail_metrics`, `llm_*_commentary` |

---

## Conditional Activation

| Condition | Active Nodes |
|-----------|--------------|
| `exception_type = "stale"` | `compare_metrics`, `evaluate_stale_verdict`, `llm_stale_commentary` |
| `exception_type = "tail"` | `compare_tail_metrics`, `evaluate_tail_verdict`, `llm_tail_commentary` |
| `enable_llm = true` | Conditional above + `llm_stale_commentary` or `llm_tail_commentary` |
| Always active | `validate_inputs`, `fetch_frankfurter`, `fetch_yahoo`, `source_coverage`, `compute_staleness`, `compute_tailness`, `generate_charts`, `research_currency`, `build_report` |
