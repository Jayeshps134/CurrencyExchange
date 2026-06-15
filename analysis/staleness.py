import pandas as pd


def calculate_staleness(df):

    df = df.copy()

    total_days = len(df)

    if total_days == 0:
        return {
            "total_days": 0,
            "stale_days": 0,
            "staleness_pct": 0.0,
            "longest_streak_days": 0,
            "current_streak_days": 0,
            "longest_streak_pct": 0.0,
            "current_streak_pct": 0.0
        }

    df["previous"] = df["rate"].shift(1)

    df["is_stale"] = (
        df["rate"] == df["previous"]
    )

    stale_days = df["is_stale"].sum()

    staleness_pct = (
        stale_days / total_days
    ) * 100

    longest_streak = get_longest_streak(
        df["is_stale"].tolist()
    )

    current_streak = get_current_streak(
        df["is_stale"].tolist()
    )

    return {
        "total_days": total_days,
        "stale_days": stale_days,
        "staleness_pct": round(staleness_pct, 2),
        "longest_streak_days": longest_streak,
        "current_streak_days": current_streak,
        "longest_streak_pct":
            round(longest_streak / total_days * 100, 2),
        "current_streak_pct":
            round(current_streak / total_days * 100, 2)
    }


def get_longest_streak(values):

    longest = 0
    current = 0

    for v in values:

        if v:
            current += 1
            longest = max(longest, current)

        else:
            current = 0

    return longest


def get_current_streak(values):

    count = 0

    for v in reversed(values):

        if v:
            count += 1
        else:
            break

    return count