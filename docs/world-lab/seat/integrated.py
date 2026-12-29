"""One local synthetic day. No text inputs or external services."""
from copy import deepcopy
from html import escape
from secrets import token_urlsafe
from preview import Handler, HTTPServer
from settlement import Day
from forks import check_opening
import harvest_trace
from projection import project, panel
from serve import E, collect, Session

OPTIONS={
    'choose':{'wait':'Wait','note':'Write a fixed note'},
    'review':{'decline':'Decline','approve':'Approve once','change':'Change plan'},
    'approved':{'revoke':'Revoke','resolve':'Deliver and resolve day'},
    'declined':{'change':'Choose again'},
    'revoked':{'change':'Choose again'},
    'settled':{},'stopped':{}
}
LABELS={'delegated':'Delegated collector','direct-fixture':'Manual fixture','mock':'Local mock','collector':'Collector script'}


def routes(view):
    plans={}
    for site in view['sites']:
        if site['what']!=E or site['left']<=0:
            continue
        x,y=site['at']
        target=f'{x},{y}'
        here=site['at']==view['at']
        acts=[] if here else [dict(do='move',to=target)]
        label='Gather here ×3' if here else 'Move toward '+target+' then gather ×2'
        plans[f'site-{x}-{y}']=(f"{label} · {site['left']:.2f} visible",
                               acts+[dict(do='gather') for _ in range(3-len(acts))])
    return plans


class Plan:
    choice=None
    attempts=None

    def maximum(self):
        return sum(a['do']=='gather' for a in self.routes[self.choice][1])

    def plan_label(self):
        return self.routes[self.choice][0].replace(f'×{self.maximum()}',f'×{self.attempts}')

    @property
    def direct_source(self):
        return 'delegated' if self.choice=='delegate' else 'direct-fixture'

    @property
    def physical(self):
        return self.choice=='delegate' or self.choice in self.routes

    def direct_plan(self):
        if self.choice=='delegate':
            return deepcopy(self.proposal)
        if self.choice=='wait':
            return []
        if self.choice=='note':
            return [dict(do='remember',text='new_direct_note')]
        if self.choice in self.routes:
            actions=self.routes[self.choice][1]
            return deepcopy(actions[:len(actions)-self.maximum()+self.attempts])
        raise ValueError('missing plan')


class ManualDay(Plan,Day):
    pass


def continuation(game, direct, order, weather, random_state, *, opening_state, fixed=None):
    """Only receives the synthetic copy and values. No desk or mock access."""
    w=game.w
    plans={n:(direct if n==game.name else collect(o)) for n,o in game.views.items()}
    if fixed is not None:
        seat,actions=fixed
        plans[seat]=deepcopy(actions)
    names=list(plans)
    check_opening(game,opening_state,names)
    w.rng.shuffle(names)
    if tuple(names)!=order:
        raise ValueError('execution order differs')
    for n in names:
        for act in plans[n]:
            if act['do']!='wait':
                w.act(n,act)
    w.end_day()
    w.audit()
    game.open_day([])
    if tuple(w.trouble)!=weather or w.rng.getstate()!=random_state:
        raise ValueError('unmatched conditions')
    return {n:p.has[E] for n,p in w.people.items()}


