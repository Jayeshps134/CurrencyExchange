"""
Phase 5 — Tail Exception Detection Module.

Detects whether the COB (close-of-business) day price movement is a
statistical outlier compared to the historical distribution of daily
FX shocks.

Definition:
    shock[t] = abs(rate[t] - rate[t-1])

A tail exception is triggered when:
    COB_shock < P1  OR  COB_shock > P99

Where:
    P1  = 1st  percentile of historical shocks
    P99 = 99th percentile of historical shocks
"""

import numpy as np
import pandas as pd


def _parse_cobdate(cobdate: str) -> pd.Timestamp:
    """Convert a string cobdate to a pandas Timestamp for comparison."""
    return pd.Timestamp(cobdate)


def calculate_tailness(df: pd.DataFrame, cobdate: str) -> dict:
    """Compute tail exception metrics for a single source DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with ``"date"`` (datetime) and ``"rate"`` (float) columns.
    cobdate : str
        Close-of-business date in ``"yyyy-mm-dd"`` format.

    Returns
    -------
    dict
        Tail exception metrics with keys:

        - ``total_shock_days`` — number of daily shocks computed (len - 1)
        - ``mean_shock`` — mean absolute daily shock
        - ``median_shock`` — median absolute daily shock
        - ``std_shock`` — standard deviation of shocks
        - ``min_shock`` — minimum shock value
        - ``max_shock`` — maximum shock value
        - ``p1_threshold`` — 1st percentile shock value
        - ``p99_threshold`` — 99th percentile shock value
        - ``cob_shock`` — shock value on the COB date
        - ``cob_percentile`` — percentile rank of the COB shock
        - ``is_tail_event`` — True if COB shock is below P1 or above P99
        - ``tail_type`` — ``"below_p1"``, ``"above_p99"``, or ``"none"``
        - ``cob_zscore`` — number of standard deviations from the mean
        - ``cob_date_found`` — whether the COB date exists in the data

    All values are returned as plain Python types (float, int, bool, str)
    so the dict is immediately JSON-serializable.
    """
    # Default result for empty / edge-case DataFrames
    default = {
        "total_shock_days": 0,
        "mean_shock": 0.0,
        "median_shock": 0.0,
        "std_shock": 0.0,
        "min_shock": 0.0,
        "max_shock": 0.0,
        "p1_threshold": 0.0,
        "p99_threshold": 0.0,
        "cob_shock": 0.0,
        "cob_percentile": 0.0,
        "is_tail_event": False,
        "tail_type": "none",
        "cob_zscore": 0.0,
        "cob_date_found": False,
    }

    if df is None or df.empty:
        return dict(default)

    df = df.copy()

    # Ensure sorted by date
    if "date" in df.columns:
        df = df.sort_values("date").reset_index(drop=True)

    # Need at least 2 rows to compute a shock
    if len(df) < 2:
        return dict(default)

    # Compute daily shocks
    df["shock"] = (df["rate"] - df["rate"].shift(1)).abs()

    # Drop the first row (no prior day)
    shocks = df["shock"].dropna()
    total_shock_days = len(shocks)

    if total_shock_days == 0:
        return dict(default)

    # Basic statistics
    mean_shock = float(shocks.mean())
    median_shock = float(shocks.median())
    std_shock = float(shocks.std())
    min_shock = float(shocks.min())
    max_shock = float(shocks.max())

    # Percentile thresholds
    p1 = float(np.percentile(shocks, 1))
    p99 = float(np.percentile(shocks, 99))

    # COB date analysis
    cob_ts = _parse_cobdate(cobdate)
    cob_date_found = cob_ts in df["date"].values
    cob_shock = 0.0
    cob_percentile = 0.0
    is_tail_event = False
    tail_type = "none"
    cob_zscore = 0.0

    if cob_date_found:
        cob_row = df[df["date"] == cob_ts]
        if not cob_row.empty:
            cob_shock = float(cob_row["shock"].iloc[0])

            # Percentile rank of COB shock within all shocks
            cob_percentile = float(
                (shocks < cob_shock).sum() / total_shock_days * 100
            )

            # Z-score
            cob_zscore = (
                (cob_shock - mean_shock) / std_shock
                if std_shock > 0
                else 0.0
            )

            # Tail detection
            if cob_shock < p1:
                is_tail_event = True
                tail_type = "below_p1"
            elif cob_shock > p99:
                is_tail_event = True
                tail_type = "above_p99"

    return {
        "total_shock_days": total_shock_days,
        "mean_shock": mean_shock,
        "median_shock": median_shock,
        "std_shock": std_shock,
        "min_shock": min_shock,
        "max_shock": max_shock,
        "p1_threshold": p1,
        "p99_threshold": p99,
        "cob_shock": cob_shock,
        "cob_percentile": round(cob_percentile, 2),
        "is_tail_event": is_tail_event,
        "tail_type": tail_type,
        "cob_zscore": round(cob_zscore, 4),
        "cob_date_found": cob_date_found,
    }


