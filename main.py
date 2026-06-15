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
    calculate_tailness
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
        tail_commentary=None):

    lines = []

    # Header
    lines.append(f"# FX Spot Staleness Investigation")
    lines.append(f"")
    lines.append(f"**Currency Pair:** {pair}")
    lines.append(f"**Analysis Period:** {period_days} days")
    lines.append(f"**Requested Window:** {start_date} → {cobdate}")
    lines.append(f"**COB Date:** {cobdate}")
    lines.append(f"")

    # Data Coverage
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
    lines.append(
        f"| Stale Days | "
        f"{comparison['deviations']['staleness_diff_frankfurter_days']} days | "
        f"{comparison['deviations']['staleness_diff_yahoo_days']} days |"
    )
    lines.append(
        f"| Longest Streak | "
        f"{comparison['deviations']['longest_diff_frankfurter_days']} days | "
        f"{comparison['deviations']['longest_diff_yahoo_days']} days |"
    )
    lines.append(
        f"| Current Streak | "
        f"{comparison['deviations']['current_diff_frankfurter_days']} days | "
        f"{comparison['deviations']['current_diff_yahoo_days']} days |"
    )
    lines.append(f"")

    # Currency Intelligence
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

    # Web Research (Phase 3)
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

    # Verdict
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

    # LLM Investigation Commentary (Phase 4)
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

    # Charts
    lines.append(f"## Charts")
    lines.append(f"")
    lines.append(f"![Frankfurter vs Yahoo — {pair}]"
                 f"({chart_rel_path})")
    lines.append(f"")
    lines.append(f"*Overlay of Frankfurter and Yahoo FX rate series for {pair}.*")
    lines.append(f"")

    # ------------------------------------------------------------------
    # Phase 5 — Tail Exception Analysis
    # ------------------------------------------------------------------

    if frank_tail is not None and yahoo_tail is not None:
        lines.append(f"## Tail Exception Analysis")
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
            ("P1 Threshold", f"{frank_tail['p1_threshold']:.6f}", f"{yahoo_tail['p1_threshold']:.6f}"),
            ("P99 Threshold", f"{frank_tail['p99_threshold']:.6f}", f"{yahoo_tail['p99_threshold']:.6f}"),
        ]:
            lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
        lines.append(f"")

        # COB Day Analysis
        lines.append(f"## COB Day Shock Analysis")
        lines.append(f"")
        lines.append(f"| Metric | Frankfurter | Yahoo |")
        lines.append(f"|--------|------------:|------:|")
        lines.append(
            f"| COB Shock Value | {frank_tail['cob_shock']:.6f} | "
            f"{yahoo_tail['cob_shock']:.6f} |"
        )
        lines.append(
            f"| COB Percentile | {frank_tail['cob_percentile']}th | "
            f"{yahoo_tail['cob_percentile']}th |"
        )
        lines.append(
            f"| COB Z-Score | {frank_tail['cob_zscore']} | "
            f"{yahoo_tail['cob_zscore']} |"
        )
        lines.append(
            f"| Tail Event? | {'YES' if frank_tail['is_tail_event'] else 'NO'} | "
            f"{'YES' if yahoo_tail['is_tail_event'] else 'NO'} |"
        )
        lines.append(
            f"| Tail Type | {frank_tail['tail_type']} | "
            f"{yahoo_tail['tail_type']} |"
        )
        lines.append(
            f"| COB Date Found? | {frank_tail['cob_date_found']} | "
            f"{yahoo_tail['cob_date_found']} |"
        )
        lines.append(f"")

        # Tail Event Summary
        if frank_tail["is_tail_event"] or yahoo_tail["is_tail_event"]:
            lines.append(f"### Tail Event Summary")
            lines.append(f"")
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
            lines.append(f"")

        # Tail Chart
        if tail_chart_rel_path:
            lines.append(f"![Shock Distribution — {pair}]"
                         f"({tail_chart_rel_path})")
            lines.append(f"")
            lines.append(
                f"*Shock distribution histograms with P1/P99 thresholds "
                f"and COB shock marker for {pair}.*"
            )
            lines.append(f"")

        # Tail LLM Commentary
        if tail_commentary is not None:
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

    return "\n".join(lines)


def investigate(
        pair,
        period_days,
        reported_staleness_days,
        reported_longest_days,
        reported_current_days,
        cobdate,
        enable_web_search=True,
        enable_llm=True,
        llm_provider="claude"):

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

    # Staleness calculations
    frank_metrics = calculate_staleness(frank_df)
    yahoo_metrics = calculate_staleness(yahoo_df)

    # --- Phase 5: Tail Exception Calculations ---
    frank_tail = calculate_tailness(frank_df, cobdate)
    yahoo_tail = calculate_tailness(yahoo_df, cobdate)

    # Charts — name matches the report file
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

    # Comparison
    comparison = compare_metrics(
        reported_staleness_days,
        reported_longest_days,
        reported_current_days,
        frank_metrics,
        yahoo_metrics
    )

    # Currency intelligence
    intelligence = research_currency(base, quote, enable_web_search=enable_web_search)

    # Verdict (use staleness deviation from comparison)
    verdict = evaluate_verdict(
        comparison["deviations"]["staleness_diff_frankfurter_days"],
        comparison["deviations"]["staleness_diff_yahoo_days"],
        intelligence
    )

    # LLM-Assisted Investigation (Phase 4)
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

    # LLM-Assisted Investigation — Tail Exception (Phase 5)
    tail_commentary = None
    if enable_llm:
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
            staleness_verdict=verdict,
            chart_path=tail_chart_filename,
            provider=llm_provider,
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
    )

    print(report)

    # Save report to file
    report_path = f"reports/{base}_{quote}_{cobdate}.md"
    with open(report_path, "w") as f:
        f.write(report)
    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":

    investigate(
        pair="EUR/BGN",
        period_days=500,
        reported_staleness_days=40,
        reported_longest_days=12,
        reported_current_days=0,
        cobdate="2026-06-14",
        llm_provider='deepseek'
    )
