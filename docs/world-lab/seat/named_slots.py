"""Energy-only actions with separate direct addressing and local broadcast.

Names are syntactic. The engine resolves identity and range at execution.
No list of inhabitants is supplied through the schema.
"""
from serve import validate


def record(**fields):
    return dict(type='object', properties=fields, required=list(fields),
                additionalProperties=False)


def variant(name, **fields):
    return record(do=dict(type='string', enum=[name]), **fields)


WORD = dict(type='string')
NAME = dict(type='string', pattern='^[A-Za-z]+$',
            description='Name of one inhabitant, letters only.')
COORD = dict(type='integer', minimum=0, maximum=7)
OPTIONS = [
    variant('wait'),
    variant('gather'),
    variant('move', x=COORD, y=COORD),
    variant('give', recipient_name=NAME, resource=dict(type='string', enum=['energy']),
            hundredths=dict(type='integer', minimum=1, maximum=100000)),
    variant('remember', text=WORD),
    variant('say', recipient_name=NAME, text=WORD),
    variant('broadcast', text=WORD),
]
FIELDS = ('first', 'second', 'third')
SCHEMA = record(**{k: dict(anyOf=OPTIONS) for k in FIELDS})


def decode(a):
    if type(a) != dict:
        raise ValueError('object')
    options = [v for v in OPTIONS if a.get('do') in v['properties']['do']['enum']]
    if not options or set(a) != set(options[0]['required']):
        raise ValueError('shape')
    for k, f in options[0]['properties'].items():
        x = a[k]
        if f['type'] == 'integer':
            if type(x) != int or not f['minimum'] <= x <= f['maximum']:
                raise ValueError('range')
        elif (type(x) != str or not x.strip() or x.strip() != x
              or len(x) > 400 or x not in f.get('enum', [x])):
            raise ValueError('text')
    if 'recipient_name' in a:
        name = a['recipient_name']
        if (not name.isascii() or not name.isalpha() or
                name.lower() in {'all', 'everyone', 'anyone', 'ground'}):
            raise ValueError('name')
    if a['do'] == 'move':
        return dict(do='move', to=f"{a['x']},{a['y']}")
    if a['do'] == 'give':
        return dict(do='give', what=a['resource'], to=name, units=a['hundredths']/100)
    if a['do'] == 'say':
        return dict(do='say', to=name, text=a['text'])
    if a['do'] == 'broadcast':
        return dict(do='say', to='all', text=a['text'])
    return dict(a)


def parse(obj):
    if type(obj) != dict or set(obj) != set(FIELDS):
        raise ValueError('slots')
    acts = [decode(obj[k]) for k in FIELDS]
    validate(acts)
    return acts


def offline():
    from copy import deepcopy
    from serve import Sandbox
    from slots import action

    w = Sandbox(57804, people=4)
    a, b, c, d = w.people.values()
    a.at, b.at, c.at, d.at = (1, 1), (2, 1), (5, 1), (6, 1)
    w.sites[a.at] = dict(what='energy', left=4000, most=5000, deep=0, flow=90)
    give = dict(do='give', recipient_name=b.name, resource='energy', hundredths=117)
    say = dict(do='say', recipient_name=b.name, text='a b')
    broadcast = dict(do='broadcast', text='a b')
    wait = dict(do='wait')
    for obj, old in [
            (give, f'give {b.name} energy 1.17'),
            (dict(do='move', x=3, y=2), 'move 3,2'),
            (say, f'say {b.name} a b'),
            (broadcast, 'say all a b'),
            (dict(do='remember', text='123'), 'remember 123'),
            (dict(do='gather'), 'gather'),
            (wait, 'wait'),
            (dict(give, hundredths=99999), f'give {b.name} energy 999.99'),
            (dict(say, recipient_name=d.name), f'say {d.name} a b'),
            (dict(say, recipient_name='Missing'), 'say Missing a b')]:
        act = decode(obj)
        assert act == action(old)
        if act['do'] == 'wait':
            continue
        one, two = deepcopy(w), deepcopy(w)
        assert one.act(a.name, act) == two.act(a.name, action(old))
        one.audit()
        if obj in (say, broadcast):
            audience = {n for n, p in one.people.items() if p.mail}
            assert audience == ({b.name} if obj == say else {b.name, c.name})
        assert one.log == two.log and one.uses == two.uses
        assert all(one.view(n) == two.view(n) for n in one.people)
    assert parse(dict(first=give, second=say, third=broadcast)) == list(
        map(decode, (give, say, broadcast)))
    bad_names = ('', '3,1', 'A B', ' X', 'all', 'EVERYONE', 'AnyOne', 'Ground')
    invalid = [dict(x, recipient_name=n) for n in bad_names for x in (give, say)]
    invalid += [{k: v for k, v in give.items() if k != field} for field in give]
    invalid += [
        dict(give, hundredths=True), dict(give, hundredths=0), dict(give, hundredths=2.1),
        dict(give, resource='metal'), dict(do='run'), dict(do='wait', text='no'),
        dict(do='move', x=8, y=0), dict(do='say', to=b.name, text='a'),
        dict(broadcast, recipient_name=b.name), dict(broadcast, text='')]
    for bad in invalid:
        try:
            parse(dict(first=wait, second=bad, third=wait))
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == '__main__':
    offline()
