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


if __name__ == "__main__":
    # Quick self-test
    dates = pd.date_range("2026-01-01", periods=10, freq="D")
    rates = [1.0, 1.01, 1.0, 1.02, 1.0, 1.0, 1.0, 1.03, 1.0, 1.005]
    test_df = pd.DataFrame({"date": dates, "rate": rates})
    result = calculate_tailness(test_df, "2026-01-10")
    for k, v in result.items():
        print(f"{k}: {v}")
