"""
LLM prompt templates for Phase 4 — LLM-Assisted Investigation.

These templates are used by analysis/llm_investigator.py to construct
the system and user prompts sent to the configured LLM provider.
They contain NO business logic and NO metric calculations — only
prompt text and a builder function that formats pre-computed data.

Usage:
    from prompts.llm_prompts import SYSTEM_PROMPT, build_investigation_prompt
"""

SYSTEM_PROMPT = """You are an FX market analyst investigating a reported FX spot staleness exception.

Your role is to INTERPRET the data below — never calculate or recalculate metrics.
All metrics have been independently computed by the investigation system.

Focus on:

1. **Source agreement** — Does the Frankfurter and Yahoo data support the reported staleness?
   Are the deviations small enough to be noise, or do they indicate a genuine discrepancy?

2. **Currency characteristics** — Does the currency's regime, liquidity, and market structure
   make prolonged stable periods expected or unusual? A pegged currency naturally produces
   long stable streaks; a free-floating major pair should not.

3. **Market context** — Do web research findings (central bank actions, market events,
   holidays, trading restrictions) provide context for the reported staleness period?

4. **Data quality** — Could missing records, data gaps, or source coverage differences
   affect the analysis?

Be specific. Reference exact numbers from the data provided. Acknowledge uncertainty
when evidence is mixed. Do not insert opinions unsupported by the data provided.

Output your analysis as structured JSON with these fields:
- commentary: str — Full narrative commentary (2-4 paragraphs)
- source_assessment: str — Assessment of source agreement/disagreement
- currency_context: str — Regime + controls context commentary
- market_context: str — Web research + events synthesis (or "No market context available.")
- verdict_reflection: str — Whether the deterministic verdict aligns with your reading of the evidence
- key_observations: list[str] — 3-5 bullet-point observations
- warnings: list[str] — Data quality caveats or concerns (empty list if none)"""


