from typing import Dict, Any

from intelligence.currency_research import CurrencyIntelligence


# ---------------------------------------------------------------------------
# Thresholds (all in days)
# ---------------------------------------------------------------------------

CLOSE_DEVIATION = 3     # reported vs source staleness days ≤ 3 → strong confirm
MODERATE_DEVIATION = 7   # ≤ 7 → partial confirm

# ---------------------------------------------------------------------------
# Evidence scoring
# ---------------------------------------------------------------------------

def _compute_support_score(
        frank_dev: float,
        yahoo_dev: float,
        intelligence: CurrencyIntelligence
) -> int:
    """
    Deterministic score — higher means more evidence FOR the reported metric.
    """
    score = 0

    # ---- Source agreement ----

    if frank_dev <= CLOSE_DEVIATION:
        score += 2
    elif frank_dev <= MODERATE_DEVIATION:
        score += 1

    if yahoo_dev <= CLOSE_DEVIATION:
        score += 2
    elif yahoo_dev <= MODERATE_DEVIATION:
        score += 1

    # ---- Currency characteristics ----

    if intelligence.regime in ("Pegged", "Managed Peg", "Managed Float"):
        score += 2

    if intelligence.liquidity in ("Minor", "Exotic"):
        score += 1

    if intelligence.capital_controls not in ("Fully convertible",):  # any non-trivial controls
        score += 1

    if "frequent" in intelligence.central_bank_intervention.lower() or \
       "strong" in intelligence.central_bank_intervention.lower() or \
       "heavy" in intelligence.central_bank_intervention.lower():
        score += 1

    if "moderate" in intelligence.holiday_risk.lower() or \
       "high" in intelligence.holiday_risk.lower():
        score += 1

    # ---- Web search corroboration (Phase 3) ----
    # Conservative scoring — web results are supplementary, not authoritative

    if intelligence.web_regime is not None:
        score += 1  # web search found regime information

    if intelligence.web_cb_intervention is not None:
        score += 1  # web search found central bank intervention details

    if intelligence.web_events:
        score += 1  # web search found relevant market events

    return score


# ---------------------------------------------------------------------------
# Verdict mapping
# ---------------------------------------------------------------------------

def _map_verdict(score: int, frank_dev: float, yahoo_dev: float) -> Dict[str, Any]:

    # Both sources strongly disagree → override regardless of currency context
    if frank_dev > MODERATE_DEVIATION and yahoo_dev > MODERATE_DEVIATION:
        return {
            "verdict": "NON-GENUINE",
            "confidence": "HIGH",
            "reason": (
                f"Reported staleness exceeds both Frankfurter "
                f"({frank_dev:.0f}d diff) and Yahoo ({yahoo_dev:.0f}d diff) "
                f"beyond the moderate threshold. No source support."
            )
        }

    if score >= 6:
        return {
            "verdict": "GENUINE",
            "confidence": "HIGH",
            "reason": (
                "Strong agreement between reported metrics and multiple "
                "evidence sources (data + currency characteristics)."
            )
        }

    if score >= 4:
        return {
            "verdict": "LIKELY GENUINE",
            "confidence": "MEDIUM",
            "reason": (
                "Most evidence supports the reported staleness, though "
                "minor inconsistencies exist between data sources or "
                "currency context."
            )
        }

    if score == 3:
        return {
            "verdict": "INCONCLUSIVE",
            "confidence": "LOW",
            "reason": (
                "Mixed evidence — source data and currency characteristics "
                "neither strongly confirm nor refute the reported metrics."
            )
        }

    if score >= 1:
        return {
            "verdict": "LIKELY NON-GENUINE",
            "confidence": "MEDIUM",
            "reason": (
                "Reported metrics materially exceed observed source data, "
                "with limited supporting currency characteristics."
            )
        }

    return {
        "verdict": "NON-GENUINE",
        "confidence": "HIGH",
        "reason": (
            "No evidence supports the reported staleness — both sources "
            "disagree and no currency characteristics explain the deviation."
        )
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def evaluate_verdict(
        frank_deviation_days: float,
        yahoo_deviation_days: float,
        intelligence: CurrencyIntelligence
) -> Dict[str, Any]:
    """
    Deterministic verdict engine.

    Parameters
    ----------
    frank_deviation_days : float
        Absolute difference (reported staleness days − Frankfurter staleness days).
    yahoo_deviation_days : float
        Absolute difference (reported staleness days − Yahoo staleness days).
    intelligence : CurrencyIntelligence
        Pre-computed currency intelligence dataclass.

    Returns
    -------
    dict with keys:
        "verdict"     — GENUINE / LIKELY GENUINE / INCONCLUSIVE /
                        LIKELY NON-GENUINE / NON-GENUINE
        "confidence"  — HIGH / MEDIUM / LOW
        "score"       — raw support score (int)
        "reason"      — human-readable explanation
    """
    score = _compute_support_score(
        frank_deviation_days,
        yahoo_deviation_days,
        intelligence
    )

    result = _map_verdict(score, frank_deviation_days, yahoo_deviation_days)
    result["score"] = score

    return result


# ---------------------------------------------------------------------------
# Optional debug run
# ---------------------------------------------------------------------------

# if __name__ == "__main__":
#     from intelligence.currency_research import research_currency
#
#     ci = research_currency("USD", "INR")
#     v = evaluate_verdict(40.0, 50.0, ci)
#     print(v)
