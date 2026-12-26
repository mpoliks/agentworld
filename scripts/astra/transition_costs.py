"""Private employer ledger, one local three-lot deal. No added world events."""

from scripts.swarm.transition.pair import BOND, COSTS, TWO, World
from scripts.swarm.transition.world import Bundle, Terms


def ledger(costs, job, known=True):
    w = World(981301, costs, TWO, bond=BOND, local=True, stands=2, steady=True)
    farm, worker = "Cleo", "Cato"
    w.take_over()
    start = w.day + 1
    end = start + BOND - 1
    if job:
        give = Bundle(promise=(1.0, Terms("10.000", start + 4, end, 5), "wages"))
        want = Bundle(promise=(1.0, Terms("4", start, end, what="hours"), "work"))
        times = 3
    else:
        give, want, times = Bundle(coin=1.0), Bundle(hours=2.0), 6
    if known:
        w.met[frozenset((farm, worker)), "hours"] = w.day
    before = w.seats[farm].hours
    tries = w.tries.copy()
    n = w.post(farm, give, want, times)
    o = w.offers[n]
    lots = w.lots(o, times)
    fee = w.price_of(worker, o, times)[1]
    w.take(worker, n, times)
    actual = before - w.seats[farm].hours + (0 if job else 12)
    estimate = costs.at("hours") * (costs.post + (lots + 2 * int(job)) * costs.sign)
    return {
        "known": known,
        "job": job,
        "lots": lots,
        "quote": fee,
        "estimated": estimate,
        "actual": round(actual, 9),
        "farm_tries": w.tries[farm] - tries[farm],
        "worker_tries": w.tries[worker] - tries[worker],
    }


if __name__ == "__main__":
    for name, c in COSTS.items():
        for job in (False, True):
            for known in (True, False):
                print(name, ledger(c, job, known))
