"""Upper bound for a stationary seat at fixed acquisition cost."""
from open2_paths import path, HOME
from open2_world import setup
from scripts.swarm.native.sandbox import dist


def harvest(x):
    return min(x, round(300*(0.25 + 0.75*min(1,x/3000))*100/100))


def bounds():
    for x in range(10000):
        assert 0 <= harvest(x+1)-harvest(x) <= 1
    rows = path(True, True)
    w = setup(56492, True, True)
    for i, site in enumerate(HOME):
        supply = 4500
        for day in rows[:-1]:
            w.day = day['day']
            bad = any(dist(site, at) <= r for at,r,_ in day['weather'])
            supply += round(330*((1-w.dearer)**w.day * w.season())*(0.1 if bad else 1))
        left = supply
        assert supply <= 10000
        for _ in range(14):
            left -= harvest(left)
        assert max(3900,3750,supply-left) < rows[-1]['seats'][i]['gross']
        print(i, supply, supply-left, rows[-1]['seats'][i]['gross'])


if __name__ == '__main__':
    bounds()