def build_investigation_prompt(
    pair,
    period_days,
    start_date,
    cobdate,
    frank_report,
    yahoo_report,
    frank_metrics,
    yahoo_metrics,
    comparison,
    intelligence,
    verdict,
):
    """Build the user prompt from pre-computed investigation data.

    All metric values are passed in as pre-computed numbers — the LLM
    must never calculate or recalculate any of them.

    Parameters
    ----------
    pair : str — e.g. "USD/INR"
    period_days : int — analysis window in days
    start_date : str — window start (yyyy-mm-dd)
    cobdate : str — close-of-business date (yyyy-mm-dd)
    frank_report : dict — Frankfurter data coverage report
    yahoo_report : dict — Yahoo data coverage report
    frank_metrics : dict — Frankfurter staleness metrics
    yahoo_metrics : dict — Yahoo staleness metrics
    comparison : dict — reported vs source comparison + deviations
    intelligence : CurrencyIntelligence — currency research dataclass
    verdict : dict — deterministic verdict result

    Returns
    -------
    str — formatted user prompt for the LLM
    """
    lines = []

    # Header
    lines.append("# FX Spot Staleness Investigation — Data for LLM Review")
    lines.append("")
    lines.append(f"- **Currency Pair:** {pair}")
    lines.append(f"- **Analysis Period:** {period_days} days")
    lines.append(f"- **Requested Window:** {start_date} → {cobdate}")
    lines.append(f"- **COB Date:** {cobdate}")
    lines.append("")

    # Data Coverage
    lines.append("## Data Coverage")
    lines.append("")
    lines.append("| Source | Requested Start | Actual Start | Actual End | Expected Days | Records | Missing |")
    lines.append("|--------|-----------------|--------------|------------|--------------|---------|---------|")

    for r in [frank_report, yahoo_report]:
        lines.append(
            f"| {r['label']} | {start_date} | {r['data_start']} | "
            f"{r['data_end']} | {r['expected_days']} | {r['actual_days']} | "
            f"{r['missing_days']} |"
        )
    lines.append("")

    # Reported Metrics
    lines.append("## Reported Metrics (from user)")
    lines.append("")
    lines.append("| Metric | Days |")
    lines.append("|--------|-----:|")
    r = comparison["reported"]
    lines.append(f"| Total Stale Days | {r['stale_days']} |")
    lines.append(f"| Longest Stale Streak | {r['longest_days']} |")
    lines.append(f"| Current Stale Streak | {r['current_days']} |")
    lines.append("")

    # Source Metrics
    lines.append("## Source Staleness Metrics (independently computed)")
    lines.append("")
    lines.append("| Metric | Frankfurter | Yahoo |")
    lines.append("|--------|------------:|------:|")
    for row in [
        ("Total Days", frank_metrics["total_days"], yahoo_metrics["total_days"]),
        ("Stale Days", frank_metrics["stale_days"], yahoo_metrics["stale_days"]),
        ("Staleness %", f"{frank_metrics['staleness_pct']}%", f"{yahoo_metrics['staleness_pct']}%"),
        ("Longest Streak (days)", frank_metrics["longest_streak_days"], yahoo_metrics["longest_streak_days"]),
        ("Current Streak (days)", frank_metrics["current_streak_days"], yahoo_metrics["current_streak_days"]),
    ]:
        lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
    lines.append("")

    # Deviations
    lines.append("## Deviations (|Reported − Source|)")
    lines.append("")
    d = comparison["deviations"]
    lines.append(f"- **Stale Days:** Frankfurter {d['staleness_diff_frankfurter_days']}d | Yahoo {d['staleness_diff_yahoo_days']}d")
    lines.append(f"- **Longest Streak:** Frankfurter {d['longest_diff_frankfurter_days']}d | Yahoo {d['longest_diff_yahoo_days']}d")
    lines.append(f"- **Current Streak:** Frankfurter {d['current_diff_frankfurter_days']}d | Yahoo {d['current_diff_yahoo_days']}d")
    lines.append("")

    # Currency Intelligence
    lines.append("## Currency Intelligence")
    lines.append("")
    lines.append(f"- **Regime:** {intelligence.regime}")
    lines.append(f"- **Liquidity:** {intelligence.liquidity}")
    lines.append(f"- **Capital Controls:** {intelligence.capital_controls}")
    lines.append(f"- **Central Bank Intervention:** {intelligence.central_bank_intervention}")
    lines.append(f"- **Holiday Risk:** {intelligence.holiday_risk}")
    lines.append(f"- **Notes:** {intelligence.notes}")
    lines.append("")

    # Web Research
    lines.append("## Web Research Findings")
    lines.append("")
    has_web = False
    if intelligence.web_regime:
        lines.append(f"- **Regime (web):** {intelligence.web_regime}")
        has_web = True
    if intelligence.web_capital_controls:
        lines.append(f"- **Capital Controls (web):** {intelligence.web_capital_controls}")
        has_web = True
    if intelligence.web_cb_intervention:
        lines.append(f"- **CB Intervention (web):** {intelligence.web_cb_intervention}")
        has_web = True
    if intelligence.web_holiday_risk:
        lines.append(f"- **Holiday Risk (web):** {intelligence.web_holiday_risk}")
        has_web = True
    if intelligence.web_events:
        lines.append(f"- **Recent Market Events:**")
        for i, ev in enumerate(intelligence.web_events, 1):
            lines.append(f"  {i}. {ev}")
        has_web = True
    if intelligence.search_errors:
        lines.append(f"- **Search Diagnostics:**")
        for err in intelligence.search_errors:
            lines.append(f"  - {err}")
    if not has_web:
        lines.append("No web research results available.")
    lines.append("")

    # Deterministic Verdict
    lines.append("## Deterministic Verdict (for reference)")
    lines.append("")
    lines.append(f"- **Verdict:** {verdict['verdict']}")
    lines.append(f"- **Confidence:** {verdict['confidence']}")
    lines.append(f"- **Evidence Score:** {verdict['score']}")
    lines.append(f"- **Reasoning:** {verdict['reason']}")
    lines.append("")

    # Instruction
    lines.append("## Instructions")
    lines.append("")
    lines.append("Review the data above and produce structured JSON analysis with these fields:")
    lines.append("- `commentary`: Full narrative commentary (2-4 paragraphs)")
    lines.append("- `source_assessment`: Assessment of source agreement/disagreement")
    lines.append("- `currency_context`: Regime + controls context commentary")
    lines.append("- `market_context`: Web research + events synthesis")
    lines.append("- `verdict_reflection`: Whether the deterministic verdict aligns with your reading")
    lines.append("- `key_observations`: 3-5 bullet-point observations (list of strings)")
    lines.append("- `warnings`: Data quality caveats (list of strings, empty if none)")
    lines.append("")
    lines.append("IMPORTANT: Do NOT recalculate any metrics. Interpret what is provided.")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Phase 5 — Tail Exception Prompts
