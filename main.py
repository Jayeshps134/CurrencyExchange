from datetime import datetime, timedelta

import pandas as pd

from data_sources.frankfurter import (
    get_fx_history as frankfurter_fetch
)

from data_sources.yahoo import (
    get_fx_history as yahoo_fetch
)

from analysis.staleness import (
    calculate_staleness
)

from analysis.tailness import (
    calculate_tailness,
    compare_tail_metrics,
    evaluate_tail_verdict,
)

from analysis.comparison import (
    compare_metrics
)

from analysis.verdict_engine import (
    evaluate_verdict
)

from analysis.llm_investigator import (
    llm_investigate,
    tail_llm_investigate,
)

from analysis.plotting import (
    plot_combined,
    plot_tail_analysis,
)

from intelligence.currency_research import (
    research_currency
)


def expected_business_days(start, end):

    return len(
        pd.bdate_range(start, end)
    )


def source_report(df, label, expected_days):

    actual_days = len(df)

    missing = max(0, expected_days - actual_days)

    if actual_days == 0:
        data_start = "N/A"
        data_end = "N/A"
    else:
        data_start = df["date"].min().strftime("%Y-%m-%d")
        data_end = df["date"].max().strftime("%Y-%m-%d")

    return {
        "label": label,
        "expected_days": expected_days,
        "actual_days": actual_days,
        "missing_days": missing,
        "data_start": data_start,
        "data_end": data_end
    }


