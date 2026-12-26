"""Strict pooled advantage versus all regular direct degrees at fixed success .95."""

import sys
from pathlib import Path

from scripts.astra.claims_scale import SIZES, closed, write


def benefit(k):
    return closed(0.95, k, 0, 2)[0]


def margin(size, f, flat=False):
    pooled = benefit(size) - f - 0.01
    direct = max(benefit(k) - (k - 1) * f / 2 for k in range(1, size + 1))
    if flat:
        direct = max(direct, benefit(size) - f)
    return pooled - direct


def bounds(size):
    low, high = 0.0, 1.0
    for k in range(1, size + 1):
        gap = benefit(size) - 0.01 - benefit(k)
        slope = (k - 3) / 2
        if slope > 0:
            low = max(low, -gap / slope)
        elif slope < 0:
            high = min(high, -gap / slope)
        elif gap <= 0:
            return None, None
    return (low, high) if high > low else (None, None)


def draw(path):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FormatStrFormatter

    fig, ax = plt.subplots(figsize=(10, 5.5))
    fig.subplots_adjust(left=0.105, right=0.965, top=0.75, bottom=0.22)
    ink = "#182d42"
    teal = "#006e66"
    low, high = bounds(8)
    x = [j / 20000 for j in range(1001)]
    ax.axvspan(low, high, color="#daf3eb")
    ax.axhline(0, color=ink, lw=1)
    for flat, color in [(True, "#af492d"), (False, teal)]:
        ax.plot(x, [margin(8, f, flat) for f in x], color=color, lw=2.8, ls="--" if flat else "-")
    ax.text(
        0.01885, 0.005, "Pool wins against bilateral deals", ha="center", color=teal, weight="bold"
    )
    ax.text(
        0.021,
        -0.009,
        "Allow one multilateral agreement",
        color="#af492d",
        ha="center",
        weight="bold",
    )
    for v in low, high:
        ax.scatter(v, 0, s=38, color=teal, zorder=3)
        ax.text(v, -0.00165, f"{v:.5f}", ha="center", color=ink)
    ax.set(
        xlim=(0, 0.05),
        ylim=(-0.012, 0.0068),
        xlabel="Cost per agreement per task",
        ylabel="Risk-adjusted gain per producer",
    )
    ax.yaxis.set_major_formatter(FormatStrFormatter("%.3f"))
    ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.067, 0.915, "When does a clearing pool pay?", weight="bold", fontsize=21, color=ink)
    fig.text(
        0.067,
        0.85,
        "Eight producers share risk. Positive values favour the pool over the best direct arrangement.",
        color=ink,
        fontsize=12,
    )
    fig.text(
        0.067,
        0.045,
        "Scripted calculation. Success probability 0.95, independent outcomes, risk aversion 2, pool fee 0.01 per producer.",
        color=ink,
        fontsize=10,
    )
    fig.savefig(path, dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    write(
        path / "bounds.csv",
        [{"size": s, "lower": bounds(s)[0], "upper": bounds(s)[1]} for s in SIZES],
    )
    draw(path / "pool.png")
