# Workflow Diagram

> **Mermaid diagram** of the FX Spot Investigation DAG. Phases are color-coded.
> Paste this into any Mermaid-compatible renderer (GitHub, Mermaid Live Editor, VS Code).

---

## Full DAG

```mermaid
flowchart TD
    subgraph Phase0["Phase 0: Input Validation"]
        A(validate_inputs):::phase0 -->|validated config| B
        A --> C
        A --> N
    end

    subgraph Phase1["Phase 1: Data Acquisition"]
        direction LR
        B[fetch_frankfurter]:::phase1 --> D[source_coverage]:::phase1
        C[fetch_yahoo]:::phase1 --> D
    end

    subgraph Phase2["Phase 2: Core Analysis"]
        direction LR
        B & C --> E[compute_staleness]:::phase2
        B & C --> F[compute_tailness]:::phase2
        B & C --> G[generate_charts]:::phase2
    end

    subgraph Phase2b["Phase 2b: Intelligence (parallel)"]
        A --> N[research_currency]:::phase2
    end

    subgraph Phase3["Phase 3: Comparison & Verdict"]
        direction LR
        E --> H{stale or tail?}:::decision
        F --> H2{stale or tail?}:::decision
        H -->|stale| K[compare_metrics]:::phase3
        H2 -->|tail| I[compare_tail_metrics]:::phase3
        K --> L[evaluate_stale_verdict]:::phase3
        I --> M[evaluate_tail_verdict]:::phase3
        N --> L
        N --> M
    end

    subgraph Phase4["Phase 4: LLM Commentary"]
        direction LR
        L -->|enable_llm| O[llm_stale_commentary]:::phase4
        M -->|enable_llm| P[llm_tail_commentary]:::phase4
        G --> O
        G --> P
    end

    subgraph Phase5["Phase 5: Report Generation"]
        J[build_report]:::phase5 --> R[(report.md)]:::output
    end

    D --> J
    E --> J
    F --> J
    G --> J
    N --> J
    L --> J
    M --> J
    O --> J
    P --> J

    classDef phase0 fill:#e1f5fe,stroke:#0288d1,stroke-width:2px
    classDef phase1 fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    classDef phase2 fill:#e8f5e9,stroke:#388e3c,stroke-width:2px
    classDef phase3 fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    classDef phase4 fill:#fce4ec,stroke:#c62828,stroke-width:2px
    classDef phase5 fill:#fff9c4,stroke:#f9a825,stroke-width:2px
    classDef decision fill:#efebe9,stroke:#5d4037,stroke-width:2px,shape:diamond
    classDef output fill:#e0f2f1,stroke:#004d40,stroke-width:2px,shape:cylinder
```

---

## Parallel Execution Model

The workflow has two parallel execution groups:

### Parallel Group 1: Data Fetch
```
fetch_frankfurter ──┐
                    ├──> source_coverage (barrier)
fetch_yahoo ────────┘
```

### Parallel Group 2: Core Analysis + Intelligence
```
fetch_frankfurter ──┬──> compute_staleness
                    ├──> compute_tailness
                    ├──> generate_charts
                    │
validate_inputs ────┴──> research_currency
```

All four nodes in Parallel Group 2 can execute concurrently — they share inputs but have no cross-dependency.

---

## Conditional Execution

```
                 ┌──> stale ──> compare_metrics ──> evaluate_stale_verdict ──> llm_stale_commentary
exception_type ──┤
                 └──> tail ───> compare_tail_metrics -> evaluate_tail_verdict ──> llm_tail_commentary
```

The stale and tail paths are mutually exclusive. Only one set of comparison/verdict nodes activates per investigation.

---

## Legend

| Phase | Color | Nodes | Parallelizable |
|-------|-------|-------|---------------|
| Phase 0: Input Validation | Blue | 1 | No |
| Phase 1: Data Acquisition | Orange | 3 | Source fetches |
| Phase 2: Core Analysis | Green | 4 | All 4 nodes |
| Phase 3: Comparison & Verdict | Purple | 4 | Research only |
| Phase 4: LLM Commentary | Red | 2 | One or none |
| Phase 5: Report Generation | Yellow | 1 | No |
