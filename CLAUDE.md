# CLAUDE.md

## Project Name

FX Spot Staleness Investigation AI

---

## Purpose

This project investigates FX Spot staleness exceptions and determines whether a reported exception is:

* GENUINE
* LIKELY GENUINE
* INCONCLUSIVE
* LIKELY NON-GENUINE
* NON-GENUINE

The project focuses ONLY on staleness exceptions.

There is no benchmark source.

The investigation relies on:

Primary Source:

* Frankfurter API

Secondary Source:

* Yahoo Finance

The system compares user-reported staleness metrics against independently calculated metrics from both sources and gathers supporting currency information before producing a verdict.

---

# Commands

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Run Investigation

```bash
python main.py
```

There are currently:

* No tests
* No CI/CD pipeline
* No build scripts

---

# Required User Inputs

The investigation cannot start until ALL fields are provided.

Required:

```yaml
currency_pair:
analysis_period_days:

reported_metrics:
  staleness_days:
  longest_stale_streak_days:
  current_stale_streak_days:

cobdate:
```

Example:

```yaml
currency_pair: USD/INR

analysis_period_days: 500

reported_metrics:
  staleness_days: 92
  longest_stale_streak_days: 24
  current_stale_streak_days: 2

cobdate: 2026-06-14
```

If any field is missing:

STOP.

Ask the user for the missing values.

Never assume values.

---

# Project Structure

```text
fx_staleness_ai/

main.py

config.py

CLAUDE.md

requirements.txt

data_sources/
    frankfurter.py
    yahoo.py

analysis/
    staleness.py
    tailness.py
    comparison.py
    plotting.py
    verdict_engine.py

intelligence/
    currency_research.py

prompts/
    verdict_prompt.md

reports/
```

---

# Architecture

## Data Sources Layer

Each source must expose:

```python
get_fx_history(
    base,
    quote,
    start_date,
    end_date
)
```

Return:

```python
date
rate
```

as a pandas DataFrame.

### Frankfurter

Source of record.

Uses:

```python
requests
```

File:

```text
data_sources/frankfurter.py
```

### Yahoo Finance

Secondary validation source.

Uses:

```python
yfinance
```

File:

```text
data_sources/yahoo.py
```

---

# Analysis Layer

## Staleness Calculation

File:

```text
analysis/staleness.py
```

Current definition:

A data point is stale when:

```python
rate[t] == rate[t-1]
```

Outputs:

```python
{
    total_days,
    stale_days,
    staleness_pct,

    longest_streak_days,
    longest_streak_pct,

    current_streak_days,
    current_streak_pct
}
```

---

## Comparison Engine

File:

```text
analysis/comparison.py
```

Purpose:

Compare user-provided day-based metrics against computed source metrics:

* Reported total stale days vs Frankfurter and Yahoo stale days
* Reported longest stale streak (days) vs source longest streaks
* Reported current stale streak (days) vs source current streaks

Calculate deviations in days.

Output structure:

```python
{
    "reported": {
        "stale_days", "longest_days", "current_days"
    },
    "frankfurter": {
        "total_days", "stale_days",
        "longest_days", "current_days"
    },
    "yahoo": {
        "total_days", "stale_days",
        "longest_days", "current_days"
    },
    "deviations": {
        "staleness_diff_frankfurter_days",
        "staleness_diff_yahoo_days",
        "longest_diff_frankfurter_days",
        "longest_diff_yahoo_days",
        "current_diff_frankfurter_days",
        "current_diff_yahoo_days"
    }
}
```

---

## Plotting

File:

```text
analysis/plotting.py
```

Generate:

### Chart 1

Frankfurter Time Series

### Chart 2

Yahoo Time Series

### Chart 3

Overlay Comparison

### Chart 4

Stale Region Highlighting

Output:

PNG files.

---

# Investigation Workflow — Phase 1

When a user requests an investigation:

## Step 1

Check if all inputs are received.

If anything is missing:

Ask the user.

Never assume values.

---

## Step 2

Trigger data sourcing layer.

Then trigger analysis layer:

* Staleness calculation
* Comparison with reported metrics
* Plotting

---

## Step 3

Trigger currency intelligence.

Research:

* Currency regime
* Capital controls
* Central bank intervention
* Market liquidity
* Holiday effects

---

## Step 4

Always provide verdict based on data. No assumptions.

Never generate a verdict without evidence.

Always explain why a verdict was assigned.

# Currency Intelligence

File:

```text
intelligence/currency_research.py
```

Research:

## Currency Regime

Examples:

* Floating
* Managed Float
* Fixed
* Pegged

---

## Capital Controls

Determine whether:

* Fully convertible
* Partially controlled
* Restricted

---

## Central Bank Intervention

Determine whether:

* Regular intervention exists
* Known fixing regime exists

---

## Market Liquidity

Determine whether currency is:

* Major
* Minor
* Exotic

---

## Holiday Effects

