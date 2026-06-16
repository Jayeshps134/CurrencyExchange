# FX Spot Investigation — Orchestration Layer

> **Library-agnostic workflow orchestration** for the FX Spot Staleness/Tail Exception Investigation AI.
> This layer decomposes the monolithic `main.py::investigate()` into a **declarative DAG** with explicit nodes, edges, data contracts, and provider interfaces — consumable by **any** agent framework or custom executor.

---

## Why This Exists

The original codebase has a single 538-line `investigate()` function that:
- Combines orchestration logic, validation, data flow, and report building in one place
- Hard-codes execution sequencing
- Buries data shapes in function signatures and comments
- Is tied to Python + pandas runtime

The orchestration layer separates **what to do** from **how to do it** — the workflow definition and data contracts are pure metadata (JSON, Markdown) that any framework can parse and execute.

---

## Directory Structure

```
orchestration/
├── README.md                         # This file — top-level overview
├── workflow.md                       # Human-readable workflow graph
├── workflow.json                     # Machine-readable DAG definition
├── config_schema.json                # Full system configuration schema
├── provider_interfaces.md            # Adapter pattern for pluggable providers
├── contracts/                        # Data contracts (JSON Schema)
│   ├── input_schema.json             # User input validation
│   ├── frankfurter_output.json       # Frankfurter data + coverage
│   ├── yahoo_output.json             # Yahoo data + coverage
│   ├── staleness_output.json         # Staleness metrics
│   ├── tailness_output.json          # Tail exception metrics
│   ├── comparison_output.json        # Comparison results (stale + tail)
│   ├── verdict_output.json           # Deterministic verdict
│   ├── currency_intelligence_output.json  # Currency intelligence
│   └── report_output.json            # Final report
└── examples/
    └── workflow_diagram.md           # Mermaid flow diagram
```

---

## How to Use This Layer

The orchestration layer is **framework-agnostic** — use it however your execution environment prefers:

### As a Human

1. **Read** `workflow.md` to understand what the pipeline does, phase by phase.
2. **Reference** `contracts/*.json` to know the shape of data at every step.
3. **Consult** `provider_interfaces.md` to add a new data source or LLM provider.
4. **View** `examples/workflow_diagram.md` for the visual flow.

### As a Python Executor

```python
import json

# Load the DAG definition
with open("orchestration/workflow.json") as f:
    dag = json.load(f)

# Iterate phases sequentially, nodes in parallel where declared
for phase in dag["phases"]:
    print(f"Executing {phase['name']}...")
    for node_id in phase["nodes"]:
        node = next(n for n in dag["nodes"] if n["id"] == node_id)
        if node["condition"]:
            # Check condition against investigation context
            ...
        # Dispatch to function module.callable()
        ...
```

### As an Agent Framework (LangChain / CrewAI / AutoGen)

1. Load `workflow.json` to define the agent/task graph.
2. Validate step outputs against `contracts/*.json` using any JSON Schema validator.
3. Use `config_schema.json` to populate the runtime configuration.
4. Follow `provider_interfaces.md` to register tool/agent callables for each node.

### As a Bash/Makefile Pipeline

```bash
# Phase 1: Data Acquisition — run both sources
python -c "from data_sources.frankfurter import get_fx_history; ..." > /tmp/frankfurter.json
python -c "from data_sources.yahoo import get_fx_history; ..." > /tmp/yahoo.json

# Phase 2: Core Analysis — run in parallel
python -c "from analysis.staleness import calculate_staleness; ..." &
python -c "from analysis.tailness import calculate_tailness; ..." &
wait
```

---

## Quickstart

### 1. Validate Inputs

Check your investigation parameters against the input schema:

```bash
# Using Python's jsonschema library
python -c "
import json, jsonschema
with open('orchestration/contracts/input_schema.json') as f:
    schema = json.load(f)
inputs = {'pair': 'USD/INR', 'period_days': 500, 'cobdate': '2026-06-14',
          'exception_type': 'stale', 'reported_staleness_days': 92,
          'reported_longest_days': 24, 'reported_current_days': 2}
jsonschema.validate(inputs, schema)
print('✓ Inputs valid')
"
```

### 2. Run Any Phase Independently

Each phase can run standalone with pre-generated data:

```bash
# Run just Phase 3 (comparison + verdict) with pre-computed metrics
python -c "
from analysis.comparison import compare_metrics
comparison = compare_metrics(
    reported_stale_days=92, reported_longest_days=24, reported_current_days=2,
    frankfurter_metrics={...}, yahoo_metrics={...}
)
print(comparison)
"
```

### 3. Validate an Output Contract

```bash
python -c "
import json, jsonschema
with open('orchestration/contracts/verdict_output.json') as f:
    schema = json.load(f)
verdict = {'verdict': 'GENUINE', 'confidence': 'HIGH', 'score': 7,
           'reason': 'Both sources confirm high staleness...',
           'verdict_type': 'staleness'}
jsonschema.validate(verdict, schema)
print('✓ Verdict matches contract')
"
```

---

## Data Contracts

Each contract is a **JSON Schema (draft-07)** file defining the exact shape of data at every step boundary.