# ---------------------------------------------------------------------------

TAIL_SYSTEM_PROMPT = """You are an FX market analyst investigating whether the COB (close-of-business) day price movement is a statistical outlier — a "tail exception."

Your role is to INTERPRET the data below — never calculate or recalculate metrics. All metrics have been independently computed.

Focus on:

1. **Source agreement** — Do Frankfurter and Yahoo data agree on the direction and magnitude of the COB shock? Are P1/P99 thresholds consistent between sources?

2. **Tail exception context** — The rule is: COB_shock < P1 (unusually quiet) or COB_shock > P99 (unusually volatile). Does the COB day's behavior genuinely appear anomalous, or is it within normal variation?

3. **Currency characteristics** — Would this currency pair naturally exhibit extreme shocks? A pegged currency should not jump; a volatile exotic pair could. Is a quiet day unusual for a major pair?

4. **Market context** — Do web research findings explain the COB day movement? Major news, central bank decisions, data releases?

5. **Staleness connection** — Does the tail exception correlate with the staleness investigation? A quiet COB day + high staleness may indicate data issues. A volatile COB day + low staleness is consistent.

Be specific. Reference exact numbers from the data provided. Acknowledge uncertainty when evidence is mixed.

Output your analysis as structured JSON with these fields:
- commentary: str — Full narrative commentary (2-4 paragraphs)
- source_assessment: str — Assessment of source agreement/disagreement on shock values
- currency_context: str — Regime + controls context for the shock
- market_context: str — Web research + events synthesis (or "No market context available.")
- verdict_reflection: str — Whether the tail exception aligns with the staleness verdict
- key_observations: list[str] — 3-5 bullet-point observations
- warnings: list[str] — Data quality caveats or concerns (empty list if none)"""


