"""Reproduce A2 and D1 with Python 3."""
from itertools import product
from random import Random
from statistics import mean, stdev


def options(p, q, d):
    wait = d * (2 + q * (6*p - 2))
    outside = max(2, wait)
    return wait > 2, 6*p - outside - 2, min(3*p - outside, 3*p - 2)


def ci(values):
    m = mean(values)
    h = 1.96 * stdev(values) / len(values)**.5
    return f"{m:.4f} [{m-h:.4f},{m+h:.4f}]"


def draws(seed):
    rng = Random(seed)
    return [(rng.random(), rng.random()) for _ in range(64)]


def physical(sample, p, q, save):
    delta = []
    for route, weather in sample:
        cargo = 6 * (weather < p)
        outside = 2 + (cargo if save and route < q else 2)
        assert cargo == 2 * (cargo // 2)
        delta.append(cargo - outside)
    return mean(delta), mean(x < 0 for x in delta)


def delegation(c, n):
    return dict(solo=4, public=6*.75, renew=6*.9-c, report=6*.9-c-1/n,
                delegate=6*.9-1/n, automated=6*.9-1/n)


if __name__ == "__main__":
    assert options(.85, 1, .9)[1] < 0
    assert abs(options(2/3, 0, 1)[2]) < 1e-12
    samples = [draws(i) for i in range(52000, 52256)]
    print("A2  d  p  persistence  save  joint surplus  min gain at 3  both accept V=0/2/4")
    for d, p, q in product((.75, .9, 1), (.35, .85), (0, .25, .5, .75, 1)):
        save, joint, gain = options(p, q, d)
        # V is next-period value. Break ties in favor of repaying.
        accept = ''.join('Y' if gain > 0 and d*v >= 3 else 'N' for v in (0, 2, 4))
        assert accept[0] == 'N'
        print(d, p, q, int(save), f"{joint:.4f} {gain:.4f}", accept)
        if d == .9:
            delta, loss = zip(*(physical(s, p, q, save) for s in samples))
            expected = 6*p - 4 - (q*(6*p-2) if save else 0)
            print("  forced split vs outside, physical exact", round(expected, 4),
                  "sample", ci(delta), "joint loss fraction", ci(loss))
    print("D1  cost  spell  solo  public  renew  report  delegate  automated  best")
    for cost, n in product((0, .1, .5), (1, 4, 16)):
        pay = delegation(cost, n)
        assert pay['automated'] == pay['delegate']
        print(cost, n, *(f"{v:.4f}" for v in pay.values()),
              ','.join(k for k, v in pay.items() if v == max(pay.values())))
