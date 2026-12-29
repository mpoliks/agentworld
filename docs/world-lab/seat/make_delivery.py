"""Fixed delivery test. Energy and material amounts are in hundredths."""
from make_paths import Productive, SITES, SEED, E, orders, replenishment, action


def deliver(route, floor, forced=None):
    w = Productive(SEED, people=1, effective=route != 'zero', floor=floor)
    w.sites = {at:dict(what=k, left=4500, most=5000, deep=0, flow=330) for k,at in SITES.items()}
    p, = w.people.values()
    p.at = SITES[E]
    scheduled, weather = [], []
    gross = actual = potential = 0
    for d in range(1,41):
        assert p.awake and not p.gone
        morning = w.sites[SITES[E]]['left']
        if route != 'unaided' and d <= 2:
            commands = orders(route,d)
        else:
            commands = ['move 3,3'] if d == 3 and route != 'unaided' else []
            if (d in forced if forced is not None else morning >= 3000 and gross < 10500):
                scheduled.append(d)
                commands.append('gather')
        assert len(commands) <= 3
        for command in commands:
            a = action(command)
            w.act(p.name,a)
            e = w.log[-1]
            assert e['kind'] == a['do']
            if e['kind']=='gather' and e['what']==E:
                assert e['got'] == (375 if route=='kit' else 300)
                gross += e['got']
        g, h = replenishment(w)
        actual += g[E]
        potential += h[E]
        weather.append(tuple(w.trouble))
    stock = w.sites[SITES[E]]['left']
    assert stock == 4500 + actual - gross
    assert p.has[E] == 2500 + gross - w.used[E] and p.awake
    return dict(days=scheduled, gross=gross, close=p.has[E], stock=stock,
                adjusted=p.has[E]+stock, growth=actual, potential=potential,
                clipped=potential-actual, kit=p.has['kit']), weather


if __name__ == '__main__':
    base, ref = deliver('unaided', True)
    print('unaided', base)
    for floor in (True,False):
        kit, weather = deliver('kit',floor)
        inert, other = deliver('zero',floor,kit['days'])
        assert ref == weather == other
        print(floor,kit,inert)
    # Post hoc: test necessary prefix conditions without conditioning on a successful policy.
    w = Productive(SEED, people=1)
    w.sites = {at:dict(what=k, left=4500, most=5000, deep=0, flow=330) for k,at in SITES.items()}
    supply = [replenishment(w)[1][E] for _ in range(40)]
    ceiling = 4500 + sum(supply[:-1])
    for name, days, max_daily, count, yield_per_action in (
            ('kit', 2, 0, 28, 375), ('unaided', 12, 300, 35, 300)):
        spill = max(0, sum(supply[:days])-500-days*max_daily)
        required = (count-1)*yield_per_action+3000
        print(name, ceiling, spill, required)
        assert ceiling-spill < required
