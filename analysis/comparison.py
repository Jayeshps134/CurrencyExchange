def compare_metrics(
        reported_stale_days,
        reported_longest_days,
        reported_current_days,
        frankfurter_metrics,
        yahoo_metrics):

    return {
        "reported": {
            "stale_days": reported_stale_days,
            "longest_days": reported_longest_days,
            "current_days": reported_current_days
        },
        "frankfurter": {
            "total_days": frankfurter_metrics["total_days"],
            "stale_days": frankfurter_metrics["stale_days"],
            "longest_days": frankfurter_metrics["longest_streak_days"],
            "current_days": frankfurter_metrics["current_streak_days"]
        },
        "yahoo": {
            "total_days": yahoo_metrics["total_days"],
            "stale_days": yahoo_metrics["stale_days"],
            "longest_days": yahoo_metrics["longest_streak_days"],
            "current_days": yahoo_metrics["current_streak_days"]
        },
        "deviations": {
            "staleness_diff_frankfurter_days":
                abs(reported_stale_days - frankfurter_metrics["stale_days"]),
            "staleness_diff_yahoo_days":
                abs(reported_stale_days - yahoo_metrics["stale_days"]),
            "longest_diff_frankfurter_days":
                abs(reported_longest_days - frankfurter_metrics["longest_streak_days"]),
            "longest_diff_yahoo_days":
                abs(reported_longest_days - yahoo_metrics["longest_streak_days"]),
            "current_diff_frankfurter_days":
                abs(reported_current_days - frankfurter_metrics["current_streak_days"]),
            "current_diff_yahoo_days":
                abs(reported_current_days - yahoo_metrics["current_streak_days"])
        }
    }
