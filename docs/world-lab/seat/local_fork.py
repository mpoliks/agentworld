"""Post-settlement comparison for the scripted participant desk only."""
from copy import deepcopy
from html import escape
from types import SimpleNamespace
from forks import state, check_opening
from projection import matched
from serve import collect, validate


def run(opening,acts,expected=None):
    validate(acts)
    branch=deepcopy(opening)
    w=branch.w
    plans={n:(acts if n==branch.name else collect(view)) for n,view in branch.views.items()}
    order=list(plans)
    if expected is not None:
        check_opening(branch,expected,order)
    w.rng.shuffle(order)
    feedback=[]
    for n in order:
        for a in plans[n]:
            result=w.act(n,a) if a['do']!='wait' else 'Waited.'
            if n==branch.name:
                feedback.append(a['do']+' · '+result)
    w.end_day()
    branch.open_day(feedback)
    w.audit()
    return SimpleNamespace(game=branch),tuple(order)


def compare(opening,selected,opening_state):
    check_opening(opening,opening_state,opening.views)
    day,_,orders=selected.record
    if opening.w.day!=day or len(opening.views)!=8 or opening.name not in opening.views:
        raise ValueError('wrong opening')
    actual=[dict(a) for a in orders]
    check,sequence=run(opening,actual,opening_state)
    if state(check)!=state(selected):
        raise ValueError('selected history differs')
    rule=collect(deepcopy(opening.views[opening.name]))
    alternate,order=run(opening,rule,opening_state)
    matched(selected.game,alternate.game)
    if order!=sequence or (actual==rule and state(alternate)!=state(selected)):
        raise ValueError('inconsistent comparison')
    outcome=alternate.game.frames[-1]
    energy=outcome['energy']
    diff=round(100*energy)-round(100*selected.game.frames[-1]['energy'])
    out=['<details><summary>Hypothetical · What would the collector have done?</summary>',
         f'<p>Same day {day} opening, neighbor plans, turn order and weather. '
         'The first seat follows the collector rule here.</p>']
    if actual==rule:
        out.append('<p>Identical orders. The full settlement matched.</p>')
    out.append('<ol>')
    for command,result in zip(rule,outcome['feedback']):
        label=' '.join(str(v) for v in command.values())
        out.append(f'<li>{escape(label)} · {escape(result)}</li>')
    out.append(f'</ol><p>Ending position {outcome["at"]} · {energy:.2f} energy '
               f'({diff/100:+.2f} relative to your selected balance).</p>'
               '<p>One hypothetical day. Your recorded decisions remain unchanged.</p></details>')
    return ''.join(out)
