# FX Spot Staleness Investigation

**Currency Pair:** USD/EUR
**Analysis Period:** 500 days
**Requested Window:** 2025-01-30 → 2026-06-14
**COB Date:** 2026-06-14

## Data Coverage

| Source | Requested Start | Actual Start | Actual End | Expected Days | Records | Missing |
|--------|-----------------|--------------|------------|--------------|---------|---------|
| Frankfurter | 2025-01-30 | 2025-01-30 | 2026-06-12 | 357 | 348 | 9 |
| Yahoo | 2025-01-30 | 2025-01-30 | 2026-06-12 | 357 | 353 | 4 |

## Reported Metrics

| Metric | Days |
|--------|-----:|
| Total Stale Days | 13 |
| Longest Stale Streak | 1 |
| Current Stale Streak | 0 |

## Source Staleness Metrics

| Metric | Frankfurter | Yahoo |
|--------|------------:|------:|
| Total Days | 348 | 353 |
| Stale Days | 3 | 0 |
| Staleness % | 0.86% | 0.0% |
| Longest Streak (days) | 1 | 0 |
| Longest Streak % | 0.29% | 0.0% |
| Current Streak (days) | 0 | 0 |
| Current Streak % | 0.0% | 0.0% |

## Comparison — Reported vs Sources

| Metric | Reported | Frankfurter | Yahoo |
|--------|---------:|------------:|------:|
| Stale Days | 13 | 3 | 0 |
| Longest Streak | 1 | 1 | 0 |
| Current Streak | 0 | 0 | 0 |

## Deviations (Absolute Difference)

| Metric | vs Frankfurter | vs Yahoo |
|--------|---------------:|---------:|
| Stale Days | 10 days | 13 days |
| Longest Streak | 0 days | 1 days |
| Current Streak | 0 days | 0 days |

## Currency Intelligence

| Attribute | Value |
|-----------|-------|
| Currency Pair | USD/EUR |
| Regime | Floating |
| Liquidity | Major |
| Capital Controls | Fully convertible |
| Central Bank Intervention | Low / Market-driven |
| Holiday Risk | Low holiday impact |
| Notes | No special structural factors affecting staleness identified. |

## Web Research

**Regime (web):** 8 Fixed exchange rate regime versus capital control. 9 FIX Line: Trade-off between symmetry of shocks and integration.In doing so, the exchange rate between the currency and its peg does not change ba

**Capital Controls (web):** 8 Fixed exchange rate regime versus capital control. 9 FIX Line: Trade-off between symmetry of shocks and integration.In doing so, the exchange rate between the currency and its peg does not change ba

**Central Bank Intervention (web):** Apr 27, 2026 · The USD/JPY carry trade offers daily profits but faces the risk of sudden BoJ intervention. This 2026 playbook teaches you to profit from carry while navigating central bank moves, covering signals, tactics, and risk management. | Dec 10, 2025 · Economic growth and inflation forecasts for 2026 improved, supporting a constructive market outlook. Global central banks continue to ease policy, boosting liquidity and supporting diversified investment strategies. / Quote: The ECB Governing Council makes monetary policy for the Eurozone and the European Union, administers the foreign exchange reserves of EU member states, engages ... | Economist, Central Banker, Banker.In April 2023, the IMF launched their international central bank digital currency through their Digital Currency Monetary Authority, it will be called the Universal Monetary Unit, or Units for shorthand.

**Holiday Risk (web):** Trading Holidays Calendar. June 2026 Market Holidays.Follow our guide on how to read the economic calendar to get the most value from this trading resource, and check out the forex market hours to sta

**Recent Market Events:**
1. EUR/USD Forecast and News. EUR/USD attemps some consolidation below 1.1550.The EUR/USD is one of the most widely traded currency pairs in the Forex market, where the Euro serves as the base currency and the US Dollar as the counter currency.
2. EUR/USD - Euro US Dollar. Find the latest EUR USD news from around the world. The EUR is currently in use by over 320 million Europeans across the continent, thereby surpassing the USD and setting the record for the highest combined value of cash in circulation.
3. View live U.S. Dollar / Euro chart to track latest price changes. Trade ideas, forecasts and market news are at your disposal as well.

## Verdict

**NON-GENUINE** — Confidence: **HIGH**

Evidence Score: **3**

### Reasoning

Reported staleness exceeds both Frankfurter (10d diff) and Yahoo (13d diff) beyond the moderate threshold. No source support.

## LLM Investigation Commentary

The reported staleness exception for USD/EUR indicates 13 stale days, but both Frankfurter and Yahoo sources show far fewer (3 and 0 stale days, respectively). The deviations are large: 10 days vs Frankfurter and 13 days vs Yahoo, which is well beyond typical noise. Since USD/EUR is a highly liquid major pair with a floating regime, prolonged stale periods are unusual, and the source data provides no support for the reported figures. The longest streak reported (1 day) matches Yahoo's streak, but the total stale days mismatch is critical. Therefore, the reported staleness appears to be an error.

### Key Observations

- Reported 13 stale days far exceed Frankfurter's 3 and Yahoo's 0 stale days.
- Deviations of 10 days (Frankfurter) and 13 days (Yahoo) indicate no source support.
- USD/EUR is a major floating pair; prolonged staleness is not expected.
- Web research finds no market events that would cause extended staleness.
- The deterministic verdict (NON-GENUINE, HIGH confidence) aligns with the data.

**Source Assessment:** Strong disagreement between reported metrics and source data. Frankfurter shows only 3 stale days (0.86%), Yahoo shows 0 stale days. The reported 13 stale days exceed both sources by a wide margin, indicating the reported staleness is not supported.

**Currency Context:** USD/EUR is a freely floating major currency pair with high liquidity, no capital controls, and low central bank intervention. Such pairs do not naturally exhibit prolonged staleness streaks beyond a single day due to continuous trading and market-making activity. The reported staleness is inconsistent with the currency's characteristics.

**Market Context:** Web research indicates typical market conditions, with references to ECB policy, carry trades, and general forex activity. No specific events (e.g., holidays, interventions) during the period explain a prolonged staleness. The market context does not support the reported staleness.

**Verdict Reflection:** The deterministic verdict of NON-GENUINE with HIGH confidence aligns with the evidence. Source data does not support the reported staleness, and deviations are large. The verdict is justified.

**Warnings:**
- Frankfurter data has 9 missing records and Yahoo has 4 missing records; coverage gaps might affect staleness detection, but the reported deviation is too large to be explained by missing data.

*Generated by deepseek-chat*

## Charts

![Frankfurter vs Yahoo — USD/EUR](../images/USD_EUR_2026-06-14.png)

*Overlay of Frankfurter and Yahoo FX rate series for USD/EUR.*