class Desk:
    day_type=ManualDay

    def __init__(self,mode='ok',*,two_days=False):
        self.two_days=two_days
        self.mode=mode
        self.start(False)

    def start(self,inherited):
        self.previous=None
        self.day=self.day_type(self.mode)
        self.inherited=inherited
        g=Session() if inherited else self.day.game
        self.original={n:p.has[E] for n,p in g.w.people.items()}
        self.original_surface=sum(s['left'] for s in g.w.sites.values() if s['what']==E)
        self.initial=sum(p.has[E] for p in g.w.people.values())
        if inherited:
            for day in range(1,5):
                g.advance(day,collect(g.views[g.name]))
                g.w.audit()
            if len(g.views)!=8:
                raise ValueError('incomplete inherited roster')
            self.day.game=g
            self.day.branch='inherited-four'
            self.day.opening_day=g.w.day
            if self.day_type is ManualDay:
                g.views[self.day.seat]['view']+='\ninvented_mail'
        self.prepare()

    def advance_selected(self):
        prior=self.day
        following=self.day_type(self.mode)
        following.game=deepcopy(prior.game)
        following.opening_day=prior.game.w.day
        following.branch=prior.branch+'-selected'
        self.previous=prior
        self.day=following
        self.prepare()

    def prepare(self):
        g=self.day.game
        self.location=g.views[g.name]['at']
        self.day.routes=routes(g.views[g.name])
        self.day.proposal=collect(g.views[g.name])
        self.labels={'delegate':'Review one-day collector rule',**OPTIONS['choose'],**{k:v[0] for k,v in self.day.routes.items()}}
        self.surface=sum(s['left'] for s in g.w.sites.values() if s['what']==E)
        self.token=token_urlsafe(24)
        self.stage='choose'
        self.comparison=None
        self.history=None
        self.waiting=None
        self.trace=None
        self.opening={n:p.has[E] for n,p in self.day.game.w.people.items()}
        self.ticket=self.day.preview()

    def options(self):
        options=OPTIONS[self.stage].copy()
        if self.stage=='choose':
            options.update(self.labels)
            if self.previous is None:
                options['switch']='Use Genesis' if self.inherited else 'Inherit four days'
        if (self.two_days and self.stage=='settled' and self.previous is None
                and len(self.day.game.views)==8):
            options['next']='Continue from this settlement'
        if self.stage=='review' and self.day.choice in self.day.routes:
            for n in range(1,self.day.maximum()+1):
                if n!=self.day.attempts:
                    options[f'count-{n}']=f'Change gather attempts to {n}'
        return options

    def choose(self,token,choice):
        if token!=self.token or choice not in self.options():
            raise ValueError('stale form')
        self.token=token_urlsafe(24)
        if choice=='next':
            self.advance_selected()
            return
        if choice=='switch':
            self.start(not self.inherited)
            return
        if choice=='resolve':
            self.resolve_day()
            return
        self.review_choice(choice)

    def resolve_day(self):
        control=deepcopy(self.day.game)
        control.token=token_urlsafe(24)
        direct=self.day.direct_plan()
        self.stage='stopped'
        try:
            self.day.settle(self.ticket)
        except (TimeoutError,ValueError):
            return
        self.stage='settled'
        w=self.day.game.w
        if self.day.physical:
            try:
                self.trace=harvest_trace.reconstruct(control,self.day,direct)
            except (ValueError,AssertionError):
                self.trace=None
            try:
                self.waiting=continuation(deepcopy(control),[],self.day.execution_order,
                                          tuple(w.trouble),w.rng.getstate(),
                                          opening_state=self.day.opening_state,
                                          fixed=(self.day.seat,self.day.mock_orders))
            except (ValueError,AssertionError):
                self.waiting=None
        try:
            self.comparison=continuation(control,direct,self.day.execution_order,
                                         tuple(w.trouble),w.rng.getstate(),
                                         opening_state=self.day.opening_state)
        except (ValueError,AssertionError):
            self.comparison=None
            return
        try:
            self.history=project(self.day.game,control,self.day.seat)
        except (ValueError,AssertionError):
            self.history=None
        return

    def review_choice(self,choice):
        self.day.decide(self.ticket,allow=choice=='approve')
        if choice.startswith('count-'):
            self.day.attempts=int(choice[-1])
            return
        if choice in self.labels:
            self.day.choice=choice
            self.day.attempts=self.day.maximum() if choice in self.day.routes else None
            self.stage='review'
        elif choice=='change':
            self.day.choice=None
            self.day.attempts=None
            self.stage='choose'
        else:
            self.stage={'approve':'approved','revoke':'revoked','decline':'declined'}[choice]

    def render(self):
        f=self.day
        opening='Inheritance' if self.inherited else 'Genesis'
        content=[f'<h2>{opening} · Morning {self.ticket.day}</h2>']
        if self.previous is not None:
            prior=self.previous
            name=prior.game.name
            balance=prior.game.w.people[name].has[E]/100
            feedback=' / '.join(prior.game.frames[-1]['feedback']) or 'Waited.'
            content.append(f'<h2>Day {prior.opening_day} receipt · {LABELS[prior.controllers[name]]}</h2>'
                           f'<p>{escape(feedback)} Closing energy {balance:.2f}.</p>'
                           '<p>Second playable day from the selected settlement. Earlier approval and '
                           'delegation have expired. Projections did not advance this world.</p>')
        elif self.inherited:
            content.append('<p>Eight collectors played four days. They passed on positions and supplies. '
                           'They wrote no memories. No transcript goes to the mock. The date and resources '
                           'changed together, so compare controllers within this opening only.</p>')
        content.append(f'<p>Observer summary · Group energy {self.initial/100:.2f} at creation, '
                       f'{sum(self.opening.values())/100:.2f} at opening. Surface energy {self.original_surface/100:.2f} → {self.surface/100:.2f}.</p>')
        content.append(f'<h2>Your seat · {escape(f.game.name)} at {self.location} at opening</h2>'
                       '<p>Stock is visible at dawn. A move may fall short. Gathering uses the spot you reach.</p>')
        if self.stage=='settled':
            content.append('<p>Action report · '+escape(' / '.join(f.game.frames[-1]['feedback']) or 'Waited.')+'</p>')
        if f.choice=='delegate' and self.stage in ('review','approved','settled'):
            orders=['Move toward '+a['to'] if a['do']=='move' else 'Gather' for a in f.direct_plan()]
            content.append('<h2>One-day delegation · '+escape(f.game.name)+'</h2>'
                           '<p>The local script picks the nearest visible energy site above 0.20. '
                           'Without one it heads toward the center. Only these orders apply today.</p><ol>'+
                           ''.join('<li>'+escape(order)+'</li>' for order in orders)+'</ol>')
            if self.stage=='settled':
                content.append('<p>Authority expired. The projection assumes your seat waits.</p>')
            else:
                content.append('<p>Approval covers these orders and one delivery to the mock. '
                               'You may revoke both before delivery. No later day is authorized.</p>')
        elif f.choice and f.choice!='delegate':
            label=f.plan_label() if f.choice in f.routes else self.labels[f.choice]
            content.append('<p>Your plan · '+label+'</p>')
            if f.choice in f.routes and self.stage=='review':
                content.append('<p>Set attempts before approval. Empty gathers can cost energy. '
                               'You cannot see results between attempts.</p>')
        if self.stage in ('review','approved'):
            marker='<p>invented_mail is a test marker, not a received message.</p>' if self.previous is None else ''
            content.append('<h2>Exact observation for the local mock</h2>'+marker+'<pre>'+
                           escape(self.ticket.body.decode())+'</pre>')
        messages={'choose':'Choose an invented action for the first seat.',
                  'review':'Nothing sent. Approve only this observation for this day.',
                  'approved':'Approved. You can still revoke before delivery.',
                  'declined':'Declined. No delivery or change to the world.',
                  'revoked':'Revoked. No delivery or change to the world.',
                  'stopped':'Stopped. No day committed. No repeat delivery.',
                  'settled':f'Day {self.ticket.day} settled. The balances include overnight costs.'}
        if self.previous is not None and self.stage=='stopped':
            messages['stopped']='Second day stopped. First settlement retained. No repeat delivery.'
        content.append('<p role="status">'+messages[self.stage]+'</p>')
        if self.options():
            content.append(f'<form method="post" action="/"><input type="hidden" name="token" value="{self.token}">')
            for k,v in self.options().items():
                content.append(f'<button name="choice" value="{k}">{v}</button>')
            content.append('</form>')
        if self.stage=='settled' and f.physical:
            content.append(harvest_trace.panel(self.trace))
            content.append('<h2>What if I had waited?</h2>')
            if self.waiting is None:
                content.append('<p>Waiting comparison unavailable.</p>')
            else:
                changes={n:f.game.w.people[n].has[E]-v for n,v in self.waiting.items()}
                own=changes[f.game.name]
                total=sum(changes.values())
                content.append('<p>Same mock orders. Closing energy after harvesting minus waiting, '
                               'including overnight costs. Remaining site stock is excluded.</p>'
                               f'<p>You <b>{own/100:+.2f}</b> · Others <b>{(total-own)/100:+.2f}</b> '
                               f'· All seats <b>{total/100:+.2f}</b></p>')
        extra=''
        if self.comparison is not None:
            extra='<th>Control</th>'
            content.append('<h2>One scripted comparison</h2><p>Selected and control show closing energy. '
                           'Only '+escape(f.seat)+' changes controller. In the control a collector acts '
                           'instead of the mock. Your choice, opening observations and turn order match.</p>')
        elif self.stage=='settled':
            content.append('<p>Control unavailable. The selected day remains settled.</p>')
        content.append('<div style="overflow:auto"><table><tr><th>Seat</th><th>Controller</th><th>Creation</th><th>Opening</th><th>Prior change</th><th>Selected</th>'+extra+'</tr>')
        for n,start in self.opening.items():
            first=f.direct_source if self.stage in ('review','approved') else 'direct-fixture'
            role=(first if n==f.game.name else 'mock' if n==f.seat else 'collector')
            end='—'
            if self.stage=='settled':
                role=f.controllers[n]
                end=f'{f.game.w.people[n].has[E]/100:.2f}'
            other='' if self.comparison is None else f'<td>{self.comparison[n]/100:.2f}</td>'
            content.append(f'<tr><td>{escape(n)}</td><td>{LABELS[role]}</td><td>{self.original[n]/100:.2f}</td><td>{start/100:.2f}</td><td>{(start-self.original[n])/100:+.2f}</td><td>{end}</td>{other}</tr>')
        content.append('</table></div>')
        if self.comparison is not None:
            content.append(panel(self.history))
        return (PAGE+'''<p>One manual or delegated choice, a mock neighbor and six scripted collectors. Nothing leaves this computer. No language model or live session.</p>'''+
                ''.join(content)+'</main></html>').encode()