| Contract | Description | Source of Truth |
|----------|-------------|-----------------|
| `input_schema.json` | User-provided investigation parameters | `main.py::investigate()` signature |
| `frankfurter_output.json` | Frankfurter API data + coverage | `data_sources/frankfurter.py` |
| `yahoo_output.json` | Yahoo Finance data + coverage | `data_sources/yahoo.py` |
| `staleness_output.json` | Staleness metrics (per source) | `analysis/staleness.py::calculate_staleness()` |
| `tailness_output.json` | Tail metrics (per source) | `analysis/tailness.py::calculate_tailness()` |
| `comparison_output.json` | Comparison results (stale or tail) | `analysis/comparison.py`, `analysis/tailness.py` |
| `verdict_output.json` | Deterministic verdict | `analysis/verdict_engine.py`, `analysis/tailness.py` |
| `currency_intelligence_output.json` | Currency intelligence | `intelligence/currency_research.py` (`CurrencyIntelligence` dataclass) |
| `report_output.json` | Final report metadata | `main.py::build_markdown()` |

### Using Contracts

```python
import json
from jsonschema import validate

# Load a contract
with open("orchestration/contracts/staleness_output.json") as f:
    schema = json.load(f)

# Validate your data against it
metrics = {"frankfurter": {...}, "yahoo": {...}}
validate(metrics, schema)  # raises ValidationError on mismatch
```

---

## Configuration Schema

`config_schema.json` defines the full system configuration:

| Section | Properties | Description |
|---------|-----------|-------------|
| `data_sources` | frankfurter, yahoo | Source-specific settings (base URLs, timeouts) |
| `llm_providers` | claude, deepseek, default_provider, enabled | LLM provider settings (model, API key env var) |
| `web_search` | enabled, provider, max_results, cache | Web search configuration |
| `file_paths` | report_dir, image_dir, report_suffixes | Output directory and naming |
| `plotting` | dpi, figsize, chart toggles | Rendering configuration |
| `logging` | level, format, file | Diagnostic logging |

### Override Hierarchy

1. Default values from `config_schema.json`
2. Environment variables for API keys
3. Investigation input overrides (`enable_web_search`, `enable_llm`, `llm_provider`)

---

## Workflow Summary

```
Phase 0 ──> Phase 1 ──> Phase 2 ──> Phase 3 ──> Phase 4 ──> Phase 5
Validate    Fetch      Analyze    Compare     LLM         Report
            │          │          │           │
            │  ┌───┐   │  ┌───┐   │  ┌───┐    │  ┌───┐    │
            │  │F  │   │  │S  │   │  │C  │    │  │L  │    │
            │  │R  │   │  │T  │   │  │I  │    │  │L  │    │
            │  │A  │──>│  │A  │──>│  │N  │───>│  │M  │───>│
            │  │N  │   │  │L  │   │  │T  │    │  │   │    │
            │  │K  │   │  │   │   │  │   │    │  └───┘    │
            │  └───┘   │  └───┘   │  └───┘    │           │
            │  ┌───┐   │  ┌───┐   │  ┌───┐    │           │
            │  │Y  │   │  │T  │   │  │V  │    │           │
            │  │A  │   │  │L  │   │  │R  │    │           │
            │  │H  │──>│  │N  │──>│  │D  │────┘           │
            │  │OO │   │  │   │   │  │   │                │
            │  └───┘   │  └───┘   │  └───┘                │
            │          │  ┌───┐   │                       │
            │          │  │CH │   │                       │
            │          │  │RT │───┘                       │
            │          │  └───┘                           │
            │          │  ┌───┐                           │
            │          │  │INT│───────────────────────────┘
            │          │  └───┘
```

---

## Framework Compatibility

| Framework | How to Consume |
|-----------|---------------|
| **Python (native)** | Load `workflow.json`, iterate nodes, dispatch to modules via `importlib` |
| **LangChain** | Each node = a `RunnableLambda` or tool; DAG edges = `RunnableParallel`, `RunnablePassthrough` |
| **CrewAI** | Each node = a `Task`; phases = a `Crew`; agents = configured per responsibility |
| **AutoGen** | Each node = an agent with function capabilities; group chat manages the DAG |
| **Bash / Makefile** | Data contracts as JSON files; phases as shell targets; `jq` for validation |
| **Apache Airflow** | Each node = a `PythonOperator`; phase = a `DAG`; parallel groups = `TaskGroup` |
| **Prefect** | Each node = a `@task`; phase = a `@flow`; contracts via pydantic `BaseModel` |
| **Any framework** | Parse the static JSON, validate against schemas, dispatch to Python functions |

---

## Relationship to main.py

The orchestration layer **does not replace** `main.py`. It documents what `main.py` does so external tools can replicate it. The existing `investigate()` function remains the reference executor — the orchestration layer is the **declarative specification** of that execution.

When `main.py` or its modules are updated, the orchestration contracts should be updated in parallel to stay in sync.

---

## Versioning

- **`workflow.json` version**: 1.0.0
- **Contracts**: follow semantic versioning alongside the project
- **Breaking changes**: increment the contract version; maintain backward-compatible contracts for at least one release cycle
