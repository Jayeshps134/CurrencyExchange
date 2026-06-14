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

from analysis.comparison import (
    compare_metrics
)

from analysis.verdict_engine import (
    evaluate_verdict
)

from analysis.plotting import (
    plot_combined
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
        chart_rel_path):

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

    # Charts
    lines.append(f"## Charts")
    lines.append(f"")
    lines.append(f"![Frankfurter vs Yahoo — {pair}]"
                 f"({chart_rel_path})")
    lines.append(f"")
    lines.append(f"*Overlay of Frankfurter and Yahoo FX rate series for {pair}.*")
    lines.append(f"")

    return "\n".join(lines)


def investigate(
        pair,
        period_days,
        reported_staleness_days,
        reported_longest_days,
        reported_current_days,
        cobdate,
        enable_web_search=True):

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

    # Charts — name matches the report file
    chart_filename = f"images/{base}_{quote}_{cobdate}.png"
    plot_combined(
        frank_df,
        yahoo_df,
        pair,
        filename=chart_filename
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

    # Build relative path from reports/ to images/
    chart_rel_path = f"../images/{base}_{quote}_{cobdate}.png"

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
        chart_rel_path
    )

    print(report)

    # Save report to file
    report_path = f"reports/{base}_{quote}_{cobdate}.md"
    with open(report_path, "w") as f:
        f.write(report)
    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":

    investigate(
        pair="USD/CNY",
        period_days=500,
        reported_staleness_days=40,
        reported_longest_days=10,
        reported_current_days=0,
        cobdate="2026-06-14"
    )
