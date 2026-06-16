# FX Spot Staleness Investigation

**Currency Pair:** USD/CNY
**Analysis Period:** 250 days
**Requested Window:** 2025-10-07 → 2026-06-14
**COB Date:** 2026-06-14

## Data Coverage

| Source | Requested Start | Actual Start | Actual End | Expected Days | Records | Missing |
|--------|-----------------|--------------|------------|--------------|---------|---------|
| Frankfurter | 2025-10-07 | 2025-10-07 | 2026-06-12 | 179 | 173 | 6 |
| Yahoo | 2025-10-07 | 2025-10-07 | 2026-06-12 | 179 | 177 | 2 |

## Reported Metrics

| Metric | Days |
|--------|-----:|
| Total Stale Days | 30 |
| Longest Stale Streak | 5 |
| Current Stale Streak | 0 |

## Source Staleness Metrics

| Metric | Frankfurter | Yahoo |
|--------|------------:|------:|
| Total Days | 173 | 177 |
| Stale Days | 4 | 27 |
| Staleness % | 2.31% | 15.25% |
| Longest Streak (days) | 1 | 3 |
| Longest Streak % | 0.58% | 1.69% |
| Current Streak (days) | 0 | 0 |
| Current Streak % | 0.0% | 0.0% |

## Comparison — Reported vs Sources

| Metric | Reported | Frankfurter | Yahoo |
|--------|---------:|------------:|------:|
| Stale Days | 30 | 4 | 27 |
| Longest Streak | 5 | 1 | 3 |
| Current Streak | 0 | 0 | 0 |

## Deviations (Absolute Difference)

| Metric | vs Frankfurter | vs Yahoo |
|--------|---------------:|---------:|
| Stale Days | 26 days | 3 days |
| Longest Streak | 4 days | 2 days |
| Current Streak | 0 days | 0 days |

## Currency Intelligence

| Attribute | Value |
|-----------|-------|
| Currency Pair | USD/CNY |
| Regime | Managed Float |
| Liquidity | Exotic |
| Capital Controls | None / High controls |
| Central Bank Intervention | No major intervention / Strong managed fixing |
| Holiday Risk | Low / High holiday impact (Golden Week, Lunar New Year) |
| Notes | Low liquidity may cause irregular or stale pricing patterns. |

## Web Research

**Regime (web):** May 3, 2026 - United States (USD) Reserve currency · Managed float regime ·

**Capital Controls (web):** Currency convertibility is critical for the functioning of international markets. A convertible currency allows: Trade Facilitation: Businesses can pay and receive foreign currencies without restricti

**Central Bank Intervention (web):** Real U.S. gross domestic product (GDP) grew at a strong annual rate of 3.8 percent in the second quarter of 2025. ... Prior to the establishment of the Federal Reserve, commercial banks issued "bank notes" that circulated as a privately issued ... | December 19, 2025 - As was the case in 2025, there will be certain US-policy flashpoints that will unfold in 2026 – some anticipated (Fed Chair pick; Supreme Court ruling-triggered change to trade policy) and some likely unanticipated. But global trade policy uncertainty should diminish in 2026 and the return of inflation to or close to central bank targets should help consumer confidence while fiscal policy support in the US, Europe, Japan and China should help global growth prospects, especially with the lagged effects of monetary easing reinforcing positive growth momentum. / Quote: Dec 11, 2025 · Executive Summary - The Central Economic Work Conference (中央经济工作会议) has prioritized maintaining a stable RMB exchange rate as a key policy goal for 2026, signaling continued managed flexibility amidst global volatility. | As the RMB exchange rate continued its rapid appreciation, the central bank finally intervened to stabilize the rate.

**Holiday Risk (web):** Tradeweb observes the holidays below and will remind clients when the Market will be closed or will close early. Holiday. Date. New Year's Day Thursday, ...

**Recent Market Events:**
1. View live U.S. Dollar / Chinese Yuan chart to track latest price changes. Trade ideas, forecasts and market news are at your disposal as well.A Currency Defying Headwinds In 2025, the **USD/CNY** exchange rate has shifted significantly, with the renmi.
2. Find the current US Dollar Chinese Yuan rate and access to our USD CNY converter, charts, historical data, news, and more.
3. 1 US Dollars is 6.772751 Chinese Yuan Renminbi as of 02:43 PM 06-10-2026. At Myfin online currency converter you can find 1 USD to CNY chart, exchange rate stats and other historical info.

