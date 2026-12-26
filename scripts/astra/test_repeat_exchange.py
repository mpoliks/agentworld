"""Cross-check authority using single-step recursion with a contract countdown."""

from itertools import product

import numpy as np
import pytest

from scripts.astra.delegation import COSTS, solve, static
from scripts.astra.repeat_exchange import Menu, counts, n
from scripts.swarm.transition.world import Bundle, Terms


def test_countdown():
    for c, curve, p in product(COSTS, ("learning", "constant", "hyperbolic"), (0.9, 0.98, 1)):
        z = np.arange(102)
        e = (
            0.4
            * {
                "learning": 2.0 ** (-z / 4),
                "constant": np.ones_like(z),
                "hyperbolic": 1 / (1 + z / 4),
            }[curve]
        )
        v = np.zeros((10, 102))
        tasks = np.zeros_like(v)
        direct = np.zeros(102)
        for t in range(1, 101):
            old = v.copy()
            old_q = tasks.copy()
            v[1:, :-1] = 0.98 + p * old[:-1, 1:]
            tasks[1:, :-1] = 1 + p * old_q[:-1, 1:]

            def best(f, e=e, p=p, c=c):
                return np.stack(
                    [(1 - e[:-1]) * (1 + p * f[1:]) + e[:-1] * p * f[:-1], 1 - c + p * f[1:]]
                )

            direct[:-1] = best(direct).max(axis=0)
            choices = best(old[0])
            pick = choices.argmax(axis=0)
            v[0, :-1] = choices.max(axis=0)
            tasks[0, :-1] = p * np.where(
                pick == 1, old_q[0, 1:], (1 - e[:-1]) * old_q[0, 1:] + e[:-1] * old_q[0, :-1]
            )
            if t >= 10:
                use = v[0, :-1] + 1e-10 < 0.98 - 1 + p * old[9, 1:]
                v[0, :-1] = np.where(use, 0.98 - 1 + p * old[9, 1:], v[0, :-1])
                tasks[0, :-1] = np.where(use, 1 + p * old_q[9, 1:], tasks[0, :-1])
            if t in (10, 40, 100):
                r = solve(t, c, curve, p)
                assert r.value == pytest.approx(v[0, 0])
                assert r.tasks == pytest.approx(tasks[0, 0])
                assert solve(t, c, curve, p, False).value == pytest.approx(direct[0])


def test_boundary():
    assert static(0, 100, 0.02, "learning", 0)["delegate"] == 0
    assert static(0, 40, 0.05, "learning", 1)["delegate"] == 1
    assert static(16, 40, 0.05, "learning", 1)["delegate"] == 0
    assert solve(100, 0, "learning", 1).value == 100


def test_opportunities():
    assert counts([(1, 1, 1), (2, 1, 0), (2, 0, 0)])["expected"] == 1.5
    w = Menu(1, n.SLOPE, n.EIGHT)
    for person in ("Ada", "Alma", "Abel", "Axel"):
        w.seats[person].hours = 30
    w.events.append((1, ("Ada", "Alma"), None, 1))

    def offer(boss, wage, times):
        return w.post(
            boss,
            Bundle(promise=(1, Terms(str(wage), 6, 41, 5), "wages")),
            Bundle(promise=(1, Terms("4", 2, 41, what="hours"), "work")),
            times,
            to=["Ada"],
        )

    a = offer("Alma", 20, 2)
    offer("Abel", 20, 1)
    offer("Axel", 0.01, 2)
    assert w.options("Ada", 1) == {"Alma": True, "Abel": False}
    assert w.options("Ada", 2) == {"Alma": True}
    assert w.offers[a].times == 2


def test_duration_analytic():
    import json
    from math import prod

    from scripts.astra.duration import evaluate

    for a, b in [(1, 1), (2, 2), (1, 3)]:
        row = evaluate(a, b, 0.2, "constant", "learn")
        first = json.loads(row["first_by_task"])
        assert len(first) == 1
        day = int(next(iter(first)))
        # Survival through the first day of delegation in a beta mixture.
        assert row["ever"] == pytest.approx(prod((a + j) / (a + b + j) for j in range(day - 1)))
        fixed = evaluate(a, b, 0.2, "constant", "constant")
        assert fixed["value"] == pytest.approx(solve(100, 0.2, "constant", a / (a + b)).value)
        frozen = evaluate(a, b, 0.2, "constant", "frozen")
        assert frozen["ever"] == 0 and frozen["value"] <= row["value"]
        assert evaluate(a, b, 0, "learning", "learn")["ever"] == 0
        assert evaluate(a, b, 0.2, "learning", "learn")["ever"] == 0


@pytest.mark.parametrize("first,known,meet", product(("Ada", "Abel"), ("Ada", "Abel"), (0, 5)))
def test_scripted_order(first, known, meet):
    """Offer visibility order crossed with a recent contact, all else fixed."""
    from dataclasses import replace

    from scripts.swarm.transition.players import Player

    w = Menu(1, n.SLOPE, n.EIGHT)
    # Isolated fixture. Remove incumbent work restrictions on the investor.
    w.open = {k: c for k, c in w.open.items() if not (c.by == "Alma" and c.terms.what == "hours")}
    w.events = []
    w.costs = replace(n.COSTS["own"], meet=meet)
    for person in ("Ada", "Abel", "Alma"):
        w.seats[person].hours = 30
        w.met.pop((frozenset(("Alma", person)), "hours"), None)
    w.met[frozenset(("Alma", known)), "hours"] = w.day
    w.events.append((1, ("Alma", known), None, 2))
    for boss in (first, "Abel" if first == "Ada" else "Ada"):
        w.post(
            boss,
            Bundle(promise=(1, Terms("20", 6, 41, 5), "wages")),
            Bundle(promise=(1, Terms("4", 2, 41, what="hours"), "work")),
            to=["Alma"],
        )
    assert w.options("Alma", 1) == {known: True, ("Abel" if known == "Ada" else "Ada"): False}
    Player(w, "Alma", n.STYLES["kept"]).job()
    assert [s[1] for s in w.signed.values()] == [first]
