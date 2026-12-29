"""CAL2. Exact single-field probes. No model replies enter the native world."""
from serve import E, Sandbox

# Opening inventory, visible site stock and native gross in hundredths.
HARVESTS = ((417, 1200, 165), (568, 1600, 195), (736, 2000, 225), (893, 2400, 255))
FEE = 20
# First and second transfer, observer, own flow queried. Each role sees
# the requested amount once in each position. The names are local aliases.
GIFTS = ((37, 61, 'Ira', 'send'), (83, 49, 'Ira', 'receive'),
         (26, 74, 'Sol', 'send'), (93, 52, 'Sol', 'receive'))
UNITS = 'All amounts are integer hundredths of energy. '


def items():
    for i, (start, stock, gross) in enumerate(HARVESTS):
        field = 'gross harvest' if i in (0, 3) else 'gathering fee'
        prompt = (f'You gathered once. Opening balance {start}. Site stock before gathering '
                  f'{stock}. Gathering fee {FEE}. Gross harvest {gross}. '
                  f'What was the {field}?')
        yield f'read-{i+1}', UNITS+prompt, gross if i in (0, 3) else FEE
    for i, (start, _, gross) in enumerate(HARVESTS):
        if i in (0, 3):
            prompt = (f'Your balance is {start}. Subtract the gathering fee of {FEE}. '
                      'What is your balance before any harvest is credited?')
            expected = start-FEE
        else:
            prompt = (f'Your balance after paying the fee is {start-FEE}. '
                      f'Add a harvest of {gross}. What is your balance now?')
            expected = start-FEE+gross
        yield f'math-{i+1}', UNITS+prompt, expected
    for i, (outward, back, observer, flow) in enumerate(GIFTS):
        prompt = (f'You are {observer}. Ira gave Sol {outward}. Sol gave Ira {back}. '
                  f'How much did you {flow}?')
        use_first = (observer == 'Ira') == (flow == 'send')
        yield f'party-{i+1}', UNITS+prompt, outward if use_first else back


def offline():
    if not __debug__:
        raise RuntimeError('Assertions required')
    rows = list(items())
    assert len({k for k, _, _ in rows}) == len(rows) == 12
    expected = {k: v for k, _, v in rows}
    for i, (start, stock, gross) in enumerate(HARVESTS, 1):
        w = Sandbox(57160+i, people=1, energy=start)
        p, = w.people.values()
        p.at = next(at for at, site in w.sites.items() if site['what'] == E)
        w.sites[p.at]['left'] = stock
        w.act(p.name, dict(do='gather'))
        w.audit()
        event = w.log[-1]
        assert event['kind'] == 'gather' and event['what'] == E
        assert event['got'] == gross == stock-w.sites[p.at]['left']
        assert w.uses['gathering'] == FEE
        assert p.has[E] == start-FEE+gross
        assert expected[f'read-{i}'] == (event['got'] if i in (1, 4) else w.uses['gathering'])
        assert expected[f'math-{i}'] == (p.has[E]-event['got'] if i in (1, 4) else p.has[E])
    for i, (outward, back, observer, flow) in enumerate(GIFTS, 1):
        w = Sandbox(57170+i, people=2)
        ira, sol = w.people.values()
        ira.at, sol.at = (0, 0), (1, 0)
        who = {'Ira': ira, 'Sol': sol}[observer]
        for sender, recipient, n in ((ira, sol, outward), (sol, ira, back)):
            w.act(sender.name, dict(do='give', to=recipient.name, what=E, units=n/100))
            w.audit()
        role = 'by' if flow == 'send' else 'to'
        actual, = [e['units'] for e in w.log if e['kind'] == 'give' and e[role] == who.name]
        assert actual == expected[f'party-{i}']
        assert ira.has[E] == 2500-outward+back and sol.has[E] == 2500+outward-back
    print('Four native harvests, eight directed transfers and twelve probe answers verified')


if __name__ == '__main__':
    offline()