## Verdict

**GENUINE** — Confidence: **HIGH**

Evidence Score: **11**

### Reasoning

Strong agreement between reported metrics and multiple evidence sources (data + currency characteristics).

## LLM Investigation Commentary

The reported staleness exception for USD/CNY indicates 30 stale days with a longest streak of 5. However, the independently computed metrics from Frankfurter and Yahoo show significant disagreement: Frankfurter found only 4 stale days (2.31%), while Yahoo found 27 (15.25%). The deviation in stale days is 26 for Frankfurter and 3 for Yahoo, suggesting that the reported figure aligns more closely with Yahoo's data. The longest streak discrepancy (4 vs. 2) further supports that the reported metrics may be based on a different source or methodology. The currency context of a managed float with potential capital controls and low liquidity could explain some stale pricing, but the stark difference between sources raises questions about data quality.

### Key Observations

- Reported stale days (30) strongly disagree with Frankfurter (4) but align somewhat with Yahoo (27).
- Longest reported streak (5) is higher than both sources (Frankfurter 1, Yahoo 3).
- Current stale streak is 0 across all sources, indicating no ongoing issue.
- USD/CNY is a managed float with capital controls and low liquidity, making staleness more plausible.
- No specific market events in the window directly explain the staleness pattern.

**Source Assessment:** Strong disagreement between sources. Frankfurter shows minimal staleness (2.31%), while Yahoo shows notable staleness (15.25%). The reported metrics (30 stale days) deviate significantly from Frankfurter (26 days difference) but are closer to Yahoo (3 days difference). This suggests the user may be relying on Yahoo or a similar source, or the staleness detection thresholds differ. The source inconsistency undermines confidence in a single source's representation.

**Currency Context:** USD/CNY operates under a managed float regime with the PBOC actively guiding the exchange rate via daily fixing bands and occasional intervention. Capital controls are present, limiting free convertibility. Such a regime can produce prolonged periods of very low volatility, especially near the fixing rate. However, the reported staleness (30 days in a 250-day window) is not extreme for a managed currency, though the 5-day streak is notable. The low liquidity (exotic classification) also contributes to potential stale quotes.

**Market Context:** Web research indicates continued managed flexibility for the RMB in 2026, with a stable rate prioritized. No major market events specifically during the staleness window (2025-10-07 to 2026-06-14) were identified, though general trends mention a shift in USD/CNY in 2025. Holiday effects (Golden Week, Lunar New Year) could cause data gaps or reduced liquidity. The research does not pinpoint any event that would directly cause a 5-day stale streak.

**Verdict Reflection:** The deterministic verdict of GENUINE with HIGH confidence (evidence score 11) seems reasonable given that the reported staleness aligns more with Yahoo's data and the currency regime supports occasional stale periods. However, the disagreement with Frankfurter introduces uncertainty. A moderate confidence might be more appropriate, as the source inconsistency is a significant caveat.

**Warnings:**
- Significant discrepancy between Frankfurter and Yahoo staleness metrics; the reported data may not be directly comparable.
- Missing records in both sources (6 for Frankfurter, 2 for Yahoo) could affect streak calculations.
- Web research findings are generic and do not provide precise event data for the staleness period.

*Generated by deepseek-chat*

## Charts

![Frankfurter vs Yahoo — USD/CNY](../images/USD_CNY_2026-06-14.png)

*Overlay of Frankfurter and Yahoo FX rate series for USD/CNY.*

![Shock Distribution — USD/CNY](../images/USD_CNY_2026-06-14_tail.png)

*Shock distribution histograms with P1/P99 thresholds and COB shock marker for USD/CNY.*

## Tail Exception Analysis (Supplementary)

| Metric | Frankfurter | Yahoo |
|--------|------------:|------:|
| Shock Days (n) | 172 | 176 |
| Mean Shock | 0.007199 | 0.008128 |
| Median Shock | 0.004800 | 0.004450 |
| P1 Threshold | 0.000000 | 0.000000 |
| P99 Threshold | 0.031651 | 0.056025 |

| COB Shock | 0.000000 | 0.000000 |
| Tail Event? | NO | NO |
