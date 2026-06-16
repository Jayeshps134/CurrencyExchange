# FX Spot Tail Exception Investigation

**Currency Pair:** USD/CNY
**Analysis Period:** 500 days
**Requested Window:** 2025-01-30 → 2026-06-14
**COB Date:** 2026-06-14

## Data Coverage

| Source | Requested Start | Actual Start | Actual End | Expected Days | Records | Missing |
|--------|-----------------|--------------|------------|--------------|---------|---------|
| Frankfurter | 2025-01-30 | 2025-01-30 | 2026-06-12 | 357 | 348 | 9 |
| Yahoo | 2025-01-30 | 2025-01-30 | 2026-06-12 | 357 | 353 | 4 |

## Reported Tail Parameters

| Metric | Value |
|--------|------:|
| Daily Move (COB shock) | 0.020000 |
| Upper Tail (P99 threshold) | 0.001000 |
| Lower Tail (P1 threshold) | 0.000100 |

## Source-Computed Tail Metrics

| Metric | Frankfurter | Yahoo |
|--------|------------:|------:|
| Shock Days (n) | 347 | 352 |
| Mean Shock | 0.007706 | 0.008063 |
| Median Shock | 0.005300 | 0.004400 |
| Std Dev Shock | 0.008128 | 0.010977 |
| Min Shock | 0.000000 | 0.000000 |
| Max Shock | 0.054200 | 0.088600 |
| P1 Threshold (lower tail) | 0.000000 | 0.000000 |
| P99 Threshold (upper tail) | 0.036518 | 0.054288 |
| COB Shock (daily move) | 0.000000 | 0.000000 |
| COB Percentile | 0.0th | 0.0th |
| COB Z-Score | 0.0 | 0.0 |
| Tail Event? | NO | NO |
| Tail Type | none | none |

## Tail Exception Comparison — Reported vs Sources

| Metric | Reported | Frankfurter | Yahoo |
|--------|---------:|------------:|------:|
| Daily Move (COB shock) | 0.020000 | 0.000000 | 0.000000 |
| Upper Tail (P99) | 0.001000 | 0.036518 | 0.054288 |
| Lower Tail (P1) | 0.000100 | 0.000000 | 0.000000 |

## Tail Deviations (Absolute Difference)

| Metric | vs Frankfurter | vs Yahoo |
|--------|---------------:|---------:|
| Daily Move | 0.020000 | 0.020000 |
| Upper Tail (P99) | 0.035518 | 0.053288 |
| Lower Tail (P1) | 0.000100 | 0.000100 |

## Tail Verdict

**NON-GENUINE** — Confidence: **HIGH**

Evidence Score: **0**

### Reasoning

No evidence supports the reported tail parameters — both sources disagree across all metrics (daily move, upper tail, lower tail).

### Tail Event Summary

Neither source detects a tail exception. The COB day shock is within normal historical bounds.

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

**Capital Controls (web):** We investigate the drivers of daily changes in the exchange value of the Chinese currency (CNY) since early 2016, when a new regime was introduced for setting the fix—the midpoint of the CNY’s daily t

**Central Bank Intervention (web):** USD to stabilize; JPY unresponsive to BOJ USD was the worst‑performing G10 currency as tariff threats and policy risk overwhelmed growth and rate support. Intervention fears briefly lifted JPY, but uncertainty around US trade policy continued to weigh on the dollar. Tactically, we turned positive on USD. | Economic growth and inflation forecasts for 2026 improved, supporting a constructive market outlook. Global central banks continue to ease policy, boosting liquidity and supporting diversified investment strategies. / Quote: Between January and March 2025, the PBOC adjusted its intervention patterns in response to Federal Reserve policy signals. This responsive approach demonstrates China’s commitment to managed flexibility within its currency framework. | Feb 2, 2026 ... “China's central bank [said] it will transfer more than 1 trillion ... 2025) then in the report for the fall of 2026. All the data ...

**Holiday Risk (web):** Track world holidays and market closings using our Holiday calendar.

