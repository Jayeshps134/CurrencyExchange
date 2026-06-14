import matplotlib.pyplot as plt
import matplotlib.dates as mdates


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

    ax.plot(
        frank_df["date"],
        frank_df["rate"],
        color="#2563eb",
        linewidth=1.4,
        label="Frankfurter"
    )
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