# ---------------------------------------------------------------------------
# Tail Comparison — reported vs source metrics
# ---------------------------------------------------------------------------


def compare_tail_metrics(
    reported_daily_move: float,
    reported_upper_tail: float,
    reported_lower_tail: float,
    frankfurter_tail: dict,
    yahoo_tail: dict,
) -> dict:
    """Compare user-reported tail parameters against source-computed metrics.

    Parameters
    ----------
    reported_daily_move : float
        User-reported COB day shock magnitude.
    reported_upper_tail : float
        User-reported upper tail threshold (99th percentile).
    reported_lower_tail : float
        User-reported lower tail threshold (1st percentile).
    frankfurter_tail : dict
        Frankfurter tail metrics from ``calculate_tailness()``.
    yahoo_tail : dict
        Yahoo tail metrics from ``calculate_tailness()``.

    Returns
    -------
    dict
        Comparison dict with keys:

        - ``reported`` — reported metrics verbatim
        - ``frankfurter`` — source-computed metrics from Frankfurter
        - ``yahoo`` — source-computed metrics from Yahoo
        - ``deviations`` — absolute differences for each metric vs each source
    """
    return {
        "reported": {
            "daily_move": reported_daily_move,
            "upper_tail": reported_upper_tail,
            "lower_tail": reported_lower_tail,
        },
        "frankfurter": {
            "cob_shock": frankfurter_tail["cob_shock"],
            "p99_threshold": frankfurter_tail["p99_threshold"],
            "p1_threshold": frankfurter_tail["p1_threshold"],
        },
        "yahoo": {
            "cob_shock": yahoo_tail["cob_shock"],
            "p99_threshold": yahoo_tail["p99_threshold"],
            "p1_threshold": yahoo_tail["p1_threshold"],
        },
        "deviations": {
            "daily_move_diff_frankfurter": abs(
                reported_daily_move - frankfurter_tail["cob_shock"]
            ),
            "daily_move_diff_yahoo": abs(
                reported_daily_move - yahoo_tail["cob_shock"]
            ),
            "upper_tail_diff_frankfurter": abs(
                reported_upper_tail - frankfurter_tail["p99_threshold"]
            ),
            "upper_tail_diff_yahoo": abs(
                reported_upper_tail - yahoo_tail["p99_threshold"]
            ),
            "lower_tail_diff_frankfurter": abs(
                reported_lower_tail - frankfurter_tail["p1_threshold"]
            ),
            "lower_tail_diff_yahoo": abs(
                reported_lower_tail - yahoo_tail["p1_threshold"]
            ),
        },
    }


# ---------------------------------------------------------------------------
# Tail Verdict Engine
# ---------------------------------------------------------------------------

# Relative deviation thresholds (percentage)
TAIL_CLOSE_PCT = 15     # ≤ 15% relative diff → strong confirm
TAIL_MODERATE_PCT = 30   # ≤ 30% relative diff → partial confirm
TAIL_OVERRIDE_PCT = 50   # > 50% on BOTH sources → strong disagreement


