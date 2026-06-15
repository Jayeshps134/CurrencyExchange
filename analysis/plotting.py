import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


def _compute_shocks(df):
    """Compute daily absolute shocks for a DataFrame.

    Returns (dates, shocks) arrays ready for plotting, or (None, None)
    if insufficient data.
    """
    if df is None or df.empty or len(df) < 2:
        return None, None
    d = df.copy().sort_values("date")
    shocks = d["rate"].diff().abs().dropna()
    # dates align with shocks (first date has no shock)
    dates = d["date"].iloc[1:]
    return dates.values, shocks.values


def plot_combined(
        frank_df,
        yahoo_df,
        pair,
        filename="images/single.png"
):
    """Overlay Frankfurter and Yahoo FX rate series on a single professional
    plot and save to PNG."""
    fig, ax = plt.subplots(figsize=(14, 6))
    fig.subplots_adjust(bottom=0.12)

    if not frank_df.empty:
        ax.plot(
            frank_df["date"],
            frank_df["rate"],
            color="#2563eb",
            linewidth=1.4,
            label="Frankfurter"
        )
    if not yahoo_df.empty:
        ax.plot(
            yahoo_df["date"],
            yahoo_df["rate"],
            color="#ea580c",
            linewidth=1.4,
            label="Yahoo Finance"
        )

    ax.set_title(
        f"FX Rate History — {pair}",
        fontsize=13,
        fontweight="bold",
        pad=10
    )
    ax.set_xlabel("Date", fontsize=10)
    ax.set_ylabel("Rate", fontsize=10)
    ax.grid(True, linestyle=":", alpha=0.4)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    ax.legend(loc="best", framealpha=0.8)

    fig.savefig(filename, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_tail_analysis(frank_df, yahoo_df, pair, cobdate, filename):
    """Generate a shock distribution histogram with P1/P99 thresholds and
    COB shock marker for both Frankfurter and Yahoo sources.

    Produces a 2-panel figure saved to PNG.
    """
    fig, (ax1, ax2) = plt.subplots(
        nrows=1, ncols=2, figsize=(14, 6), sharey=False
    )
    fig.subplots_adjust(bottom=0.12, wspace=0.25)

    sources = [
        ("Frankfurter", frank_df, ax1),
        ("Yahoo Finance", yahoo_df, ax2),
    ]

    for label, df, ax in sources:
        dates, shocks = _compute_shocks(df)

        if shocks is None or len(shocks) < 2:
            ax.text(
                0.5, 0.5, "Insufficient data",
                ha="center", va="center", transform=ax.transAxes,
                fontsize=12, color="gray", style="italic",
            )
            ax.set_title(f"{label} — Shock Distribution", fontsize=11, fontweight="bold")
            continue

        # Histogram of shocks
        ax.hist(shocks, bins=50, color="#94a3b8", edgecolor="none", alpha=0.7)

        # Percentile thresholds
        p1 = float(np.percentile(shocks, 1))
        p99 = float(np.percentile(shocks, 99))

        ax.axvline(p1, color="#ef4444", linestyle="--", linewidth=1.5,
                   label=f"P1 ({p1:.6f})")
        ax.axvline(p99, color="#ef4444", linestyle="--", linewidth=1.5,
                   label=f"P99 ({p99:.6f})")

        # COB shock marker
        cobdate_ts = pd.Timestamp(cobdate)
        cob_shock_val = None
        # Find the COB date in the original data to get its shock
        if df is not None and not df.empty:
            d_sorted = df.sort_values("date").reset_index(drop=True)
            d_sorted["shock"] = d_sorted["rate"].diff().abs()
            cob_match = d_sorted[d_sorted["date"] == cobdate_ts]
            if not cob_match.empty and not pd.isna(cob_match["shock"].iloc[0]):
                cob_shock_val = float(cob_match["shock"].iloc[0])
                ax.axvline(
                    cob_shock_val,
                    color="#2563eb",
                    linestyle="-",
                    linewidth=2.0,
                    label=f"COB shock ({cob_shock_val:.6f})",
                )

        # Log scale if extreme outliers
        if shocks.max() > 100 * np.median(shocks) + 1e-10:
            ax.set_xscale("log")
            ax.set_xlabel("Shock (log scale)", fontsize=9)
        else:
            ax.set_xlabel("Shock", fontsize=9)

        ax.set_ylabel("Frequency", fontsize=9)
        ax.set_title(f"{label} — Shock Distribution", fontsize=11, fontweight="bold")
        ax.grid(True, linestyle=":", alpha=0.3)
        ax.legend(fontsize=7, framealpha=0.8)

    fig.suptitle(
        f"Shock Distribution — {pair}  (COB: {cobdate})",
        fontsize=13, fontweight="bold", y=1.01,
    )

    fig.savefig(filename, dpi=150, bbox_inches="tight")
    plt.close(fig)