PAGE='''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A day together · World Lab</title><style>
body{max-width:780px;margin:4vh auto;padding:0 4%;background:#102535;color:#edf8f7;font:17px/1.5 system-ui}
small,h2{color:#86e4ce;font-size:15px}h1{font:normal 42px Georgia;margin:.4em 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:16px;background:#193646;font:15px/1.5 monospace}
form{display:flex;flex-wrap:wrap;gap:12px}button{flex:1 1 165px;font:inherit;color:inherit;background:#173143;border:1px solid #86e4ce;border-radius:8px;padding:12px;cursor:pointer}
button:hover,button:focus-visible{background:#86e4ce;color:#102535}
table{width:100%;margin:24px 0;border-collapse:collapse;font-size:clamp(12px,3vw,16px);font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:7px 3px;border-bottom:1px solid #456478}
td:nth-child(n+3),th:nth-child(n+3){text-align:right}
</style><main><small>WORLD LAB　/　SYNTHETIC REHEARSAL</small><h1>A day together</h1>
'''


def service(port=0,mode='ok',*,two_days=False,desk_type=Desk):
    desk=desk_type(mode,two_days=two_days)
    server=HTTPServer(('127.0.0.1',port),Handler)
    server.host=f'127.0.0.1:{server.server_port}'
    server.review=desk
    return server


if __name__=='__main__':
    with service(8774,two_days=True) as server:
        print('http://'+server.host,flush=True)
        server.serve_forever()
