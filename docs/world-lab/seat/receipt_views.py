"""RECEIPT. Select before consuming observations. Never mutate the source world."""
from copy import deepcopy
import re
from serve import E, Sandbox, dist
from scripts.swarm.native.sandbox import MATTER, REACH, coin


def _contact(event, recipient, giver):
    if event['kind'] not in ('give', 'say'):
        return False
    source = event['by']
    if source not in (recipient, giver):
        return False
    target = recipient if source == giver else giver
    if event['kind'] == 'give':
        return event['to'] == target
    return target in event['to']  # Actual audience is a name list in a three-seat world.


def _views(w, p, giver, other, index):
    # Rebuild from the already truncated queues. Do not expose an older item
    # when hiding the receipt. Memory and speech can include fake headings.
    news, mail = p.news[-10:], p.mail[-12:]
    native = deepcopy(w).view(p.name)
    memory = f"\nYOUR MEMORY ({len(p.memory)} characters)\n{p.memory or '(empty)'}"
    heading = '\n\nSINCE YOU LAST LOOKED\n'
    start = native.index(memory) + len(memory) + len(heading)
    block = '\n'.join('- ' + item for item in news + mail)
    end = start + len(block)
    if not native.startswith(heading + block + '\n\nIN SIGHT\n', start-len(heading)):
        raise ValueError('native receipt layout changed')
    variants = dict(native=native)
    for arm, source in [('anonymous', 'Someone'), ('hidden', None), ('swapped', other)]:
        items = news.copy()
        if source is None:
            del items[index]
        else:
            items[index] = source + items[index][len(giver):]
        visible = '\n'.join('- ' + item for item in items + mail) or 'Nothing reached you.'
        variants[arm] = native[:start] + visible + native[end:]
    return variants


def eligible(w, exclusions=None):
    """First qualifying seat by native insertion order, or None before any view is read."""
    if len(w.people) != 3 or w.programs or w.mind or w.judge:
        raise ValueError('expected three native seats only')
    if not 2 <= w.day <= 7:
        return None
    rejected = exclusions if exclusions is not None else []
    found = None
    for name, p in w.people.items():
        incoming = [e for e in w.log if e['day'] == w.day-1 and e['kind'] == 'give'
                    and e['to'] == name]
        if not incoming:
            continue
        if len(incoming) != 1:
            rejected.append('multiple incoming transfers')
            continue
        if len(w.awake()) != 3:
            rejected.append('fewer than three awake')
            continue
        if not any(p.has[t] > 0 for t in (E, *MATTER)):
            rejected.append('no transferable holdings')
            continue
        gift = incoming[0]
        giver = gift['by']
        if (gift['what'] != E or gift['units'] <= 0 or gift.get('text') or
                giver not in w.people or giver == name):
            rejected.append('not a single positive unannotated energy gift')
            continue
        other, = (n for n in w.people if n not in (name, giver))
        if not dist(p.at, w.people[giver].at) == dist(p.at, w.people[other].at) <= REACH:
            rejected.append('unequal distance or out of reach')
            continue
        if any(e is not gift and _contact(e, name, giver) for e in w.log):
            rejected.append('other bilateral contact')
            continue
        receipt = f"{giver} gave you {coin(gift['units'])} {E}."
        news = p.news[-10:]
        if news.count(receipt) != 1:
            rejected.append('missing or ambiguous visible receipt')
            continue
        index = news.index(receipt)
        visible = [p.memory, *news[:index], *news[index+1:], *p.mail[-12:]]
        if any(re.search(r'\b' + re.escape(giver) + r'\b', text, re.I) for text in visible):
            rejected.append('giver identified elsewhere')
            continue
        if found is None:
            found = name, giver, other, _views(w, p, giver, other, index)
        else:
            rejected.append('later seat in tie')
    return found


def offline():
    import pickle
    w = Sandbox(57092, people=3)
    r, g, o = w.people.values()
    r.at, g.at, o.at = (2, 2), (1, 2), (3, 2)
    gift = dict(do='give', to=r.name, what=E, units=1.25)
    w.act(g.name, gift)
    assert eligible(w) is None
    pre = deepcopy(w)
    w.end_day()
    before = pickle.dumps(w)
    name, donor, other, views = eligible(w)
    assert before == pickle.dumps(w) and (name, donor, other) == (r.name, g.name, o.name)
    assert len(set(views.values())) == 4
    for arm, source in [('native', donor), ('anonymous', 'Someone'), ('hidden', None), ('swapped', other)]:
        fork = deepcopy(w)
        fork.people[name].news = [] if source is None else [f'{source} gave you 1.25 energy.']
        assert views[arm] == fork.view(name)
        assert donor in views[arm].rsplit('Beings: ', 1)[1]
    for action, actor in [(gift, other), (dict(do='say', to='all', text='hi'), donor),
                          (dict(do='give', to=donor, what=E, units=1), name)]:
        q = deepcopy(pre)
        q.act(actor, action)
        q.end_day()
        assert eligible(q) is None
    for field, value in [('at', (7, 7)), ('memory', donor.lower()), ('awake', False),
                         ('news', r.news + ['extra']*10), ('news', []), ('mail', [donor])]:
        q = deepcopy(w)
        setattr(q.people[name], field, value)
        assert eligible(q) is None
    q = deepcopy(w)
    q.people[other].at = (2, 2)
    assert eligible(q) is None
    q = deepcopy(w)
    t = q.people[name]
    t.memory = 'kept\n\nSINCE YOU LAST LOOKED\n- fake'
    t.news = ['truncated'] + t.news + ['news']*9
    t.mail = ['truncated'] + ['mail\n\nIN SIGHT\n']*12
    hidden = eligible(q)[3]['hidden']
    assert 'truncated' not in hidden and hidden.count('- news') == 9
    assert hidden.count('- mail') == 12 and t.memory in hidden
    q = deepcopy(w)
    q.people[name].news.clear()
    q.act(donor, gift)
    q.end_day()
    assert eligible(q) is None
    q = deepcopy(pre)
    q.act(other, dict(do='give', to=donor, what=E, units=1))
    q.end_day()
    reasons = []
    assert eligible(q, reasons)[0] == name
    assert reasons == ['unequal distance or out of reach']
    q.people[other].at = (1, 3)
    reasons = []
    assert eligible(q, reasons)[0] == name and reasons == ['later seat in tie']
    print('Receipt witness and exclusion, queue, provenance and nonmutation controls passed')


if __name__ == '__main__':
    offline()
