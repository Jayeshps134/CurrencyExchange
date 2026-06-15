# Phase 4: LLM-Assisted Investigation

## Status: PLANNED

## Context

The FX Spot Staleness Investigation AI currently produces a purely deterministic verdict via
`analysis/verdict_engine.py` — hardcoded thresholds, static KB lookups, and keyword-matched web
snippet parsing. The verdict is correct but lacks the nuanced reasoning a human analyst would
provide: weaving together source agreement patterns, currency regime context, market events, and
data quality caveats into a narrative commentary.

Phase 4 introduces LLM-assisted investigation. Following the architectural rule from CLAUDE.md —

> *The LLM should never calculate metrics.*
> *The LLM should only interpret results.*

— the LLM acts as an **interpreter**, not a calculator. It receives pre-computed metrics,
deviations, currency intelligence, and web research, then produces a natural-language
investigation commentary. The deterministic verdict engine remains the primary verdict;
the LLM commentary enriches the report with contextual insight.

## Design Decisions

### LLM Provider: Anthropic Claude API

- Natural fit — project documentation and CLAUDE.md refer to "Claude" throughout.
- Strong JSON-structured output for extractable analysis sections.
- Vision support (can review chart images alongside tabular data).
- SDK: `anthropic` Python package.

### Integration Pattern: Supplementary, Not Replace

- The deterministic `evaluate_verdict()` remains the single source of truth for verdict + confidence.
- The LLM commentary is a **new section** in the markdown report, not an override.
- This preserves determinism, reproducibility, and auditability.

### Where LLM Commentary Adds Value

| Dimension | Current (Deterministic) | LLM Enhancement |
|-----------|------------------------|-----------------|
| Source agreement | Binary threshold check (≤3d, ≤7d) | Narrative: "Frankfurter shows 3 stale days, Yahoo 0 — the 4-day gap is small for a liquid major pair" |
| Deviations | Raw numbers in table | Context: "A 92-day report on a pegged currency would be expected, but here the reported streak exceeds even USD/CNY norms" |
| Web research | Keyword-matched snippets displayed raw | Synthesis: "The RBI's March 2026 intervention statement aligns with the reported period..." |
| Data quality | Missing records count | Covers impact: "Yahoo missing 4 sessions — these fell over Easter when European markets closed" |
| Chart | Static PNG | Visual pattern description from chart analysis |

## Files Created

### `analysis/llm_investigator.py` (NEW)

LLM investigation orchestration module. Stateless functions — no class, no global state.

**Public API:**

```python
def llm_investigate(
    pair: str,
    period_days: int,
    start_date: str,
    cobdate: str,
    frank_report: dict,
    yahoo_report: dict,
    frank_metrics: dict,
    yahoo_metrics: dict,
    comparison: dict,
    intelligence: CurrencyIntelligence,
    verdict: dict,
    chart_path: str | None = None,
    api_key: str | None = None,
) -> dict | None:
```

**Returns** dict (or `None` if unavailable/failed):

```python
{
    "commentary": str,                # Full narrative commentary (markdown)
    "source_assessment": str,         # Source agreement/disagreement commentary
    "currency_context": str,          # Regime + controls context commentary
    "market_context": str,            # Web research + events synthesis
    "verdict_reflection": str,        # How LLM assessment aligns with deterministic verdict
    "key_observations": list[str],    # 3-5 bullet-point observations
    "warnings": list[str],            # Data quality or caveat warnings
    "model_used": str,                # e.g. "claude-sonnet-4-20250514"
}
```

**Internal helpers:**

- `build_system_prompt()` — Returns system prompt string (loaded from template, see below).
- `build_user_prompt(pair, ...)` — Constructs structured user prompt from all investigation data.
- `encode_chart(chart_path)` — Base64-encodes the chart PNG for vision input; returns `None` if file missing.
- `call_llm(api_key, system, messages, max_tokens=4096)` — Single Anthropic API call with error handling.
- `parse_response(response)` — Extracts structured fields from the LLM response.

**Error handling:**

| Condition | Behavior |
|-----------|----------|
| `ANTHROPIC_API_KEY` not set | Return `None`; caller shows "LLM commentary unavailable" |
| API call fails (network) | Return `None`; report shows "LLM commentary unavailable (API error)" |
| API returns incomplete response | Return partial with `warnings` field populated |
| Chart file not found | Omit vision input; prompt with text summary only |

### `prompts/llm_prompts.py` (NEW, replaces `verdict_prompt.py` placeholder)

Prompt template module. No business logic, no imports from project modules.

**System Prompt (`SYSTEM_PROMPT`)** — one constant string:

```
You are an FX market analyst investigating a reported FX spot staleness exception.
Your role is to INTERPRET the data below — never calculate or recalculate metrics.
All metrics have been independently computed. Focus on:

1. Whether the source data (Frankfurter, Yahoo) supports the reported staleness.
2. Whether the currency's regime, liquidity, and market structure make prolonged
   stable periods expected or unusual.
3. Whether web research findings (central bank actions, market events, holidays)
   provide context for the reported period.
4. Whether data quality (missing records, gaps) could affect the results.

Be specific. Reference exact numbers. Acknowledge uncertainty. Do not insert
opinions unsupported by the data provided.
```

