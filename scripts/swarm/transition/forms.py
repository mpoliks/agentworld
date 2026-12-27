"""The same work, 8 hours a day for ten days, bought in different forms: what it takes of both sides, in hours of their time.
Offline, writes nothing. python -m scripts.swarm.transition.forms
"""

from scripts.swarm.transition import pair, seats
from scripts.swarm.transition.world import World


def fresh(costs):
    w = World(1, costs, pair.TWO, bond=10, local=True, stands=2, steady=True)
    w.take_over()
    for s in w.seats.values():
        s.hours += 500
        s.coin += 5000
        s.grain += 500
        s.voice += 0
    for a in ("Cyrus", "Clay"):
        for b in ("Cyrus", "Clay"):
            if a != b:
                for k in ("hours", "grain", "coin", "contracts"):
                    w.met[frozenset((a, b)), k] = w.day
    return w


def deal(w, give, want, times=1):
    b, s = w.seats["Cyrus"], w.seats["Clay"]
    h0 = b.hours + s.hours
    n = w.post("Cyrus", seats.read(give), seats.read(want), times=times) if "times" in World.post.__code__.co_varnames else w.post("Cyrus", seats.read(give), seats.read(want))
    w.take("Clay", n, times)
    e = w.log[-1]
    return h0 - (w.seats["Cyrus"].hours + w.seats["Clay"].hours), e["layer"]


for name in ("today", "words free", "words free, led 0.25"):
    c = pair.PLAYED[name]
    print("\n" + name, "directing 8 hours a day (2 lots):", round(c.direct * c.lead() * 4, 3), "h a day, on top of what else they direct")
    for what, give, want, n in (
        ("by the day, for coin", "4 coin", "8 hours", 10),
        ("by the day, for grain", "1 grain", "8 hours", 10),
        ("by the day, for a promise of coin", "promise 4 coin on day 3", "8 hours", 10),
        ("one-day promise of work, for coin", "4 coin", "promise 8 hours on day 2", 10),
        ("ten days, wages daily", "promise 4 coin from day 2 to 11", "promise 8 hours from day 2 to 11", 1),
        ("ten days, prepaid coin", "40 coin", "promise 8 hours from day 2 to 11", 1),
        ("ten days, prepaid grain", "10 grain", "promise 8 hours from day 2 to 11", 1),
    ):
        w = fresh(c)
        t, l = deal(w, give, want)
        led = (0 if want == "8 hours" else c.direct * c.lead() * 4 * 10) + (10 * c.collect * c.at("credit") if give.startswith("promise") else 0)
        print(f"  {what:36} {t * n:6.2f} h on the deals ({l}), {led:5.2f} h directing and collecting, {t * n + led:6.2f} in all")