def build_tail_investigation_prompt(
    pair,
    period_days,
    start_date,
    cobdate,
    frank_report,
    yahoo_report,
    frank_tail_metrics,
    yahoo_tail_metrics,
    intelligence,
    staleness_verdict,
    tail_comparison=None,
):
    """Build the user prompt for tail exception LLM review.

    All metric values are pre-computed — the LLM must never calculate
    or recalculate any of them.
    """
    lines = []

    # Header
    lines.append("# FX Spot Tail Exception Analysis — Data for LLM Review")
    lines.append("")
    lines.append(f"- **Currency Pair:** {pair}")
    lines.append(f"- **Analysis Period:** {period_days} days")
    lines.append(f"- **Requested Window:** {start_date} → {cobdate}")
    lines.append(f"- **COB Date:** {cobdate}")
    lines.append("")

    # Data Coverage
    lines.append("## Data Coverage")
    lines.append("")
    lines.append("| Source | Requested Start | Actual Start | Actual End | Expected Days | Records | Missing |")
    lines.append("|--------|-----------------|--------------|------------|--------------|---------|---------|")
    for r in [frank_report, yahoo_report]:
        lines.append(
            f"| {r['label']} | {start_date} | {r['data_start']} | "
            f"{r['data_end']} | {r['expected_days']} | {r['actual_days']} | "
            f"{r['missing_days']} |"
        )
    lines.append("")

    # Tail Exception Metrics
    lines.append("## Shock Distribution Metrics (independently computed)")
    lines.append("")
    lines.append("| Metric | Frankfurter | Yahoo |")
    lines.append("|--------|------------:|------:|")
    rows = [
        ("Shock Days (n)", frank_tail_metrics["total_shock_days"], yahoo_tail_metrics["total_shock_days"]),
        ("Mean Shock", f"{frank_tail_metrics['mean_shock']:.6f}", f"{yahoo_tail_metrics['mean_shock']:.6f}"),
        ("Median Shock", f"{frank_tail_metrics['median_shock']:.6f}", f"{yahoo_tail_metrics['median_shock']:.6f}"),
        ("Std Dev Shock", f"{frank_tail_metrics['std_shock']:.6f}", f"{yahoo_tail_metrics['std_shock']:.6f}"),
        ("Min Shock", f"{frank_tail_metrics['min_shock']:.6f}", f"{yahoo_tail_metrics['min_shock']:.6f}"),
        ("Max Shock", f"{frank_tail_metrics['max_shock']:.6f}", f"{yahoo_tail_metrics['max_shock']:.6f}"),
        ("P1 Threshold", f"{frank_tail_metrics['p1_threshold']:.6f}", f"{yahoo_tail_metrics['p1_threshold']:.6f}"),
        ("P99 Threshold", f"{frank_tail_metrics['p99_threshold']:.6f}", f"{yahoo_tail_metrics['p99_threshold']:.6f}"),
    ]
    for row in rows:
        lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
    lines.append("")

    # COB Day Analysis
    lines.append("## COB Day Shock Analysis")
    lines.append("")
    lines.append("| Metric | Frankfurter | Yahoo |")
    lines.append("|--------|------------:|------:|")
    lines.append(
        f"| COB Shock Value | {frank_tail_metrics['cob_shock']:.6f} | "
        f"{yahoo_tail_metrics['cob_shock']:.6f} |"
    )
    lines.append(
        f"| COB Percentile | {frank_tail_metrics['cob_percentile']}th | "
        f"{yahoo_tail_metrics['cob_percentile']}th |"
    )
    lines.append(
        f"| COB Z-Score | {frank_tail_metrics['cob_zscore']} | "
        f"{yahoo_tail_metrics['cob_zscore']} |"
    )
    lines.append(
        f"| Tail Event? | {'YES' if frank_tail_metrics['is_tail_event'] else 'NO'} | "
        f"{'YES' if yahoo_tail_metrics['is_tail_event'] else 'NO'} |"
    )
    lines.append(
        f"| Tail Type | {frank_tail_metrics['tail_type']} | "
        f"{yahoo_tail_metrics['tail_type']} |"
    )
    lines.append(
        f"| COB Date Found? | {frank_tail_metrics['cob_date_found']} | "
        f"{yahoo_tail_metrics['cob_date_found']} |"
    )
    lines.append("")

    # Source agreement
    both_tail = (
        frank_tail_metrics["is_tail_event"]
        and yahoo_tail_metrics["is_tail_event"]
    )
    lines.append("## Source Agreement")
    lines.append("")
    if both_tail:
        both_type = frank_tail_metrics["tail_type"]
        lines.append(
            f"Both sources detect a tail exception (both {both_type}). "
            "This strengthens the tail signal."
        )
    elif frank_tail_metrics["is_tail_event"] or yahoo_tail_metrics["is_tail_event"]:
        lines.append(
            "Only one source detects a tail exception. "
            "The other source does not confirm, reducing confidence."
        )
    else:
        lines.append(
            "Neither source detects a tail exception. "
            "The COB day movement is within normal bounds."
        )
    lines.append(
        f"- Shock difference (|Frankfurter − Yahoo|): "
        f"{abs(frank_tail_metrics['cob_shock'] - yahoo_tail_metrics['cob_shock']):.6f}"
    )
    lines.append("")

    # Reported Tail Parameters + Comparison (Phase 5)
    if tail_comparison is not None:
        lines.append("## Reported Tail Parameters")
        lines.append("")
        r = tail_comparison["reported"]
        lines.append(f"- **Daily Move (COB shock):** {r['daily_move']:.6f}")
        lines.append(f"- **Upper Tail (P99 threshold):** {r['upper_tail']:.6f}")
        lines.append(f"- **Lower Tail (P1 threshold):** {r['lower_tail']:.6f}")
        lines.append("")

        lines.append("## Tail Comparison — Reported vs Sources")
        lines.append("")
        lines.append("| Metric | Reported | Frankfurter | Yahoo |")
        lines.append("|--------|---------:|------------:|------:|")
        fk = tail_comparison["frankfurter"]
        yh = tail_comparison["yahoo"]
        lines.append(
            f"| Daily Move | {r['daily_move']:.6f} | "
            f"{fk['cob_shock']:.6f} | {yh['cob_shock']:.6f} |"
        )
        lines.append(
            f"| Upper Tail (P99) | {r['upper_tail']:.6f} | "
            f"{fk['p99_threshold']:.6f} | {yh['p99_threshold']:.6f} |"
        )
        lines.append(
            f"| Lower Tail (P1) | {r['lower_tail']:.6f} | "
            f"{fk['p1_threshold']:.6f} | {yh['p1_threshold']:.6f} |"
        )
        lines.append("")

        d = tail_comparison["deviations"]
        lines.append("## Tail Deviations (Absolute Difference)")
        lines.append("")
        lines.append(f"- **Daily Move:** Frankfurter {d['daily_move_diff_frankfurter']:.6f} | Yahoo {d['daily_move_diff_yahoo']:.6f}")
        lines.append(f"- **Upper Tail:** Frankfurter {d['upper_tail_diff_frankfurter']:.6f} | Yahoo {d['upper_tail_diff_yahoo']:.6f}")
        lines.append(f"- **Lower Tail:** Frankfurter {d['lower_tail_diff_frankfurter']:.6f} | Yahoo {d['lower_tail_diff_yahoo']:.6f}")
        lines.append("")
    lines.append("## Currency Intelligence")
    lines.append("")
    lines.append(f"- **Regime:** {intelligence.regime}")
    lines.append(f"- **Liquidity:** {intelligence.liquidity}")
    lines.append(f"- **Capital Controls:** {intelligence.capital_controls}")
    lines.append(f"- **Central Bank Intervention:** {intelligence.central_bank_intervention}")
    lines.append(f"- **Holiday Risk:** {intelligence.holiday_risk}")
    lines.append(f"- **Notes:** {intelligence.notes}")
    lines.append("")

    # Web Research Findings
    lines.append("## Web Research Findings")
    lines.append("")
    has_web = False
    if intelligence.web_regime:
        lines.append(f"- **Regime (web):** {intelligence.web_regime}")
        has_web = True
    if intelligence.web_capital_controls:
        lines.append(f"- **Capital Controls (web):** {intelligence.web_capital_controls}")
        has_web = True
    if intelligence.web_cb_intervention:
        lines.append(f"- **CB Intervention (web):** {intelligence.web_cb_intervention}")
        has_web = True
    if intelligence.web_holiday_risk:
        lines.append(f"- **Holiday Risk (web):** {intelligence.web_holiday_risk}")
        has_web = True
    if intelligence.web_events:
        lines.append(f"- **Recent Market Events:**")
        for i, ev in enumerate(intelligence.web_events, 1):
            lines.append(f"  {i}. {ev}")
        has_web = True
    if intelligence.search_errors:
        lines.append(f"- **Search Diagnostics:**")
        for err in intelligence.search_errors:
            lines.append(f"  - {err}")
    if not has_web:
        lines.append("No web research results available.")
    lines.append("")

    # Staleness Verdict (for context — may be N/A in tail-only mode)
    if staleness_verdict and not str(staleness_verdict.get("verdict", "")).startswith("N/A"):
        lines.append("## Staleness Investigation Verdict (for context)")
        lines.append("")
        lines.append(f"- **Verdict:** {staleness_verdict['verdict']}")
        lines.append(f"- **Confidence:** {staleness_verdict['confidence']}")
        lines.append(f"- **Evidence Score:** {staleness_verdict['score']}")
        lines.append(f"- **Reasoning:** {staleness_verdict['reason']}")
        lines.append("")
    else:
        lines.append("## Staleness Investigation Verdict")
        lines.append("")
        lines.append("Staleness investigation was not run. This is a standalone tail exception analysis.")
        lines.append("")

    # Instructions
    lines.append("## Instructions")
    lines.append("")
    lines.append("Review the data above and produce structured JSON analysis with these fields:")
    lines.append("- `commentary`: Full narrative commentary (2-4 paragraphs)")
    lines.append("- `source_assessment`: Assessment of source agreement/disagreement on shocks")
    lines.append("- `currency_context`: Regime + controls context for the shock")
    lines.append("- `market_context`: Web research + events synthesis")
    lines.append("- `verdict_reflection`: Whether the tail exception aligns with the staleness verdict")
    lines.append("- `key_observations`: 3-5 bullet-point observations (list of strings)")
    lines.append("- `warnings`: Data quality caveats (list of strings, empty if none)")
    lines.append("")
    lines.append("IMPORTANT: Do NOT recalculate any metrics. Interpret what is provided.")

    return "\n".join(lines)
