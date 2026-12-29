"""OPEN1. Synthetic, three model seats. Keep observations and snapshots private."""
from copy import deepcopy
from open_opportunity import census

from serve import E, Sandbox, dist, validate
from scripts.swarm.native.sandbox import HEAR, REACH
from open_views import read


def status(w):
    return {n: dict(at=p.at, energy=p.has[E], awake=p.awake and not p.gone,
                    asleep=p.asleep, gone=p.gone, memory_chars=len(p.memory))
            for n, p in w.people.items()}


def reach(w, p, radius):
    return [q.name for q in w.living() if p is not q and dist(p.at, q.at) <= radius]


def advance(w, arm, ask):
    """One native day. Never advance on a partial batch of decisions."""
    if arm not in ('shared', 'intact', 'hidden') or w.programs or w.mind or w.judge:
        raise ValueError('unsupported world')
    day = w.day
    label = f'{arm}-{day:02d}'
    order = [p.name for p in w.awake()]
    before = status(w)
    access = census(w) if (day-1) % 6 == 0 else None
    pending = {n: (w.people[n].news, w.people[n].mail) for n in order}
    awake = set(order)
    audience = {n: [x for x in reach(w, w.people[n], HEAR) if x in awake] for n in order}
    actions = {}
    try:
        views = {n: read(w, n, arm == 'hidden') for n in order}
        for i, n in enumerate(w.people):
            if n not in views:
                continue
            acts = ask(f'{label}-{i}', views[n][0])
            validate(acts)
            if len(acts) != 3 or any(a['do'] not in
                                    {'move', 'gather', 'give', 'say', 'remember', 'wait'} for a in acts):
                raise ValueError('bad order')
            actions[n] = deepcopy(acts)
    except BaseException:
        for n in order:
            w.people[n].news, w.people[n].mail = pending[n]
        raise
    start = len(w.log)
    weather_before = deepcopy(w.trouble)
    results = {}
    w.rng.shuffle(order)
    for n in order:
        p = w.people[n]
        results[n] = []
        for act in actions[n]:
            item = dict(at=p.at, energy=p.has[E])
            if act['do'] in ('give', 'say'):
                item['within'] = reach(w, p, REACH if act['do'] == 'give' else HEAR)
            item['result'] = 'Waited.' if act['do'] == 'wait' else w.act(n, act)
            item['energy_delta'] = p.has[E] - item['energy']
            results[n].append(item)
    pre_upkeep = status(w)
    w.end_day()
    w.audit()
    events = deepcopy(w.log[start:])
    hidden = {n: views[n][1] for n in views}
    counts = dict(asked=len(actions), awake_next=len(w.awake()), hidden=sum(hidden.values()),
                  visible=sum(min(len(mail), 12) for _, mail in pending.values()) - sum(hidden.values()),
                  speech_attempts=sum(a['do'] == 'say' for acts in actions.values() for a in acts),
                  deliveries=sum(len(e['to']) for e in events if e['kind'] == 'say'),
                  transfers=sum(e['kind'] == 'give' for e in events))
    return dict(day=day, arm=arm, before=before, audience=audience, access=access,
                actions=actions, results=results, order=order, events=events,
                weather_before=weather_before, weather=deepcopy(w.trouble), hidden=hidden,
                pre_upkeep=pre_upkeep, after=status(w), counts=counts)


def run(ask, record, checkpoint=None):
    """Checkpoint labels identify the last settled day, before the next view."""
    def step(w, arm):
        label = f'{arm}-{w.day:02d}'
        row = advance(w, arm, ask)
        record(label, row)
        if checkpoint is not None:
            checkpoint(label, deepcopy(w))

    base = Sandbox(56201, people=3)
    for _ in range(6):
        step(base, 'shared')
    worlds = {key: deepcopy(base) for key in ('intact', 'hidden')}
    for day in range(7, 31):
        arms = ('intact', 'hidden') if day % 2 else ('hidden', 'intact')
        for arm in arms:
            if worlds[arm].day != day:
                raise ValueError('unmatched morning')
            step(worlds[arm], arm)
    return worlds