def build_markdown(
        pair,
        period_days,
        cobdate,
        start_date,
        exception_type,
        frank_report,
        yahoo_report,
        frank_metrics,
        yahoo_metrics,
        comparison,
        intelligence,
        verdict,
        chart_rel_path,
        llm_commentary=None,
        frank_tail=None,
        yahoo_tail=None,
        tail_chart_rel_path=None,
        tail_commentary=None,
        tail_comparison=None,
        tail_verdict=None):

    lines = []

    # ------------------------------------------------------------------
    # Header — title adapts to exception type
    # ------------------------------------------------------------------
    if exception_type == "tail":
        lines.append(f"# FX Spot Tail Exception Investigation")
    else:
        lines.append(f"# FX Spot Staleness Investigation")
    lines.append(f"")
    lines.append(f"**Currency Pair:** {pair}")
    lines.append(f"**Analysis Period:** {period_days} days")
    lines.append(f"**Requested Window:** {start_date} → {cobdate}")
    lines.append(f"**COB Date:** {cobdate}")
    lines.append(f"")

    # ------------------------------------------------------------------
    # Data Coverage (always included)
    # ------------------------------------------------------------------
    lines.append(f"## Data Coverage")
    lines.append(f"")
    lines.append(f"| Source | Requested Start | Actual Start | Actual End | Expected Days | Records | Missing |")
    lines.append(f"|--------|-----------------|--------------|------------|--------------|---------|---------|")

    for r in [frank_report, yahoo_report]:
        lines.append(
            f"| {r['label']} | {start_date} | {r['data_start']} | "
            f"{r['data_end']} | {r['expected_days']} | {r['actual_days']} | "
            f"{r['missing_days']} |"
        )
    lines.append(f"")

    # ------------------------------------------------------------------
    # Stale-specific sections
    # ------------------------------------------------------------------
    if exception_type == "stale" and comparison is not None:
        # Reported Metrics
        lines.append(f"## Reported Metrics")
        lines.append(f"")
        lines.append(f"| Metric | Days |")
        lines.append(f"|--------|-----:|")
        lines.append(f"| Total Stale Days | {comparison['reported']['stale_days']} |")
        lines.append(f"| Longest Stale Streak | {comparison['reported']['longest_days']} |")
        lines.append(f"| Current Stale Streak | {comparison['reported']['current_days']} |")
        lines.append(f"")

        # Source Metrics
        lines.append(f"## Source Staleness Metrics")
        lines.append(f"")
        lines.append(f"| Metric | Frankfurter | Yahoo |")
        lines.append(f"|--------|------------:|------:|")
        for row in [
            ("Total Days", frank_metrics["total_days"], yahoo_metrics["total_days"]),
            ("Stale Days", frank_metrics["stale_days"], yahoo_metrics["stale_days"]),
            ("Staleness %", f"{frank_metrics['staleness_pct']}%", f"{yahoo_metrics['staleness_pct']}%"),
            ("Longest Streak (days)", frank_metrics["longest_streak_days"], yahoo_metrics["longest_streak_days"]),
            ("Longest Streak %", f"{frank_metrics['longest_streak_pct']}%", f"{yahoo_metrics['longest_streak_pct']}%"),
            ("Current Streak (days)", frank_metrics["current_streak_days"], yahoo_metrics["current_streak_days"]),
            ("Current Streak %", f"{frank_metrics['current_streak_pct']}%", f"{yahoo_metrics['current_streak_pct']}%"),
        ]:
            lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
        lines.append(f"")

        # Comparison
        lines.append(f"## Comparison — Reported vs Sources")
        lines.append(f"")
        lines.append(f"| Metric | Reported | Frankfurter | Yahoo |")
        lines.append(f"|--------|---------:|------------:|------:|")
        lines.append(
            f"| Stale Days | {comparison['reported']['stale_days']} | "
            f"{comparison['frankfurter']['stale_days']} | "
            f"{comparison['yahoo']['stale_days']} |"
        )
        lines.append(
            f"| Longest Streak | {comparison['reported']['longest_days']} | "
            f"{comparison['frankfurter']['longest_days']} | "
            f"{comparison['yahoo']['longest_days']} |"
        )
        lines.append(
            f"| Current Streak | {comparison['reported']['current_days']} | "
            f"{comparison['frankfurter']['current_days']} | "
            f"{comparison['yahoo']['current_days']} |"
        )
        lines.append(f"")

        # Deviations
        lines.append(f"## Deviations (Absolute Difference)")
        lines.append(f"")
        lines.append(f"| Metric | vs Frankfurter | vs Yahoo |")
        lines.append(f"|--------|---------------:|---------:|")
        d = comparison["deviations"]
        lines.append(
            f"| Stale Days | {d['staleness_diff_frankfurter_days']} days | "
            f"{d['staleness_diff_yahoo_days']} days |"
        )
        lines.append(
            f"| Longest Streak | {d['longest_diff_frankfurter_days']} days | "
            f"{d['longest_diff_yahoo_days']} days |"
        )
        lines.append(
            f"| Current Streak | {d['current_diff_frankfurter_days']} days | "
            f"{d['current_diff_yahoo_days']} days |"
        )
        lines.append(f"")

    # ------------------------------------------------------------------
    # Tail-specific sections (main focus for tail type)
    # ------------------------------------------------------------------
    if exception_type == "tail" and frank_tail is not None and yahoo_tail is not None:
        # Reported tail parameters
        if tail_comparison is not None:
            lines.append(f"## Reported Tail Parameters")
            lines.append(f"")
            r = tail_comparison["reported"]
            lines.append(f"| Metric | Value |")
            lines.append(f"|--------|------:|")
            lines.append(f"| Daily Move (COB shock) | {r['daily_move']:.6f} |")
            lines.append(f"| Upper Tail (P99 threshold) | {r['upper_tail']:.6f} |")
            lines.append(f"| Lower Tail (P1 threshold) | {r['lower_tail']:.6f} |")
            lines.append(f"")

        # Source-computed distribution metrics
        lines.append(f"## Source-Computed Tail Metrics")
        lines.append(f"")
        lines.append(f"| Metric | Frankfurter | Yahoo |")
        lines.append(f"|--------|------------:|------:|")
        for row in [
            ("Shock Days (n)", str(frank_tail["total_shock_days"]), str(yahoo_tail["total_shock_days"])),
            ("Mean Shock", f"{frank_tail['mean_shock']:.6f}", f"{yahoo_tail['mean_shock']:.6f}"),
            ("Median Shock", f"{frank_tail['median_shock']:.6f}", f"{yahoo_tail['median_shock']:.6f}"),
            ("Std Dev Shock", f"{frank_tail['std_shock']:.6f}", f"{yahoo_tail['std_shock']:.6f}"),
            ("Min Shock", f"{frank_tail['min_shock']:.6f}", f"{yahoo_tail['min_shock']:.6f}"),
            ("Max Shock", f"{frank_tail['max_shock']:.6f}", f"{yahoo_tail['max_shock']:.6f}"),
            ("P1 Threshold (lower tail)", f"{frank_tail['p1_threshold']:.6f}", f"{yahoo_tail['p1_threshold']:.6f}"),
            ("P99 Threshold (upper tail)", f"{frank_tail['p99_threshold']:.6f}", f"{yahoo_tail['p99_threshold']:.6f}"),
            ("COB Shock (daily move)", f"{frank_tail['cob_shock']:.6f}", f"{yahoo_tail['cob_shock']:.6f}"),
            ("COB Percentile", f"{frank_tail['cob_percentile']}th", f"{yahoo_tail['cob_percentile']}th"),
            ("COB Z-Score", f"{frank_tail['cob_zscore']}", f"{yahoo_tail['cob_zscore']}"),
            ("Tail Event?", 'YES' if frank_tail['is_tail_event'] else 'NO', 'YES' if yahoo_tail['is_tail_event'] else 'NO'),
            ("Tail Type", str(frank_tail['tail_type']), str(yahoo_tail['tail_type'])),
        ]:
            lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
        lines.append(f"")

        # Comparison — Reported vs Sources
        if tail_comparison is not None:
            tc = tail_comparison
            lines.append(f"## Tail Exception Comparison — Reported vs Sources")
            lines.append(f"")
            lines.append(f"| Metric | Reported | Frankfurter | Yahoo |")
            lines.append(f"|--------|---------:|------------:|------:|")
            lines.append(
                f"| Daily Move (COB shock) | {tc['reported']['daily_move']:.6f} | "
                f"{tc['frankfurter']['cob_shock']:.6f} | "
                f"{tc['yahoo']['cob_shock']:.6f} |"
            )
            lines.append(
                f"| Upper Tail (P99) | {tc['reported']['upper_tail']:.6f} | "
                f"{tc['frankfurter']['p99_threshold']:.6f} | "
                f"{tc['yahoo']['p99_threshold']:.6f} |"
            )
            lines.append(
                f"| Lower Tail (P1) | {tc['reported']['lower_tail']:.6f} | "
                f"{tc['frankfurter']['p1_threshold']:.6f} | "
                f"{tc['yahoo']['p1_threshold']:.6f} |"
            )
            lines.append(f"")

            # Deviations
            lines.append(f"## Tail Deviations (Absolute Difference)")
            lines.append(f"")
            d2 = tc["deviations"]
            lines.append(f"| Metric | vs Frankfurter | vs Yahoo |")
            lines.append(f"|--------|---------------:|---------:|")
            lines.append(f"| Daily Move | {d2['daily_move_diff_frankfurter']:.6f} | {d2['daily_move_diff_yahoo']:.6f} |")
            lines.append(f"| Upper Tail (P99) | {d2['upper_tail_diff_frankfurter']:.6f} | {d2['upper_tail_diff_yahoo']:.6f} |")
            lines.append(f"| Lower Tail (P1) | {d2['lower_tail_diff_frankfurter']:.6f} | {d2['lower_tail_diff_yahoo']:.6f} |")
            lines.append(f"")

            # Tail Verdict
            if tail_verdict is not None:
                lines.append(f"## Tail Verdict")
                lines.append(f"")
                lines.append(f"**{tail_verdict['verdict']}** — Confidence: **{tail_verdict['confidence']}**")
                lines.append(f"")
                lines.append(f"Evidence Score: **{tail_verdict['score']}**")
                lines.append(f"")
                lines.append(f"### Reasoning")
                lines.append(f"")
                lines.append(f"{tail_verdict['reason']}")
                lines.append(f"")

        # Tail Event Summary
        lines.append(f"### Tail Event Summary")
        lines.append(f"")
        if frank_tail["is_tail_event"] or yahoo_tail["is_tail_event"]:
            if frank_tail["is_tail_event"] and yahoo_tail["is_tail_event"]:
                lines.append(
                    f"Both sources detect a tail exception ({frank_tail['tail_type']}). "
                    f"The COB day movement is statistically unusual relative to "
                    f"historical behavior."
                )
            elif frank_tail["is_tail_event"]:
                lines.append(
                    f"Frankfurter detects a tail exception ({frank_tail['tail_type']}), "
                    f"but Yahoo does not confirm."
                )
            else:
                lines.append(
                    f"Yahoo detects a tail exception ({yahoo_tail['tail_type']}), "
                    f"but Frankfurter does not confirm."
                )
        else:
            lines.append(
                f"Neither source detects a tail exception. "
                f"The COB day shock is within normal historical bounds."
            )
        lines.append(f"")

    # ------------------------------------------------------------------
    # Currency Intelligence (always included — supports web search)
    # ------------------------------------------------------------------
    lines.append(f"## Currency Intelligence")
    lines.append(f"")
    lines.append(f"| Attribute | Value |")
    lines.append(f"|-----------|-------|")
    lines.append(f"| Currency Pair | {intelligence.currency_pair} |")
    lines.append(f"| Regime | {intelligence.regime} |")
    lines.append(f"| Liquidity | {intelligence.liquidity} |")
    lines.append(f"| Capital Controls | {intelligence.capital_controls} |")
    lines.append(f"| Central Bank Intervention | {intelligence.central_bank_intervention} |")
    lines.append(f"| Holiday Risk | {intelligence.holiday_risk} |")
    lines.append(f"| Notes | {intelligence.notes} |")
    lines.append(f"")

    # ------------------------------------------------------------------
    # Web Research (always included — validates both stale/tail)
    # ------------------------------------------------------------------
    lines.append(f"## Web Research")
    lines.append(f"")

    if intelligence.web_regime:
        lines.append(f"**Regime (web):** {intelligence.web_regime}")
        lines.append(f"")

    if intelligence.web_capital_controls:
        lines.append(f"**Capital Controls (web):** {intelligence.web_capital_controls}")
        lines.append(f"")

    if intelligence.web_cb_intervention:
        lines.append(f"**Central Bank Intervention (web):** {intelligence.web_cb_intervention}")
        lines.append(f"")

    if intelligence.web_holiday_risk:
        lines.append(f"**Holiday Risk (web):** {intelligence.web_holiday_risk}")
        lines.append(f"")

    if intelligence.web_events:
        lines.append(f"**Recent Market Events:**")
        for i, event in enumerate(intelligence.web_events, 1):
            lines.append(f"{i}. {event}")
        lines.append(f"")

    if not any([
        intelligence.web_regime,
        intelligence.web_capital_controls,
        intelligence.web_cb_intervention,
        intelligence.web_holiday_risk,
        intelligence.web_events
    ]):
        lines.append(f"No web research results available (searches may have failed or web search was disabled).")
        lines.append(f"")

    if intelligence.search_errors:
        lines.append(f"**Search Diagnostics:**")
        for err in intelligence.search_errors:
            lines.append(f"- {err}")
        lines.append(f"")

    # ------------------------------------------------------------------
    # Stale Verdict + LLM Commentary (stale investigations only)
    # ------------------------------------------------------------------
    if exception_type == "stale" and verdict is not None:
        lines.append(f"## Verdict")
        lines.append(f"")
        lines.append(f"**{verdict['verdict']}** — Confidence: **{verdict['confidence']}**")
        lines.append(f"")
        lines.append(f"Evidence Score: **{verdict['score']}**")
        lines.append(f"")
        lines.append(f"### Reasoning")
        lines.append(f"")
        lines.append(f"{verdict['reason']}")
        lines.append(f"")

        if llm_commentary is not None:
            lines.append(f"## LLM Investigation Commentary")
            lines.append(f"")
            if llm_commentary.get("commentary"):
                lines.append(llm_commentary["commentary"])
                lines.append(f"")
            if llm_commentary.get("key_observations"):
                lines.append(f"### Key Observations")
                lines.append(f"")
                for obs in llm_commentary["key_observations"]:
                    lines.append(f"- {obs}")
                lines.append(f"")
            if llm_commentary.get("source_assessment"):
                lines.append(f"**Source Assessment:** {llm_commentary['source_assessment']}")
                lines.append(f"")
            if llm_commentary.get("currency_context"):
                lines.append(f"**Currency Context:** {llm_commentary['currency_context']}")
                lines.append(f"")
            if llm_commentary.get("market_context"):
                lines.append(f"**Market Context:** {llm_commentary['market_context']}")
                lines.append(f"")
            if llm_commentary.get("verdict_reflection"):
                lines.append(f"**Verdict Reflection:** {llm_commentary['verdict_reflection']}")
                lines.append(f"")
            if llm_commentary.get("warnings"):
                lines.append(f"**Warnings:**")
                for warn in llm_commentary["warnings"]:
                    lines.append(f"- {warn}")
                lines.append(f"")
            if llm_commentary.get("model_used"):
                lines.append(f"*Generated by {llm_commentary['model_used']}*")
                lines.append(f"")

    # ------------------------------------------------------------------
    # Charts (always included — time series + tail distribution)
    # ------------------------------------------------------------------
    lines.append(f"## Charts")
    lines.append(f"")
    lines.append(f"![Frankfurter vs Yahoo — {pair}]"
                 f"({chart_rel_path})")
    lines.append(f"")
    lines.append(f"*Overlay of Frankfurter and Yahoo FX rate series for {pair}.*")
    lines.append(f"")

    if tail_chart_rel_path:
        lines.append(f"![Shock Distribution — {pair}]"
                     f"({tail_chart_rel_path})")
        lines.append(f"")
        lines.append(
            f"*Shock distribution histograms with P1/P99 thresholds "
            f"and COB shock marker for {pair}.*"
        )
        lines.append(f"")

    # ------------------------------------------------------------------
    # Tail LLM Commentary (tail investigations only)
    # ------------------------------------------------------------------
    if exception_type == "tail" and tail_commentary is not None:
        lines.append(f"## Tail Exception LLM Commentary")
        lines.append(f"")

        if tail_commentary.get("commentary"):
            lines.append(tail_commentary["commentary"])
            lines.append(f"")

        if tail_commentary.get("key_observations"):
            lines.append(f"### Key Observations")
            lines.append(f"")
            for obs in tail_commentary["key_observations"]:
                lines.append(f"- {obs}")
            lines.append(f"")

        if tail_commentary.get("source_assessment"):
            lines.append(f"**Source Assessment:** {tail_commentary['source_assessment']}")
            lines.append(f"")

        if tail_commentary.get("currency_context"):
            lines.append(f"**Currency Context:** {tail_commentary['currency_context']}")
            lines.append(f"")

        if tail_commentary.get("market_context"):
            lines.append(f"**Market Context:** {tail_commentary['market_context']}")
            lines.append(f"")

        if tail_commentary.get("verdict_reflection"):
            lines.append(f"**Verdict Reflection:** {tail_commentary['verdict_reflection']}")
            lines.append(f"")

        if tail_commentary.get("warnings"):
            lines.append(f"**Warnings:**")
            for warn in tail_commentary["warnings"]:
                lines.append(f"- {warn}")
            lines.append(f"")

        if tail_commentary.get("model_used"):
            lines.append(f"*Generated by {tail_commentary['model_used']}*")
            lines.append(f"")

    # ------------------------------------------------------------------
    # Supplementary section: tail analysis in stale report
    # ------------------------------------------------------------------
    if exception_type == "stale" and frank_tail is not None and yahoo_tail is not None:
        lines.append(f"## Tail Exception Analysis (Supplementary)")
        lines.append(f"")
        lines.append(f"| Metric | Frankfurter | Yahoo |")
        lines.append(f"|--------|------------:|------:|")
        for row in [
            ("Shock Days (n)", str(frank_tail["total_shock_days"]), str(yahoo_tail["total_shock_days"])),
            ("Mean Shock", f"{frank_tail['mean_shock']:.6f}", f"{yahoo_tail['mean_shock']:.6f}"),
            ("Median Shock", f"{frank_tail['median_shock']:.6f}", f"{yahoo_tail['median_shock']:.6f}"),
            ("P1 Threshold", f"{frank_tail['p1_threshold']:.6f}", f"{yahoo_tail['p1_threshold']:.6f}"),
            ("P99 Threshold", f"{frank_tail['p99_threshold']:.6f}", f"{yahoo_tail['p99_threshold']:.6f}"),
        ]:
            lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
        lines.append(f"")
        lines.append(
            f"| COB Shock | {frank_tail['cob_shock']:.6f} | "
            f"{yahoo_tail['cob_shock']:.6f} |"
        )
        lines.append(
            f"| Tail Event? | {'YES' if frank_tail['is_tail_event'] else 'NO'} | "
            f"{'YES' if yahoo_tail['is_tail_event'] else 'NO'} |"
        )
        lines.append(f"")

    # ------------------------------------------------------------------
    # Supplementary section: staleness snapshot in tail report
    # ------------------------------------------------------------------
    if exception_type == "tail":
        lines.append(f"## Staleness Snapshot (Supplementary)")
        lines.append(f"")
        lines.append(f"| Metric | Frankfurter | Yahoo |")
        lines.append(f"|--------|------------:|------:|")
        for row in [
            ("Total Days", frank_metrics["total_days"], yahoo_metrics["total_days"]),
            ("Stale Days", frank_metrics["stale_days"], yahoo_metrics["stale_days"]),
            ("Staleness %", f"{frank_metrics['staleness_pct']}%", f"{yahoo_metrics['staleness_pct']}%"),
            ("Longest Streak (days)", frank_metrics["longest_streak_days"], yahoo_metrics["longest_streak_days"]),
            ("Current Streak (days)", frank_metrics["current_streak_days"], yahoo_metrics["current_streak_days"]),
        ]:
            lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
        lines.append(f"")

    return "\n".join(lines)


