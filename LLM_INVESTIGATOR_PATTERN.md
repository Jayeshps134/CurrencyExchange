# LLM-Assisted Investigation Pattern

*A reusable architecture for adding LLM-powered analysis commentary to any
deterministic data pipeline — extracted from the FX Spot Staleness
Investigation AI (Phases 1–4).*

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [The Golden Rules](#2-the-golden-rules)
3. [File Structure](#3-file-structure)
4. [Module: `llm_investigator.py`](#4-module-llm_investigatorpy)
5. [Module: `prompts/llm_prompts.py`](#5-module-promptslm_prompts)
6. [Wiring Into a Pipeline](#6-wiring-into-a-pipeline)
7. [Provider System (Claude / DeepSeek)](#7-provider-system)
8. [Response Schema](#8-response-schema)
9. [Error Handling Reference](#9-error-handling-reference)
10. [Adding a New Provider](#10-adding-a-new-provider)

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         Your Pipeline                           │
│                                                                 │
│   ┌──────┐   ┌──────────┐   ┌───────────┐   ┌──────────────┐  │
│   │Fetch │──▶│Calculate │──▶│Compare    │──▶│ Deterministic │  │
│   │Data  │   │Metrics   │   │vs Reported│   │ Verdict Engine│  │
│   └──────┘   └──────────┘   └───────────┘   └──────┬───────┘  │
│                                                     │          │
│                                                     ▼          │
│                                            ┌──────────────────┐│
│                                            │  LLM Investigator ││
│                                            │  (supplementary)  ││
│                                            └────────┬─────────┘│
│                                                     │          │
│                                                     ▼          │
│                                            ┌──────────────────┐│
│                                            │  Final Report    ││
│                                            │  (deterministic  ││
│                                            │   + commentary)  ││
│                                            └──────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

**Key idea:** The LLM is a *supplementary interpreter*, never a calculator.
The deterministic pipeline computes all metrics, makes all decisions.
The LLM receives those pre-computed results and produces narrative
commentary — adding human-readable interpretation without overriding
rule-based outputs.

---

## 2. The Golden Rules

| # | Rule | Why |
|---|------|-----|
| 1 | **LLM never calculates metrics** | Metrics must be deterministic and reproducible. LLMs hallucinate numbers. |
| 2 | **LLM never replaces the deterministic verdict** | The rule-based engine is the source of truth. LLM commentary is supplementary. |
| 3 | **Graceful degradation is mandatory** | No API key → no LLM section. No crash, no placeholder text, no warnings. |
| 4 | **System prompt constrains the LLM** | The prompt tells the LLM *exactly* what fields to produce and what questions to answer. |
| 5 | **Structured JSON output** | The LLM outputs structured JSON, not freeform text. This makes the commentary renderable and queryable. |
| 6 | **Response parsing has fallbacks** | If JSON parsing fails, wrap the raw text as commentary and flag a warning. Never fail the pipeline. |

---

## 3. File Structure

```
your_project/
│
├── analysis/
│   ├── llm_investigator.py      # Orchestrator: prompt building, API calls, response parsing
│   └── ... (your other analysis modules)
│
├── prompts/
│   └── llm_prompts.py           # Prompt templates: system prompt + user prompt builder
│
├── main.py                      # Your pipeline — wired to call llm_investigate()
│
└── requirements.txt             # Dependencies
```

---

## 4. Module: `llm_investigator.py`

This is the core orchestrator. It handles five concerns:

### a) Provider registry

```python
PROVIDERS = {
    "claude": {
        "env_key": "ANTHROPIC_API_KEY",
        "default_model": "claude-sonnet-4-20250514",
        "supports_vision": True,
        "label": "Claude",
    },
    "deepseek": {
        "env_key": "DEEPSEEK_API_KEY",
        "default_model": "deepseek-chat",
        "supports_vision": False,
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com",
    },
}
```

Each provider entry defines:
- `env_key` — the environment variable to check for the API key
- `default_model` — fallback model ID if none specified
- `supports_vision` — whether the provider can process chart images
- `label` — human-readable name for logging/report attribution
- `base_url` — (OpenAI-compatible only) API endpoint URL

### b) API key resolution

```python
def _resolve_api_key(provider="claude", api_key=None):
    """Check explicit parameter first, then env var <PROVIDER>_API_KEY."""
    if api_key:
        return api_key
    env_var = PROVIDERS[provider]["env_key"]
    return os.environ.get(env_var)  # None if unset → LLM disabled
```

### c) Chart encoding (vision input)

```python
def _encode_chart(chart_path):
    """Base64-encode a PNG for vision-capable providers. Returns None on failure."""
    if not chart_path:
        return None
    # Only called when provider["supports_vision"] is True
    # Returns data URI: data:image/png;base64,...
```

### d) Provider-specific callers

**Claude (Anthropic SDK):**

```python
def _call_claude(api_key, system_prompt, user_prompt, chart_data_uri=None, model=..., max_tokens=4096):
    from anthropic import Anthropic
    client = Anthropic(api_key=api_key)
    content = []
    if chart_data_uri:
        content.append({"type": "image", "source": {"type": "base64", ...}})
    content.append({"type": "text", "text": user_prompt})
    response = client.messages.create(
        model=model,
        system=system_prompt,
        messages=[{"role": "user", "content": content}],
        max_tokens=max_tokens,
    )
    # Extract text from response blocks
    return _parse_response(text, model)
```

**OpenAI-compatible (DeepSeek, etc.):**

```python
def _call_openai_compat(api_key, system_prompt, user_prompt, base_url, model=..., max_tokens=4096):
    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=base_url)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
    )
    text = response.choices[0].message.content
    return _parse_response(text, model)
```

### e) Response parsing

```python
def _parse_response(text, model_used):
    """Extract JSON from LLM response with three fallback layers:

    1. Strip ```json ... ``` fences
    2. Try json.loads()
    3. If parsing fails, wrap raw text as commentary-only dict
    """
    if not text or not text.strip():
        return None

    cleaned = text.strip()
    # Strip markdown fences
    if cleaned.startswith("```"):
        start = cleaned.find("\n")
        end = cleaned.rfind("```")
        cleaned = cleaned[start:end].strip() if end > start else cleaned

    try:
        result = json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        result = {
            "commentary": text,
            "warnings": ["LLM response could not be parsed as structured JSON"],
        }

    # Fill missing fields with defaults
    defaults = {"commentary": "", "source_assessment": "", ...}
    for key, default in defaults.items():
        result.setdefault(key, default)

    result["model_used"] = model_used
    return result
```

### f) Public API

```python
def llm_investigate(
    pair, period_days, start_date, cobdate,
    frank_report, yahoo_report,
    frank_metrics, yahoo_metrics,
    comparison, intelligence, verdict,
    chart_path=None,
    provider="claude",
    api_key=None,
    model=None,
):
    """Run LLM investigation. Returns structured dict or None."""

    # 1. Resolve API key — return None if unavailable
    key = _resolve_api_key(provider, api_key)
    if not key:
        return None

    # 2. Build prompts
    system_prompt = SYSTEM_PROMPT
    user_prompt = build_investigation_prompt(...)

    # 3. Encode chart if provider supports vision
    config = PROVIDERS[provider]
    chart_uri = _encode_chart(chart_path) if config["supports_vision"] else None

    # 4. Dispatch to provider-specific caller
    result = _call_llm(provider, key, system_prompt, user_prompt, chart_uri, model)

    return result
```

---

## 5. Module: `prompts/llm_prompts.py`

### System Prompt

The system prompt is a constant string that establishes the LLM's role,
constraints, and output format:

```python
SYSTEM_PROMPT = """You are an analyst investigating a reported data exception.

Your role is to INTERPRET the data below — never calculate or recalculate metrics.
All metrics have been independently computed by the investigation system.

Focus on:

1. **Source agreement** — Does source X and source Y support the reported metric?
   Are the deviations small enough to be noise, or do they indicate a genuine discrepancy?

2. **Domain characteristics** — Does the domain's structural factors make the
   reported pattern expected or unusual?

3. **Context** — Do external findings explain the reported pattern?

4. **Data quality** — Could missing records, gaps, or coverage differences affect the analysis?

Be specific. Reference exact numbers. Acknowledge uncertainty.
Do not insert opinions unsupported by the data.

Output your analysis as structured JSON with these fields:
- commentary: str — Full narrative commentary (2-4 paragraphs)
- source_assessment: str — Assessment of source agreement/disagreement
- domain_context: str — Domain-specific context commentary
- context_synthesis: str — External context synthesis
- verdict_reflection: str — Whether the deterministic verdict aligns with your reading
- key_observations: list[str] — 3-5 bullet-point observations
- warnings: list[str] — Data quality caveats (empty list if none)"""
```

### User Prompt Builder

A function that formats all pre-computed data into a structured
markdown prompt. The exact sections depend on your domain, but the
pattern is always:

```python
def build_user_prompt(
    # All pre-computed data as parameters
    ...
) -> str:
    lines = []

    # 1. Investigation header
    lines.append("# Investigation — Data for LLM Review")
    lines.append(f"- **Subject:** {subject}")
    lines.append("")

    # 2. Data coverage / quality
    lines.append("## Data Coverage")
    # ... tables showing completeness ...

    # 3. Reported values
    lines.append("## Reported Metrics")
    # ... user-provided values ...

    # 4. Independently computed metrics
    lines.append("## Source Metrics (independently computed)")
    # ... algorithmically calculated values ...

    # 5. Deviations / comparison
    lines.append("## Deviations")
    # ... differences between reported and computed ...

    # 6. Domain intelligence / context
    lines.append("## Domain Intelligence")
    # ... static knowledge or research results ...

    # 7. External research (if any)
    lines.append("## External Research")
    # ... web search results, lookup data ...

    # 8. Deterministic verdict (for reference)
    lines.append("## Deterministic Verdict")
    # ... the rule-based decision ...

    # 9. Instructions (repeat output format)
    lines.append("## Instructions")
    lines.append("Review the data above and produce structured JSON with:")
    # ... list all expected fields ...
    lines.append("IMPORTANT: Do NOT recalculate any metrics. Interpret what is provided.")

    return "\n".join(lines)
```

---

## 6. Wiring Into a Pipeline

In your main pipeline file (e.g. `main.py`), you need four changes:

### a) Import

```python
from analysis.llm_investigator import llm_investigate
```

### b) Add parameter to your investigation function

```python
def investigate(
    ...,
    enable_llm=True,          # master switch
    llm_provider="claude",    # "claude" or "deepseek"
):
```

### c) Call after deterministic verdict

```python
def investigate(...):
    # ... all your existing pipeline logic (fetch, calculate, compare, verdict) ...

    llm_commentary = None
    if enable_llm:
        llm_commentary = llm_investigate(
            pair=pair,
            period_days=period_days,
            start_date=start_date,
            cobdate=cobdate,
            frank_report=frank_report,
            yahoo_report=yahoo_report,
            frank_metrics=frank_metrics,
            yahoo_metrics=yahoo_metrics,
            comparison=comparison,
            intelligence=intelligence,
            verdict=verdict,
            chart_path=chart_filename,
            provider=llm_provider,
        )
```

### d) Include in your report output

```python
def build_report(..., llm_commentary=None):
    # ... all your existing sections ...

    if llm_commentary is not None:
        lines.append("## LLM Investigation Commentary")
        if llm_commentary.get("commentary"):
            lines.append(llm_commentary["commentary"])
        if llm_commentary.get("key_observations"):
            for obs in llm_commentary["key_observations"]:
                lines.append(f"- {obs}")
        if llm_commentary.get("verdict_reflection"):
            lines.append(f"**Verdict Reflection:** {llm_commentary['verdict_reflection']}")
        if llm_commentary.get("warnings"):
            for warn in llm_commentary["warnings"]:
                lines.append(f"- {warn}")
        if llm_commentary.get("model_used"):
            lines.append(f"*Generated by {llm_commentary['model_used']}*")
```

The key rule: **show nothing when `llm_commentary is None`**. No
section header, no placeholder, no "not available" text. The section
simply doesn't appear.

---

## 7. Provider System

### Claude (Anthropic)

```
Env var:    ANTHROPIC_API_KEY
SDK:        anthropic>=0.49.0
Vision:     ✅ Supported (chart images)
Default model: claude-sonnet-4-20250514
Cost:       ~$15/1M output tokens

pip install anthropic
ANTHROPIC_API_KEY="sk-ant-..." python main.py
```

### DeepSeek

```
Env var:    DEEPSEEK_API_KEY
SDK:        openai>=1.0.0 (OpenAI-compatible)
Vision:     ❌ Not supported
Default model: deepseek-chat
Cost:       ~$0.28/1M output tokens (~50× cheaper than Claude)

pip install openai
DEEPSEEK_API_KEY="sk-..." python main.py
```

### Switching providers at runtime

```python
# In your main.py:
investigate(
    ...,
    llm_provider="deepseek",  # or "claude"
)
```

### requirements.txt

```
anthropic>=0.49.0     # Only needed if using Claude
openai>=1.0.0         # Only needed if using DeepSeek (or other OpenAI-compatible)
```

Both are optional. The import is lazy (inside the `try` block), so only
the one matching your chosen provider needs to be installed.

---

## 8. Response Schema

```python
{
    # Required (always present)
    "commentary": str,              # Full narrative (2-4 paragraphs)
    "source_assessment": str,       # Source agreement/disagreement
    "domain_context": str,          # Domain-specific context
    "context_synthesis": str,       # External research synthesis
    "verdict_reflection": str,      # Alignment with deterministic verdict
    "key_observations": [str],      # 3-5 bullet points
    "warnings": [str],              # Data quality caveats (empty list if none)

    # Added by the system
    "model_used": str,              # e.g. "claude-sonnet-4-20250514" or "deepseek-chat"
}
```

---

## 9. Error Handling Reference

| Condition | Behavior |
|-----------|----------|
| API key not set | `llm_investigate()` returns `None`; LLM section absent from report |
| API key invalid | `_call_*()` catches exception, logs error, returns `None` |
| Network failure | `_call_*()` catches exception, logs error, returns `None` |
| SDK not installed | Lazy import raises `ImportError`, caught, logged, returns `None` |
| Chart file not found | `_encode_chart()` returns `None`; vision input skipped |
| LLM returns empty text | `_parse_response()` returns `None` |
| LLM returns non-JSON | Raw text wrapped as `{"commentary": text, "warnings": [...]}` |
| LLM returns partial JSON | Missing fields filled with defaults (`""` or `[]`) |
| Unknown provider string | `ValueError` raised — caught by caller, LLM section skipped |
| All error cases | Pipeline never crashes. Deterministic output always produced. |

---

## 10. Adding a New Provider

To add, say, **OpenAI GPT** or **Groq** or **Together**:

1. Add an entry to `PROVIDERS` in `llm_investigator.py`:

```python
PROVIDERS["openai"] = {
    "env_key": "OPENAI_API_KEY",
    "default_model": "gpt-4o",
    "supports_vision": True,
    "label": "OpenAI",
    "base_url": "https://api.openai.com/v1",
}
```

2. Add a branch in `_call_llm()` — or if it uses the OpenAI-compatible
   API, it's already handled by `_call_openai_compat()` as long as the
   provider has `"base_url"` in its config:

```python
if provider in ("deepseek", "openai"):
    return _call_openai_compat(
        api_key=api_key,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        base_url=config["base_url"],
        model=resolved_model,
        max_tokens=max_tokens,
    )
```

3. If the new provider doesn't support JSON mode, add a flag to the
   config and adjust the prompt:

```python
PROVIDERS["legacy-model"] = {
    ...
    "supports_json_mode": False,
}
```

That's it. No changes to the pipeline, report, or prompt templates.

---

## Appendix: Full Module Template

```python
"""
llm_investigator.py — Add LLM-assisted commentary to any data pipeline.

Architecture:
- Deterministic pipeline computes all metrics and verdicts.
- This module receives pre-computed results and returns narrative commentary.
- The LLM never calculates metrics, never overrides the deterministic verdict.
"""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

from prompts.llm_prompts import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)

# ── Provider registry ──────────────────────────────────────────────

PROVIDERS: Dict[str, Dict[str, Any]] = {
    "claude": {
        "env_key": "ANTHROPIC_API_KEY",
        "default_model": "claude-sonnet-4-20250514",
        "supports_vision": True,
        "label": "Claude",
    },
    "deepseek": {
        "env_key": "DEEPSEEK_API_KEY",
        "default_model": "deepseek-chat",
        "supports_vision": False,
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com",
    },
}

DEFAULT_PROVIDER = "claude"
MAX_TOKENS = 4096

# ── Chart encoding ─────────────────────────────────────────────────

def _encode_chart(chart_path: Optional[str]) -> Optional[str]:
    if not chart_path:
        return None
    path = Path(chart_path)
    if not path.is_file():
        logger.warning("Chart not found: %s", chart_path)
        return None
    try:
        import base64
        data = path.read_bytes()
        encoded = base64.b64encode(data).decode("utf-8")
        return f"data:image/png;base64,{encoded}"
    except Exception as exc:
        logger.warning("Chart encoding failed: %s", exc)
        return None

# ── API key ────────────────────────────────────────────────────────

def _resolve_api_key(provider: str = DEFAULT_PROVIDER,
                     api_key: Optional[str] = None) -> Optional[str]:
    if api_key:
        return api_key
    config = PROVIDERS.get(provider)
    if not config:
        logger.error("Unknown provider: %s", provider)
        return None
    key = os.environ.get(config["env_key"])
    if not key:
        logger.info("%s not set — LLM disabled", config["env_key"])
    return key

# ── Provider callers ───────────────────────────────────────────────

def _call_claude(api_key, system, user, chart_uri=None, model="claude-sonnet-4-20250514",
                 max_tokens=MAX_TOKENS) -> Optional[Dict]:
    try:
        from anthropic import Anthropic
        client = Anthropic(api_key=api_key)
        content = []
        if chart_uri:
            content.append({"type": "image", "source": {
                "type": "base64", "media_type": "image/png",
                "data": chart_uri.split(",")[-1],
            }})
        content.append({"type": "text", "text": user})
        response = client.messages.create(
            model=model, system=system,
            messages=[{"role": "user", "content": content}],
            max_tokens=max_tokens,
        )
        text = "".join(
            block.text for block in response.content
            if hasattr(block, "text")
        )
        return _parse_response(text, model)
    except ImportError:
        logger.error("pip install anthropic>=0.49.0")
        return None
    except Exception as exc:
        logger.error("Claude API error: %s", exc)
        return None

def _call_openai_compat(api_key, system, user, base_url, model="deepseek-chat",
                        max_tokens=MAX_TOKENS) -> Optional[Dict]:
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )
        text = response.choices[0].message.content or ""
        return _parse_response(text, model)
    except ImportError:
        logger.error("pip install openai>=1.0.0")
        return None
    except Exception as exc:
        logger.error("OpenAI-compat API error: %s", exc)
        return None

def _call_llm(provider, api_key, system, user, chart_uri=None,
              model=None, max_tokens=MAX_TOKENS) -> Optional[Dict]:
    config = PROVIDERS.get(provider)
    if not config:
        return None
    model = model or config["default_model"]

    if provider == "claude":
        return _call_claude(api_key, system, user, chart_uri, model, max_tokens)

    if "base_url" in config:
        return _call_openai_compat(api_key, system, user, config["base_url"],
                                    model, max_tokens)

    logger.error("No handler for provider: %s", provider)
    return None

# ── Response parsing ──────────────────────────────────────────────

def _parse_response(text: str, model_used: str) -> Optional[Dict[str, Any]]:
    if not text or not text.strip():
        return None

    cleaned = text.strip()
    if cleaned.startswith("```"):
        start = cleaned.find("\n")
        end = cleaned.rfind("```")
        if start != -1 and end != -1:
            cleaned = cleaned[start:end].strip()

    try:
        result = json.loads(cleaned)
        if not isinstance(result, dict):
            raise ValueError
    except (json.JSONDecodeError, ValueError):
        result = {
            "commentary": text,
            "warnings": ["Could not parse LLM response as structured JSON"],
        }

    for key in ("commentary", "source_assessment", "domain_context",
                 "context_synthesis", "verdict_reflection"):
        result.setdefault(key, "")
    result.setdefault("key_observations", [])
    result.setdefault("warnings", [])
    result["model_used"] = model_used
    return result

# ── Public API ─────────────────────────────────────────────────────

def llm_investigate(
    # ... your domain-specific parameters ...
    chart_path: Optional[str] = None,
    provider: str = DEFAULT_PROVIDER,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Run LLM investigation. Returns structured commentary or None."""

    key = _resolve_api_key(provider, api_key)
    if not key:
        return None

    system = SYSTEM_PROMPT
    user = build_user_prompt(...)   # your domain-specific prompt builder

    config = PROVIDERS.get(provider, {})
    chart_uri = _encode_chart(chart_path) if config.get("supports_vision") else None

    return _call_llm(provider, key, system, user, chart_uri, model)
```
