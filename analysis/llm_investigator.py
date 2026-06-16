"""
Phase 4 — LLM-Assisted Investigation Module.

Orchestrates an LLM review of pre-computed investigation data.
The LLM receives metrics, deviations, currency intelligence, web research,
and an optional chart image — all pre-computed — and produces structured
narrative commentary.

Supports multiple providers: ``claude`` (Anthropic) and ``deepseek`` (DeepSeek).

The deterministic verdict engine in ``verdict_engine.py`` remains the
primary verdict. This module is supplementary: it adds human-readable
interpretation without overriding rule-based results.

Usage:
    from analysis.llm_investigator import llm_investigate

    commentary = llm_investigate(
        pair="USD/INR",
        provider="claude",     # or "deepseek"
        ...
    )
    if commentary:
        print(commentary["commentary"])
"""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

from prompts.llm_prompts import (
    SYSTEM_PROMPT,
    TAIL_SYSTEM_PROMPT,
    build_investigation_prompt,
    build_tail_investigation_prompt,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Provider registry
# ---------------------------------------------------------------------------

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


def _get_provider_config(provider: str) -> Dict[str, Any]:
    """Look up a provider's configuration.

    Raises ``ValueError`` for unknown providers.
    """
    if provider not in PROVIDERS:
        known = ", ".join(sorted(PROVIDERS))
        raise ValueError(
            f"Unknown LLM provider '{provider}'. Known: {known}"
        )
    return PROVIDERS[provider]


# ---------------------------------------------------------------------------
# Chart encoding  (only used by providers that support vision)
# ---------------------------------------------------------------------------

def _encode_chart(chart_path: Optional[str]) -> Optional[str]:
    """Base64-encode a chart image for vision input.

    Parameters
    ----------
    chart_path : str or None
        Absolute or relative path to the chart PNG file.

    Returns
    -------
    str or None
        Base64-encoded data URI (``data:image/png;base64,...``) or None
        if the file doesn't exist or can't be read.
    """
    if not chart_path:
        return None

    path = Path(chart_path)
    if not path.is_file():
        logger.warning("Chart file not found for LLM vision input: %s", chart_path)
        return None

    try:
        import base64
        data = path.read_bytes()
        encoded = base64.b64encode(data).decode("utf-8")
        logger.info("Encoded chart image (%d bytes) for LLM vision input", len(data))
        return f"data:image/png;base64,{encoded}"
    except Exception as exc:
        logger.warning("Failed to encode chart for LLM vision input: %s", exc)
        return None


# ---------------------------------------------------------------------------
# API key resolution
# ---------------------------------------------------------------------------

def _resolve_api_key(provider: str = DEFAULT_PROVIDER,
                     api_key: Optional[str] = None) -> Optional[str]:
    """Resolve the API key from parameter or environment variable.

    Checks, in order:
    1. ``api_key`` parameter
    2. ``<PROVIDER>_API_KEY`` environment variable (e.g. ``ANTHROPIC_API_KEY``
       for Claude, ``DEEPSEEK_API_KEY`` for DeepSeek)

    Parameters
    ----------
    provider : str
        Provider name (``"claude"`` or ``"deepseek"``).
    api_key : str or None
        Optional explicit key.

    Returns
    -------
    str or None
    """
    if api_key:
        return api_key

    config = _get_provider_config(provider)
    env_var = config["env_key"]
    key = os.environ.get(env_var)

    if not key:
        logger.info(
            "%s not set — %s LLM investigation disabled",
            env_var, config["label"],
        )
    return key


# ---------------------------------------------------------------------------
# Provider-specific callers
# ---------------------------------------------------------------------------

def _call_claude(
    api_key: str,
    system_prompt: str,
    user_prompt: str,
    chart_data_uri: Optional[str] = None,
    model: str = "claude-sonnet-4-20250514",
    max_tokens: int = MAX_TOKENS,
) -> Optional[Dict[str, Any]]:
    """Call the Anthropic Claude API.

    Parameters
    ----------
    api_key : str
        Valid Anthropic API key.
    system_prompt : str
        System-level instructions for the LLM.
    user_prompt : str
        User message content (markdown-formatted data).
    chart_data_uri : str or None
        Optional base64 data URI for chart image (vision input).
    model : str
        Claude model ID.
    max_tokens : int
        Maximum output tokens.

    Returns
    -------
    dict or None
        Parsed JSON response from the LLM, or None on failure.
    """
    try:
        from anthropic import Anthropic
    except ImportError:
        logger.error("anthropic package not installed. Run: pip install anthropic>=0.49.0")
        return None

    try:
        client = Anthropic(api_key=api_key)

        # Build content blocks
        content = []

        if chart_data_uri:
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": chart_data_uri.split(",")[-1] if "," in chart_data_uri else chart_data_uri,
                }
            })

        content.append({
            "type": "text",
            "text": user_prompt,
        })

        logger.info("Calling Claude API (model=%s, max_tokens=%d, vision=%s)",
                     model, max_tokens, bool(chart_data_uri))

        response = client.messages.create(
            model=model,
            system=system_prompt,
            messages=[{"role": "user", "content": content}],
            max_tokens=max_tokens,
        )

        # Extract text from response
        response_text = ""
        for block in response.content:
            if hasattr(block, "text"):
                response_text += block.text
            elif isinstance(block, dict) and block.get("type") == "text":
                response_text += block.get("text", "")

        logger.info("Claude API responded (%d chars, stop_reason=%s)",
                     len(response_text), getattr(response, "stop_reason", "unknown"))

        return _parse_response(response_text, model)

    except Exception as exc:
        logger.error("Claude API call failed: %s", exc)
        return None


