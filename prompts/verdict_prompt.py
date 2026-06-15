"""
Phase 2 placeholder — now re-exports from the Phase 4 LLM prompt templates module.

Maintained for backward compatibility. New code should import directly from
``prompts.llm_prompts``.

Usage (legacy):
    from prompts.verdict_prompt import SYSTEM_PROMPT, build_investigation_prompt
"""

from prompts.llm_prompts import SYSTEM_PROMPT, build_investigation_prompt

__all__ = ["SYSTEM_PROMPT", "build_investigation_prompt"]