def investigate(
        pair,
        period_days,
        cobdate,
        exception_type="stale",
        reported_staleness_days=None,
        reported_longest_days=None,
        reported_current_days=None,
        reported_daily_move=None,
        reported_upper_tail=None,
        reported_lower_tail=None,
        enable_web_search=True,
        enable_llm=True,
        llm_provider="claude"):

    # Validate inputs based on exception type
    if exception_type == "stale":
        missing = []
        if reported_staleness_days is None:
            missing.append("reported_staleness_days")
        if reported_longest_days is None:
            missing.append("reported_longest_days")
        if reported_current_days is None:
            missing.append("reported_current_days")
        if missing:
            raise ValueError(
                f"Staleness investigation requires: {', '.join(missing)}"
            )
    elif exception_type == "tail":
        missing = []
        if reported_daily_move is None:
            missing.append("reported_daily_move")
        if reported_upper_tail is None:
            missing.append("reported_upper_tail")
        if reported_lower_tail is None:
            missing.append("reported_lower_tail")
        if missing:
            raise ValueError(
                f"Tail exception investigation requires: {', '.join(missing)}"
            )

    base, quote = pair.split("/")

    end_date = cobdate

    start_date = (
        datetime.strptime(
            cobdate,
            "%Y-%m-%d"
        )
        -
        timedelta(days=period_days)
    ).strftime("%Y-%m-%d")

    exp_days = expected_business_days(start_date, cobdate)

    # Fetch data
    frank_df = frankfurter_fetch(
        base,
        quote,
        start_date,
        end_date
    )

    yahoo_df = yahoo_fetch(
        base,
        quote,
        start_date,
        end_date
    )

    # Source coverage reports
    frank_report = source_report(frank_df, "Frankfurter", exp_days)
    yahoo_report = source_report(yahoo_df, "Yahoo", exp_days)

    # Staleness calculations (always computed — data is available)
    frank_metrics = calculate_staleness(frank_df)
    yahoo_metrics = calculate_staleness(yahoo_df)

    # Tail Exception Calculations (always computed — data is available)
    frank_tail = calculate_tailness(frank_df, cobdate)
    yahoo_tail = calculate_tailness(yahoo_df, cobdate)

    # Charts — time series always plotted
    chart_filename = f"images/{base}_{quote}_{cobdate}.png"
    plot_combined(
        frank_df,
        yahoo_df,
        pair,
        filename=chart_filename
    )

    # Tail exception chart (always plotted irrespective of stale/tail)
    tail_chart_filename = f"images/{base}_{quote}_{cobdate}_tail.png"
    plot_tail_analysis(
        frank_df,
        yahoo_df,
        pair,
        cobdate,
        filename=tail_chart_filename,
    )

    # Comparison (only for stale investigations)
    comparison = None
    if exception_type == "stale":
        comparison = compare_metrics(
            reported_staleness_days,
            reported_longest_days,
            reported_current_days,
            frank_metrics,
            yahoo_metrics
        )

    # Tail comparison (only for tail investigations)
    tail_comparison = None
    tail_verdict = None
    if exception_type == "tail":
        tail_comparison = compare_tail_metrics(
            reported_daily_move=reported_daily_move,
            reported_upper_tail=reported_upper_tail,
            reported_lower_tail=reported_lower_tail,
            frankfurter_tail=frank_tail,
            yahoo_tail=yahoo_tail,
        )
        tail_verdict = evaluate_tail_verdict(tail_comparison)

    # Currency intelligence (always — used for web search validation)
    intelligence = research_currency(base, quote, enable_web_search=enable_web_search)

    # Verdict (staleness-based, only for stale investigations)
    verdict = None
    if exception_type == "stale":
        verdict = evaluate_verdict(
            comparison["deviations"]["staleness_diff_frankfurter_days"],
            comparison["deviations"]["staleness_diff_yahoo_days"],
            intelligence
        )

    # LLM-Assisted Investigation — Staleness (Phase 4)
    llm_commentary = None
    if enable_llm and exception_type == "stale":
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

    # LLM-Assisted Investigation — Tail Exception (Phase 5)
    tail_commentary = None
    if enable_llm:
        # For tail investigations, pass the tail verdict (or fallback)
        llm_tail_verdict = tail_verdict or {
            "verdict": "N/A",
            "confidence": "N/A",
            "score": 0,
            "reason": "Tail verdict could not be computed.",
        }
        tail_commentary = tail_llm_investigate(
            pair=pair,
            period_days=period_days,
            start_date=start_date,
            cobdate=cobdate,
            frank_report=frank_report,
            yahoo_report=yahoo_report,
            frank_tail_metrics=frank_tail,
            yahoo_tail_metrics=yahoo_tail,
            intelligence=intelligence,
            staleness_verdict=llm_tail_verdict,
            chart_path=tail_chart_filename,
            provider=llm_provider,
            tail_comparison=tail_comparison,
        )

    # Build relative paths from reports/ to images/
    chart_rel_path = f"../images/{base}_{quote}_{cobdate}.png"
    tail_chart_rel_path = f"../images/{base}_{quote}_{cobdate}_tail.png"

    # Build and print markdown
    report = build_markdown(
        pair,
        period_days,
        cobdate,
        start_date,
        exception_type,
        frank_report,
        yahoo_report,
        frank_metrics,
        yahoo_metrics,
        comparison,
        intelligence,
        verdict,
        chart_rel_path,
        llm_commentary=llm_commentary,
        frank_tail=frank_tail,
        yahoo_tail=yahoo_tail,
        tail_chart_rel_path=tail_chart_rel_path,
        tail_commentary=tail_commentary,
        tail_comparison=tail_comparison,
        tail_verdict=tail_verdict,
    )

    print(report)

    # Save report to file (different suffix for tail reports)
    suffix = f"_{exception_type}" if exception_type == "tail" else ""
    report_path = f"reports/{base}_{quote}_{cobdate}{suffix}.md"
    with open(report_path, "w") as f:
        f.write(report)
    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":
    import sys

    # Determine exception type from CLI arg or default to "stale"
    exception_type = "tail"
    if len(sys.argv) > 1 and sys.argv[1] in ("stale", "tail"):
        exception_type = sys.argv[1]

    if exception_type == "stale":
        # Stale investigation — requires reported staleness metrics
        investigate(
            pair="USD/CNY",
            period_days=250,
            cobdate="2026-06-14",
            exception_type="stale",
            reported_staleness_days=30,
            reported_longest_days=5,
            reported_current_days=0,
            llm_provider='deepseek',
        )
    else:
        # Tail investigation — requires reported tail parameters
        investigate(
            pair="USD/CNY",
            period_days=500,
            cobdate="2026-06-14",
            exception_type="tail",
            reported_daily_move=0.02,    # reported COB shock
            reported_upper_tail=0.0010,    # reported P99 threshold
            reported_lower_tail=0.0001,    # reported P1 threshold
            llm_provider='deepseek',
        )