def _call_openai_compat(
    api_key: str,
    system_prompt: str,
    user_prompt: str,
    base_url: str,
    model: str = "deepseek-chat",
    max_tokens: int = MAX_TOKENS,
) -> Optional[Dict[str, Any]]:
    """Call an OpenAI-compatible API (DeepSeek, etc.).

    Parameters
    ----------
    api_key : str
        Valid API key for the provider.
    system_prompt : str
        System-level instructions for the LLM.
    user_prompt : str
        User message content (markdown-formatted data).
    base_url : str
        API base URL (e.g. ``https://api.deepseek.com``).
    model : str
        Model ID.
    max_tokens : int
        Maximum output tokens.

    Returns
    -------
    dict or None
        Parsed JSON response from the LLM, or None on failure.
    """
    try:
        from openai import OpenAI
    except ImportError:
        logger.error("openai package not installed. Run: pip install openai>=1.0.0")
        return None

    try:
        client = OpenAI(api_key=api_key, base_url=base_url)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        logger.info("Calling OpenAI-compatible API (base_url=%s, model=%s, max_tokens=%d)",
                     base_url, model, max_tokens)

        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )

        response_text = response.choices[0].message.content or ""

        logger.info("OpenAI-compatible API responded (%d chars, finish_reason=%s)",
                     len(response_text), response.choices[0].finish_reason)

        return _parse_response(response_text, model)

    except Exception as exc:
        logger.error("OpenAI-compatible API call failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def _call_llm(
    provider: str,
    api_key: str,
    system_prompt: str,
    user_prompt: str,
    chart_data_uri: Optional[str] = None,
    model: Optional[str] = None,
    max_tokens: int = MAX_TOKENS,
) -> Optional[Dict[str, Any]]:
    """Dispatch an LLM API call to the appropriate provider.

    Parameters
    ----------
    provider : str
        ``"claude"`` or ``"deepseek"``.
    api_key : str
        API key for the provider.
    system_prompt : str
        System-level instructions for the LLM.
    user_prompt : str
        User message content.
    chart_data_uri : str or None
        Base64 data URI for vision input (only used by Claude).
    model : str or None
        Model override. Defaults to the provider's default model.
    max_tokens : int
        Maximum output tokens.

    Returns
    -------
    dict or None
        Parsed JSON response, or None on failure.
    """
    config = _get_provider_config(provider)
    resolved_model = model or config["default_model"]

    if provider == "claude":
        return _call_claude(
            api_key=api_key,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            chart_data_uri=chart_data_uri,
            model=resolved_model,
            max_tokens=max_tokens,
        )

    if provider == "deepseek":
        # DeepSeek doesn't support vision — always pass a text-only prompt
        return _call_openai_compat(
            api_key=api_key,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            base_url=config["base_url"],
            model=resolved_model,
            max_tokens=max_tokens,
        )

    # Should not be reached — _get_provider_config validates above
    logger.error("Unhandled provider: %s", provider)
    return None


# ---------------------------------------------------------------------------
# Response parsing
# ---------------------------------------------------------------------------

