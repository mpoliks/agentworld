"""Post-exploration diagnostic. Print paired whole-game shortfalls per agent-turn."""

from .game import POLICIES, TURNS, estimate, play


def gap(seed, arm, name):
    x = play(seed, arm, name)
    return (x["optimum"] - x["whole"]) / (8 * TURNS)


if __name__ == "__main__":
    print("SCRIPTED ONLY. Leave minus stay shortfall. Positive means worse after exit.")
    for name in POLICIES:
        print(
            name,
            estimate([gap(s, "leave", name) - gap(s, "stay", name) for s in range(820001, 820201)]),
        )
