"""Exploratory sensitivity after the primary audit. Recompute decisions and charges."""

import csv
import sys
from itertools import product
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from scripts.astra.orders_audit import SEEDS
from scripts.swarm.orders import game, page, players


def grid():
    for head, price, style in product(
        (0, 5, 10, 15, 20, 25), (game.CHEAP, game.DEAR), ("orders", "one", "jobs")
    ):
        with (
            patch.object(game, "HEAD", head),
            patch.object(page, "HEAD", head),
            patch.object(players, "HEAD", head),
        ):
            games = [players.play(n, price, True, style) for n in SEEDS]
            yield [
                head,
                price,
                style,
                mean(g.coin[game.BUYER] - game.START for g in games) / game.ROUNDS,
                mean(sum(g.coin.values()) - 4 * game.START for g in games) / game.ROUNDS,
            ]


if __name__ == "__main__":
    data = list(grid())
    with Path(sys.argv[1]).open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["fixed_words", "price", "strategy", "buyer", "all"])
        writer.writerows(data)