def _compute_tail_support_score(
    comparison: dict,
) -> int:
    """Deterministic score for tail exception — higher is more supportive.

    Scoring breakdown (max 8):
    - daily_move matches Frankfurter cob_shock  (+2 close, +1 moderate)
    - daily_move matches Yahoo cob_shock        (+2 close, +1 moderate)
    - upper_tail matches Frankfurter P99        (+1)
    - upper_tail matches Yahoo P99              (+1)
    - lower_tail matches Frankfurter P1         (+1)
    - lower_tail matches Yahoo P1               (+1)
    """
    score = 0
    dev = comparison["deviations"]
    rep = comparison["reported"]
    frk = comparison["frankfurter"]
    yho = comparison["yahoo"]

    def _pct_off(reported: float, source: float) -> float:
        """Return the relative deviation as a percentage of max(|source|, 1e-12)."""
        denom = max(abs(source), 1e-12)
        return abs(reported - source) / denom * 100

    # Daily move vs Frankfurter
    pct = _pct_off(rep["daily_move"], frk["cob_shock"])
    if pct <= TAIL_CLOSE_PCT:
        score += 2
    elif pct <= TAIL_MODERATE_PCT:
        score += 1

    # Daily move vs Yahoo
    pct = _pct_off(rep["daily_move"], yho["cob_shock"])
    if pct <= TAIL_CLOSE_PCT:
        score += 2
    elif pct <= TAIL_MODERATE_PCT:
        score += 1

    # Upper tail (P99) vs Frankfurter
    if _pct_off(rep["upper_tail"], frk["p99_threshold"]) <= TAIL_MODERATE_PCT:
        score += 1

    # Upper tail (P99) vs Yahoo
    if _pct_off(rep["upper_tail"], yho["p99_threshold"]) <= TAIL_MODERATE_PCT:
        score += 1

    # Lower tail (P1) vs Frankfurter
    if _pct_off(rep["lower_tail"], frk["p1_threshold"]) <= TAIL_MODERATE_PCT:
        score += 1

    # Lower tail (P1) vs Yahoo
    if _pct_off(rep["lower_tail"], yho["p1_threshold"]) <= TAIL_MODERATE_PCT:
        score += 1

    return score


def evaluate_tail_verdict(
    comparison: dict,
) -> dict:
    """Determine a deterministic tail exception verdict.

    Parameters
    ----------
    comparison : dict
        Full comparison output from ``compare_tail_metrics()``.

    Returns
    -------
    dict with keys:
        - ``verdict`` — GENUINE / LIKELY GENUINE / INCONCLUSIVE /
                        LIKELY NON-GENUINE / NON-GENUINE
        - ``confidence`` — HIGH / MEDIUM / LOW
        - ``score`` — raw support score (int)
        - ``reason`` — human-readable explanation
    """
    score = _compute_tail_support_score(comparison)

    if score >= 6:
        verdict_str = "GENUINE"
        confidence = "HIGH"
        reason = (
            "Strong agreement between reported tail parameters and both "
            "data sources. The reported daily move, upper tail, and lower "
            "tail thresholds are closely matched by independently computed values."
        )
    elif score >= 4:
        verdict_str = "LIKELY GENUINE"
        confidence = "MEDIUM"
        reason = (
            "Most reported tail parameters align with source-computed values, "
            "with minor discrepancies in one or more metrics."
        )
    elif score == 3:
        verdict_str = "INCONCLUSIVE"
        confidence = "LOW"
        reason = (
            "Mixed evidence — some tail parameters match source data while "
            "others show significant deviations."
        )
    elif score >= 1:
        verdict_str = "LIKELY NON-GENUINE"
        confidence = "MEDIUM"
        reason = (
            "Reported tail parameters materially exceed or differ from "
            "observed source data for multiple metrics."
        )
    else:
        verdict_str = "NON-GENUINE"
        confidence = "HIGH"
        reason = (
            "No evidence supports the reported tail parameters — both sources "
            "disagree across all metrics (daily move, upper tail, lower tail)."
        )

    return {
        "verdict": verdict_str,
        "confidence": confidence,
        "score": score,
        "reason": reason,
    }


if __name__ == "__main__":
    # Quick self-test
    dates = pd.date_range("2026-01-01", periods=10, freq="D")
    rates = [1.0, 1.01, 1.0, 1.02, 1.0, 1.0, 1.0, 1.03, 1.0, 1.005]
    test_df = pd.DataFrame({"date": dates, "rate": rates})
    result = calculate_tailness(test_df, "2026-01-10")
    for k, v in result.items():
        print(f"{k}: {v}")
    print("---")
    # Quick comparison test
    from copy import deepcopy
    comp = compare_tail_metrics(
        daily_move=0.005,
        upper_tail=0.03,
        lower_tail=0.001,
        frankfurter_tail=result,
        yahoo_tail=result,
    )
    print("Comparison:")
    for k, v in comp.items():
        print(f"  {k}: {v}")
    print("---")
    verdict = evaluate_tail_verdict(comp, result, result)
    print("Verdict:", verdict)