**User Prompt (`build_investigation_prompt(...)`) — builder function:**

Returns a structured markdown prompt with sections:
- Investigation parameters (pair, period, window)
- Data coverage summary (source, records, missing)
- Reported metrics
- Source staleness metrics (tabular)
- Deviations (tabular)
- Currency intelligence summary
- Web research findings
- Deterministic verdict (so LLM can reference/reflect on it)
- Instruction to produce structured JSON commentary

## Files Modified

### `prompts/verdict_prompt.py`

**Replaced** with a redirect import:

```python
from prompts.llm_prompts import SYSTEM_PROMPT, build_investigation_prompt

__all__ = ["SYSTEM_PROMPT", "build_investigation_prompt"]
```

This maintains backward compatibility if other modules reference `prompts.verdict_prompt`.

### `main.py`

**Changes:**

1. New import at top:
   ```python
   from analysis.llm_investigator import llm_investigate
   ```

2. `investigate()` — add `enable_llm=True` parameter (default `True`):
   ```python
   def investigate(..., enable_web_search=True, enable_llm=True):
   ```

3. After `evaluate_verdict()` call, insert LLM call:
   ```python
   llm_commentary = None
   if enable_llm:
       llm_commentary = llm_investigate(
           pair, period_days, start_date, cobdate,
           frank_report, yahoo_report,
           frank_metrics, yahoo_metrics,
           comparison, intelligence, verdict,
           chart_path=chart_filename
       )
   ```

4. `build_markdown()` — add new parameter `llm_commentary=None` and insert section:
   ```
   ## LLM Investigation Commentary

   {commentary}

   ---

   ### Key Observations
   - {obs1}
   - {obs2}
   ...

   ### Verdict Reflection
   {verdict_reflection}

   ### Warnings
   - {warn1}
   ...
   ```

   If `llm_commentary` is `None`, skip the entire section (no placeholder text).

5. Save `llm_commentary` to a JSON file alongside the report:
   ```python
   llm_path = f"reports/{base}_{quote}_{cobdate}_llm.json"
   ```
   This allows re-reading without re-querying the API.

### `requirements.txt`

Add line:
```
anthropic>=0.49.0
```

## Data Flow (Phase 4 Addition)

```
investigate()
├── ... (all existing Phase 1-3 logic: fetch, staleness, compare, research, verdict)
│
└── NEW: if enable_llm and ANTHROPIC_API_KEY is set:
    └── llm_investigate(
            all computed data,
            chart_path
        )
        ├── build_system_prompt()
        ├── build_user_prompt(all data)
        ├── encode_chart(chart_path) → base64 (optional)
        ├── call_llm(system_prompt, user_prompt, vision_data)
        │   ├── anthropic.Anthropic(api_key=...)
        │   └── client.messages.create(...)
        ├── parse_response(response) → structured dict
        └── return dict or None
    │
    └── build_markdown(..., llm_commentary)
        └── Includes "## LLM Investigation Commentary" section
```

## Report Output — New Section

The `llm_commentary` section appears between "Web Research" and "Verdict" in the report (before the verdict, so the LLM's interpretation is read before the final verdict):

```markdown
## LLM Investigation Commentary

[Full narrative commentary from Claude — 2-4 paragraphs weaving together
source agreement, currency context, and market events.]

### Key Observations
- Frankfurter confirms 3 stale days vs reported 4 — a 1-day gap well within
  normal bounds for a major liquid pair like USD/EUR.
- No currency regime or structural factors would produce sustained stable rates.
- Web research found no central bank interventions in the analysis window.

### Verdict Reflection
The reported metrics align closely with independently computed data. The
deterministic verdict of GENUINE (HIGH confidence) is well supported by the
available evidence.

### Warnings
- Yahoo shows 0 stale days vs Frankfurter's 3 — the small gap is unremarkable
  for a free-floating major pair.
```

## Verification

1. **Run with API key set:** `ANTHROPIC_API_KEY=sk-... python main.py`
   - Verify "LLM Investigation Commentary" section appears in report
   - Verify content is relevant and references actual numbers from the report
   - Verify deterministic verdict is unchanged

2. **Run without API key:** `python main.py`
   - Verify no LLM section appears (clean absence, no error message)
   - Verify existing report output is unchanged

3. **Run with invalid API key:** `ANTHROPIC_API_KEY=invalid python main.py`
   - Verify graceful fallback — LLM section absent, error noted if relevant

4. **Run default investigation:** `python main.py` (USD/CNY with 40 stale days)
   - Verify LLM commentary addresses the NON-GENUINE verdict and explains why
   - Verify commentary incorporates web research findings

5. **Compare runs:**
   - Generate reports with and without `enable_llm=False`
   - Diff the two files — should only differ by the LLM section
   - Verify no regression in existing data/tables/formatting

## Non-Goals

- LLM **replacing** the deterministic verdict engine. The verdict remains rule-based.
- LLM calculating or recalculating any metric. All numbers come from `staleness.py` / `comparison.py`.
- Streaming LLM output. Blocking single-call is simpler and sufficient for a CLI investigation tool.
- Interactive LLM conversation. The investigation is a single-pass pipeline.
- Vision analysis if no chart file exists. The prompt includes a text data summary instead.
