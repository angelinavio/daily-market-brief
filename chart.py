"""
Generates a simple horizontal bar chart of today's % price change across
your indices and watchlist tickers, built directly from real Finnhub
numbers (never from anything Claude writes). Returns PNG image bytes, or
None if there's no market data to chart, so it can be embedded directly
in the email - no external image hosting needed.

Run directly (python3 chart.py) to save a preview PNG to chart_preview.png.
"""

import io

import matplotlib

matplotlib.use("Agg")  # no display needed, just render to bytes
import matplotlib.pyplot as plt

MAX_CHART_BARS = 20
POSITIVE_COLOR = "#0E9F6E"
NEGATIVE_COLOR = "#DC2626"
TEXT_COLOR = "#374151"
LABEL_COLOR = "#111827"
ZERO_LINE_COLOR = "#9CA3AF"


def generate_market_chart(market_data: dict) -> bytes | None:
    indices = market_data.get("indices", {})
    watchlist = market_data.get("watchlist", {})

    # Skip watchlist entries that track the same underlying data_symbol as
    # an index already shown (e.g. a CFD watchlist item that maps to the
    # same ETF proxy as "S&P 500") - avoids showing the identical bar twice.
    index_data_symbols = {q.get("data_symbol") for q in indices.values()}
    deduped_watchlist = {
        symbol: q
        for symbol, q in watchlist.items()
        if q.get("data_symbol") not in index_data_symbols
    }

    combined = {}
    combined.update(indices)
    combined.update(deduped_watchlist)

    if not combined:
        return None

    items = sorted(combined.items(), key=lambda kv: kv[1]["percent_change"], reverse=True)
    items = items[:MAX_CHART_BARS]

    labels = [symbol for symbol, _ in items]
    changes = [data["percent_change"] for _, data in items]
    colors = [POSITIVE_COLOR if c >= 0 else NEGATIVE_COLOR for c in changes]

    height = max(2.2, 0.42 * len(items) + 0.6)
    fig, ax = plt.subplots(figsize=(6.4, height), dpi=200)

    y_pos = range(len(items))
    bars = ax.barh(y_pos, changes, color=colors, height=0.62, zorder=3)

    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(labels, fontsize=11, color=LABEL_COLOR, fontfamily="monospace")
    ax.invert_yaxis()  # biggest gainer at top

    ax.axvline(0, color=ZERO_LINE_COLOR, linewidth=0.8, zorder=2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(left=False, bottom=False, labelbottom=False)
    ax.set_xticks([])

    max_abs = max(abs(c) for c in changes) or 1.0
    ax.set_xlim(-max_abs * 1.35, max_abs * 1.35)

    for bar, change in zip(bars, changes):
        label = f"{change:+.1f}%"
        x = bar.get_width()
        align = "left" if x >= 0 else "right"
        offset = max_abs * 0.03
        ax.text(
            x + (offset if x >= 0 else -offset),
            bar.get_y() + bar.get_height() / 2,
            label,
            va="center",
            ha=align,
            fontsize=10.5,
            color=TEXT_COLOR,
            fontfamily="monospace",
        )

    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    plt.tight_layout(pad=0.6)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return buf.read()


if __name__ == "__main__":
    from fetch_market_data import get_market_data

    data = get_market_data()
    png_bytes = generate_market_chart(data)
    if png_bytes:
        with open("chart_preview.png", "wb") as f:
            f.write(png_bytes)
        print(f"Wrote {len(png_bytes)} bytes to chart_preview.png")
    else:
        print("No market data available - chart not generated.")
