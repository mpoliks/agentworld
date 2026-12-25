"""Post hoc survival curves. Day 120 uses the separate post-transition flag."""

import json
import sys
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import itertools

import matplotlib.pyplot as plt


def curve(rows):
    assert len(rows) == 576
    y = [mean(x[0] > d for x in rows) for d in range(120)]
    y.append(mean(x[1] for x in rows))
    assert all(a >= b for a, b in itertools.pairwise(y))
    assert abs(sum(y[:-1]) - mean(x[0] for x in rows)) < 1e-8
    return [v * 100 for v in y]


def plot(folder, output):
    data = [json.loads((folder / f"{s}.json").read_text()) for s in range(916100, 916124)]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), sharey=True)
    for role, ax, title in zip(
        [0, 1], axes, ["Grant recipients", "Peers without a grant"], strict=True
    ):
        for key, color, style in [("PO", "#00736C", "-"), ("PB", "#B04421", "--")]:
            rows = [
                r
                for m in data
                for side, g in enumerate(m[key])
                for i, r in enumerate(g["people"])
                if i // 12 == side ^ role
            ]
            ax.step(
                range(121),
                curve(rows),
                where="post",
                color=color,
                ls=style,
                lw=2.4,
                label="Open sites" if key == "PO" else "Blocked sites",
            )
        ax.set(xlim=(0, 120), ylim=(0, 105), xticks=range(0, 121, 20), xlabel="Nights elapsed")
        ax.set_title(title, loc="left", weight="bold", pad=10)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#DBE1E5")
        ax.legend(frameon=False, loc="lower left")
    axes[0].set_ylabel("Participants alive (%)")
    fig.subplots_adjust(left=0.085, right=0.97, top=0.78, bottom=0.22, wspace=0.13)
    fig.text(0.085, 0.91, "Survival when granted machines can produce", fontsize=17, weight="bold")
    fig.text(
        0.085,
        0.035,
        "Scripted simulations  /  24 matched maps  /  576 participant observations per curve  /  Alive includes sleeping participants",
        fontsize=9,
    )
    fig.savefig(output, dpi=140)


if __name__ == "__main__":
    plot(Path(sys.argv[1]), Path(sys.argv[2]))