def _parse_response(text: str, model_used: str) -> Optional[Dict[str, Any]]:
    """Parse structured JSON from the LLM text response.

    Tries to extract a JSON object from the response text.  Falls back
    to wrapping the full response as a commentary-only dict if JSON
    parsing fails.

    Parameters
    ----------
    text : str
        Raw LLM response text.
    model_used : str
        Model identifier (stored in output for traceability).

    Returns
    -------
    dict or None
        Structured commentary dict, or None if response was empty.
    """
    if not text or not text.strip():
        logger.warning("LLM returned empty response")
        return None

    cleaned = text.strip()

    # Strip ```json ... ``` fences if present
    if cleaned.startswith("```"):
        start = cleaned.find("\n")
        end = cleaned.rfind("```")
        if start != -1 and end != -1:
            cleaned = cleaned[start:end].strip()
        elif start != -1:
            cleaned = cleaned[start:].strip()
        else:
            cleaned = cleaned.replace("```", "").strip()

    # Try JSON parse
    try:
        result = json.loads(cleaned)
        if not isinstance(result, dict):
            raise ValueError("JSON response is not a dict")
    except (json.JSONDecodeError, ValueError):
        logger.warning("LLM response was not valid JSON — wrapping as plain commentary")
        result = {
            "commentary": text,
            "source_assessment": "",
            "currency_context": "",
            "market_context": "",
            "verdict_reflection": "",
            "key_observations": [],
            "warnings": ["LLM response could not be parsed as structured JSON"],
        }

    # Ensure all expected keys exist
    defaults = {
        "commentary": "",
        "source_assessment": "",
        "currency_context": "",
        "market_context": "",
        "verdict_reflection": "",
        "key_observations": [],
        "warnings": [],
    }
    for key, default in defaults.items():
        if key not in result:
            result[key] = default

    result["model_used"] = model_used
    return result


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def llm_investigate(
    pair: str,
    period_days: int,
    start_date: str,
    cobdate: str,
    frank_report: Dict[str, Any],
    yahoo_report: Dict[str, Any],
    frank_metrics: Dict[str, Any],
    yahoo_metrics: Dict[str, Any],
    comparison: Dict[str, Any],
    intelligence: Any,
    verdict: Dict[str, Any],
    chart_path: Optional[str] = None,
    provider: str = DEFAULT_PROVIDER,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Run an LLM-assisted investigation on pre-computed staleness data.

    All metric values must be pre-computed by the existing analysis
    pipeline. The LLM interprets the results — it does not calculate
    or recalculate any metric.

    Parameters
    ----------
    pair : str
        Currency pair, e.g. ``"USD/INR"``.
    period_days : int
        Analysis window length in business days.
    start_date : str
        Window start date (``yyyy-mm-dd``).
    cobdate : str
        Close-of-business date (``yyyy-mm-dd``).
    frank_report : dict
        Frankfurter data coverage report from ``main.source_report()``.
    yahoo_report : dict
        Yahoo data coverage report from ``main.source_report()``.
    frank_metrics : dict
        Frankfurter staleness metrics from ``staleness.calculate_staleness()``.
    yahoo_metrics : dict
        Yahoo staleness metrics from ``staleness.calculate_staleness()``.
    comparison : dict
        Reported-vs-source comparison from ``comparison.compare_metrics()``.
    intelligence : CurrencyIntelligence
        Currency intelligence dataclass from ``currency_research.research_currency()``.
    verdict : dict
        Deterministic verdict from ``verdict_engine.evaluate_verdict()``.
    chart_path : str or None
        Path to the combined chart PNG (for optional vision input).
    provider : str
        LLM provider. ``"claude"`` (default) or ``"deepseek"``.
    api_key : str or None
        API key. Falls back to ``<PROVIDER>_API_KEY`` env var
        (``ANTHROPIC_API_KEY`` or ``DEEPSEEK_API_KEY``).
    model : str or None
        Model override. Defaults to the provider's default model.

    Returns
    -------
    dict or None
        Structured commentary with keys:
        - ``commentary`` — full narrative (2-4 paragraphs)
        - ``source_assessment`` — source agreement/disagreement commentary
        - ``currency_context`` — regime + controls context
        - ``market_context`` — web research synthesis
        - ``verdict_reflection`` — alignment with deterministic verdict
        - ``key_observations`` — list of 3-5 bullet-point observations
        - ``warnings`` — data quality cautions (empty list if none)
        - ``model_used`` — the model that generated the response

        Returns ``None`` if the LLM is unavailable (no API key, API error,
        missing dependency, unknown provider).
    """
    # Resolve API key
    key = _resolve_api_key(provider, api_key)
    if not key:
        return None

    # Build prompts
    system_prompt = SYSTEM_PROMPT
    user_prompt = build_investigation_prompt(
        pair, period_days, start_date, cobdate,
        frank_report, yahoo_report,
        frank_metrics, yahoo_metrics,
        comparison, intelligence, verdict,
    )

    # Encode chart for vision input (only if provider supports it)
    config = _get_provider_config(provider)
    chart_data_uri = _encode_chart(chart_path) if config["supports_vision"] else None

    # Call LLM
    result = _call_llm(
        provider=provider,
        api_key=key,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        chart_data_uri=chart_data_uri,
        model=model,
    )

    return result


# ---------------------------------------------------------------------------
# Phase 5 — Tail Exception LLM Investigation
# ---------------------------------------------------------------------------


def tail_llm_investigate(
    pair: str,
    period_days: int,
    start_date: str,
    cobdate: str,
    frank_report: Dict[str, Any],
    yahoo_report: Dict[str, Any],
    frank_tail_metrics: Dict[str, Any],
    yahoo_tail_metrics: Dict[str, Any],
    intelligence: Any,
    staleness_verdict: Dict[str, Any],
    chart_path: Optional[str] = None,
    provider: str = DEFAULT_PROVIDER,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    tail_comparison: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Run an LLM-assisted investigation on tail exception data.

    All metric values must be pre-computed by the tailness analysis module.
    The LLM interprets the results — it does not calculate or recalculate
    any metric.

    Parameters
    ----------
    pair : str
        Currency pair, e.g. ``"USD/INR"``.
    period_days : int
        Analysis window length in business days.
    start_date : str
        Window start date (``yyyy-mm-dd``).
    cobdate : str
        Close-of-business date (``yyyy-mm-dd``).
    frank_report : dict
        Frankfurter data coverage report from ``main.source_report()``.
    yahoo_report : dict
        Yahoo data coverage report from ``main.source_report()``.
    frank_tail_metrics : dict
        Frankfurter tail metrics from ``tailness.calculate_tailness()``.
    yahoo_tail_metrics : dict
        Yahoo tail metrics from ``tailness.calculate_tailness()``.
    intelligence : CurrencyIntelligence
        Currency intelligence dataclass from ``currency_research.research_currency()``.
    staleness_verdict : dict
        Deterministic staleness verdict from ``verdict_engine.evaluate_verdict()``.
    chart_path : str or None
        Path to the tail analysis chart PNG (for optional vision input).
    provider : str
        LLM provider. ``"claude"`` (default) or ``"deepseek"``.
    api_key : str or None
        API key. Falls back to ``<PROVIDER>_API_KEY`` env var.
    model : str or None
        Model override. Defaults to the provider's default model.

    Returns
    -------
    dict or None
        Structured commentary with the same schema as ``llm_investigate()``
        but focused on tail exception analysis. Returns ``None`` if the LLM
        is unavailable.
    """
    # Resolve API key
    key = _resolve_api_key(provider, api_key)
    if not key:
        return None

    # Build prompts
    system_prompt = TAIL_SYSTEM_PROMPT
    user_prompt = build_tail_investigation_prompt(
        pair, period_days, start_date, cobdate,
        frank_report, yahoo_report,
        frank_tail_metrics, yahoo_tail_metrics,
        intelligence, staleness_verdict,
        tail_comparison=tail_comparison,
    )

    # Encode chart for vision input (only if provider supports it)
    config = _get_provider_config(provider)
    chart_data_uri = _encode_chart(chart_path) if config["supports_vision"] else None

    # Call LLM
    result = _call_llm(
        provider=provider,
        api_key=key,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        chart_data_uri=chart_data_uri,
        model=model,
    )

    return result


# ---------------------------------------------------------------------------
# Simple CLI test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    for prov in PROVIDERS:
        key = _resolve_api_key(prov)
        if key:
            print(f"{PROVIDERS[prov]['label']}: API key is set")
        else:
            print(f"{PROVIDERS[prov]['label']}: no API key found — will be disabled")

    print("Module imports OK. Known providers:", ", ".join(sorted(PROVIDERS)))