**Recent Market Events:**
1. The USD/CNY exchange rate rose to 6.7617 on June 16, 2026, up 0.04% from the previous session. Over the past month, the Chinese Yuan has strengthened 0.55%, ...
2. Apr 8, 2026 ... ... USD/CNY during periods of heavy market speculation. In the last few ... 2025 through early 2026. The Iran war has quickly derailed this ...
3. Jan 7, 2026 ... In 2025, the Chinese yuan strengthened against the dollar by 4.3%, with USD/CNY moving from 7.2993 to 6.9880. In the year, the PBoC lowered ...

## Charts

![Frankfurter vs Yahoo — USD/CNY](../images/USD_CNY_2026-06-14.png)

*Overlay of Frankfurter and Yahoo FX rate series for USD/CNY.*

![Shock Distribution — USD/CNY](../images/USD_CNY_2026-06-14_tail.png)

*Shock distribution histograms with P1/P99 thresholds and COB shock marker for USD/CNY.*

## Tail Exception LLM Commentary

The COB day (2026-06-14) shows a shock value of exactly 0.000000 from both Frankfurter and Yahoo sources, placing it at the 0th percentile — well below the P1 threshold and indicating an exceptionally quiet day. However, neither source detects a tail exception because the shock is zero. The reported daily move of 0.020000 is inconsistent with the observed data, where the maximum shock in the series is 0.054200 (Frankfurter) and 0.088600 (Yahoo). The USD/CNY pair is under a managed float regime with strong central bank intervention, making zero-movement days possible but notable. The staleness investigation found the reported tail parameters non-genuine with high confidence, and this COB analysis reinforces that finding.

### Key Observations

- Both Frankfurter and Yahoo report a COB shock of exactly 0.000000, placing it at the 0th percentile.
- No tail exception is detected by either source; the COB shock is far below the P1 threshold (0.000000).
- The reported daily move of 0.020000 contradicts both sources, which show zero movement.
- USD/CNY is a managed float with strong central bank intervention, making zero-movement days possible but rare.
- The staleness investigation verdict (NON-GENUINE, high confidence) is fully supported by the COB data.

**Source Assessment:** Frankfurter and Yahoo agree completely: both indicate a COB shock of 0.000000, no tail exception, and consistent P1/P99 thresholds (Frankfurter P99=0.036518, Yahoo P99=0.054288). The shock difference is zero, showing perfect agreement. However, the reported daily move of 0.020000 is drastically different from both sources, indicating a data mismatch.

**Currency Context:** USD/CNY operates under a managed float regime with strong central bank intervention (PBoC). The currency is classified as exotic with potential capital controls. Zero-volatility days can occur due to fixing mechanisms or low liquidity, but they are unusual for a major pair. The absence of movement on the COB day aligns with a managed regime where the central bank may suppress volatility.

**Market Context:** Recent market events mention USD/CNY at 6.7617 on June 16, 2026, and a 0.55% strengthening over the past month. Web research indicates PBoC intervention patterns and managed flexibility. No specific major news on June 14 is highlighted, but the overall environment suggests a tightly controlled currency. The zero shock could reflect a fixing day or lack of market activity.

**Verdict Reflection:** The tail exception analysis aligns with the staleness verdict of NON-GENUINE. The reported tail parameters (daily move=0.020, upper tail=0.001) are not supported by either source, and the actual COB shock is zero. The staleness investigation had high confidence and evidence score 0, which is consistent with the complete mismatch between reported and observed metrics.

**Warnings:**
- The reported daily move (0.020000) does not match any source data; verify the source of the reported parameters.
- COB date (2026-06-14) is not found in either source's data, which may indicate a weekend or holiday, but the analysis records show end dates up to 2026-06-12.

*Generated by deepseek-chat*

## Staleness Snapshot (Supplementary)

| Metric | Frankfurter | Yahoo |
|--------|------------:|------:|
| Total Days | 348 | 353 |
| Stale Days | 7 | 68 |
| Staleness % | 2.01% | 19.26% |
| Longest Streak (days) | 1 | 9 |
| Current Streak (days) | 0 | 0 |
