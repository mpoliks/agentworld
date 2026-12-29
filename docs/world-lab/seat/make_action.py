"""MAKE1. One fixed recipe using native fabrication and integer wear."""
import re
from math import isfinite
from serve import E, Sandbox, validate as base_validate
from scripts.swarm.native.sandbox import WEAR, MAKE, GATHER, No
from slots import action as base_action

RECIPE = dict(do='make', what='kit', to='1 metal, 2 stone', text='kit')
PARTS = {'metal': 100, 'stone': 200}


def _amount(n):
    return (type(n) in (int, float) and 0 < n <= 20 and
            n == round(100*n)/100)


def action(text):
    if type(text) is not str:
        raise ValueError('expected a slot string')
    m = re.fullmatch(r'make kit ([0-9]{1,2}(?:\.[0-9]{1,2})?)', text)
    if m:
        n = float(m.group(1))
        if not _amount(n):
            raise ValueError('kit amount outside 0.01 through 20.00')
        return dict(RECIPE, units=n)
    return base_action(text)


def _kit(x):
    return (type(x) is dict and _amount(x.get('units'))
            and x == dict(RECIPE, units=x['units']))


def validate(acts):
    if type(acts) is not list or len(acts) > 3:
        raise ValueError('expected at most three slots')
    for x in acts:
        if _kit(x):
            continue
        base_validate([x])
        if x['do'] == 'give' and (type(x.get('what')) is not str or
                                  x['what'].strip().lower().startswith('program') or
                                  type(x.get('units')) not in (int, float) or
                                  not isfinite(x['units']) or not isfinite(100*x['units'])):
            raise ValueError('invalid transfer')


def _productive(name, text, parts):
    return dict(helps='gather energy', good=5)


def _inert(name, text, parts):
    return dict(helps='gather energy', good=0)


class Productive(Sandbox):
    def __init__(self, seed, people=3, effective=True, floor=True):
        self.effective = effective
        self.floor = floor
        super().__init__(seed, people=people, judge=_productive if effective else _inert)

    def act(self, name, x):
        validate([x])
        if x['do'] == 'wait':
            return 'Waited.'
        return super().act(name, x)

    def do_make(self, p, x):
        if not _kit(x):
            raise No('only the fixed kit recipe is available')
        return super().do_make(p, x)

    def invent(self, p, name, text, per):
        if name != 'kit' or per != PARTS or text != 'kit' or self.designs:
            raise No('unsupported design')
        super().invent(p, name, text, per)

    def help(self, p, kind):
        if not self.floor and kind == 'gather energy' and p.has['kit'] >= WEAR:
            return self.designs['kit']['amount'], 'kit'
        return super().help(p, kind)

    def about(self, name):
        text = super().about(name)
        if not self.floor:
            text = text.replace('Who holds 1.00', 'Who holds 0.02')
        return text + ' Each eligible energy gather wears out 0.02 kit.'


def offline():
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert WEAR == 2
    for s in ('make kit 0', 'make kit -1', 'make kit 1.001', 'make kit 20.01',
              'make kit 1e1', 'make kit nan', 'make program 1', 'make kit 1 stone'):
        try:
            action(s)
        except ValueError:
            continue
        raise AssertionError(s)
    for bad in ([dict(RECIPE, units=True)], [dict(RECIPE, units=1, to='1 kit')],
                [dict(do='program')], [dict(do='run')], [dict(do='gather')]*4,
                [dict(RECIPE, units=1, code='')]):
        try:
            validate(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    validate([action('move 3,3'), action('make kit 0.01'), action('give Lio kit 1')])
    for n in range(1, 2001):
        validate([action(f'make kit {n/100:.2f}')])
    for floor in (True, False):
        for effective in (True, False):
            for n in (1, 2, 99, 100, 101, 2000):
                w = Productive(57123, effective=effective, floor=floor)
                p = next(iter(w.people.values()))
                p.at = next(at for at, site in w.sites.items() if site['what'] == E)
                w.sites[p.at]['left'] = 4000
                make = action(f'make kit {n/100:.2f}')
                w.act(p.name, make)
                assert not w.designs and not p.has['kit']
                w.bring(p, 'metal', n)
                w.bring(p, 'stone', 2*n)
                before = p.has[E]
                w.act(p.name, make)
                assert p.has['kit'] == n and not p.has['metal'] and not p.has['stone']
                assert p.has[E] == before-MAKE and p.works == 2
                assert w.designs['kit']['amount'] == 25*effective
                assert w.designs['kit']['from'] == PARTS
                for _ in range(2):
                    active = p.has['kit'] >= (100 if floor else WEAR)
                    energy, kit = p.has[E], p.has['kit']
                    w.act(p.name, action('gather'))
                    assert p.has[E] == energy-GATHER+300+75*active*effective
                    assert p.has['kit'] == kit-WEAR*active
                    w.audit()
                w.end_day()
                w.audit()
    print('2000 valid sizes, invalid orders blocked, 24 fabrication and wear cases passed')


if __name__ == '__main__':
    offline()