Determine whether staleness may be caused by:

* Market holidays
* Central bank closures
* Regional trading restrictions

---

# Staleness Investigation Logic

The objective is NOT to determine if a rate is correct.

The objective IS:

Determine whether the reported staleness exception appears justified.

---

## Evidence Sources

Evidence may include:

### Source Agreement

Frankfurter and Yahoo show similar stale behavior.

### Source Disagreement

Frankfurter and Yahoo differ significantly.

### Currency Characteristics

Pegged currencies naturally produce long stable periods.

### Market Events

Holiday periods.

Market closures.

Central bank actions.

---

# Verdict Categories

## GENUINE

Conditions:

* Frankfurter confirms
* Yahoo confirms
* Currency characteristics support staleness

High confidence.

---

## LIKELY GENUINE

Conditions:

* Most evidence supports staleness
* Minor inconsistencies exist

---

## INCONCLUSIVE

Conditions:

* Evidence is mixed
* Sources disagree materially

---

## LIKELY NON-GENUINE

Conditions:

* Reported metrics materially exceed observed metrics
* No supporting currency characteristics found

---

## NON-GENUINE

Conditions:

* Strong disagreement between reported values and both sources
* No market explanation exists

---

# Coding Principles

Always:

* Use type hints where practical
* Keep functions small
* Write reusable modules
* Avoid business logic in main.py
* Prefer deterministic calculations over LLM reasoning

---

# Important Rules

Never generate a verdict without evidence.

Never assume missing user inputs.

Always calculate metrics before reasoning.

Always compare against both sources.

Always explain why a verdict was assigned.

Always provide confidence level.

---

# Future Enhancements

## Phase 2 [Completed]

Add:

```text
analysis/verdict_engine.py
```

Deterministic rule engine.

Produces:

* Verdict
* Confidence score
* Evidence summary

without requiring an LLM.

---

## Phase 3 [Completed]

Integrate internet search.

Research:

* Pegged currencies
* Currency regimes
* Central bank actions
* Trading restrictions
* Market events

---

## Phase 4 [Completed]

LLM-Assisted Investigation

Claude should:

* Review metrics
* Review charts
* Review currency intelligence
* Produce investigation commentary

The LLM should never calculate metrics.

The LLM should only interpret results.

---

## Phase 5 [Completed]

Capture Tail Exception

Objective

Detect whether a staleness exception at COB date is genuine or non-genuine by analyzing whether the price movement (shock) at COB is statistically unusual compared to historical behavior.

Definition — COB Shock

For each day:

```python
shock[t] = abs(rate[t] - rate[t-1])
```

This represents the daily FX movement magnitude.

Tail Exception Rule

A tail exception is triggered when:

```python
COB_shock < P1  OR  COB_shock > P99
```

Where:

* P1 = 1st percentile of historical shocks over the analysis window
* P99 = 99th percentile of historical shocks over the analysis window
* COB_shock = shock on COB date

### Tailness Calculation Module

File:

```text
analysis/tailness.py
```

Function:

```python
calculate_tailness(df, cobdate)
```

Input: DataFrame with ``date`` and ``rate`` columns, COB date string.

Output:

```python
{
    total_shock_days,         # number of daily shocks computed
    mean_shock,               # mean absolute daily shock
    median_shock,             # median absolute daily shock
    std_shock,                # standard deviation of shocks
    min_shock, max_shock,     # min / max shock values
    p1_threshold,             # 1st percentile shock value
    p99_threshold,            # 99th percentile shock value
    cob_shock,                # shock on COB date
    cob_percentile,           # percentile rank of COB shock
    is_tail_event,            # True if COB_shock < P1 or > P99
    tail_type,                # “below_p1”, “above_p99”, or “none”
    cob_zscore,               # (cob_shock - mean) / std
    cob_date_found,           # whether cobdate exists in data
}
```

No user-reported tail metrics. All values are computed from source data.

### Tail Exception Chart

File:

```text
analysis/plotting.py -> plot_tail_analysis()
```

Generates a 2-panel shock distribution histogram with P1/P99 thresholds and COB shock marker. Always plotted regardless of whether a tail event is detected.

### LLM Tail Prompts

Files:

```text
prompts/llm_prompts.py -> TAIL_SYSTEM_PROMPT, build_tail_investigation_prompt()
analysis/llm_investigator.py -> tail_llm_investigate()
```

Separate system prompt and prompt builder for tail exception LLM review. Tail commentary is supplementary — same graceful degradation pattern as staleness LLM.

---

# Success Criteria

Given:

* Currency pair
* Analysis period
* User-reported staleness metrics
* COB date

The system must:

1. Fetch historical data for the requested period.
2. Report actual data period and missing records per source.
3. Calculate staleness metrics.
4. Compare metrics (day-based).
5. Generate charts.
6. Research currency context.
7. Produce a transparent evidence-based verdict in markdown format.
8. Explain reasoning clearly.
