"""One local synthetic day. No text inputs or external services."""
from copy import deepcopy
from html import escape
from secrets import token_urlsafe
from preview import Handler, HTTPServer
from settlement import Day
from projection import project, panel
from serve import E, collect

OPTIONS={
    'choose':{'wait':'Wait','note':'Write a fixed note'},
    'review':{'decline':'Decline','approve':'Approve once','change':'Change plan'},
    'approved':{'revoke':'Revoke','resolve':'Deliver and resolve day'},
    'declined':{'change':'Choose again'},
    'revoked':{'change':'Choose again'},
    'settled':{},'stopped':{}
}
LABELS={'direct-fixture':'Manual fixture','mock':'Local mock','collector':'Collector script'}


class ManualDay(Day):
    choice=None

    def direct_plan(self):
        if self.choice=='wait':
            return []
        if self.choice=='note':
            return super().direct_plan()
        raise ValueError('missing plan')


def continuation(game, direct, order, weather, random_state):
    """Only receives the synthetic copy and values. No desk or mock access."""
    w=game.w
    plans={n:(direct if n==game.name else collect(o)) for n,o in game.views.items()}
    names=list(plans)
    w.rng.shuffle(names)
    if tuple(names)!=order:
        raise ValueError('execution order differs')
    for n in names:
        for act in plans[n]:
            w.act(n,act)
    w.end_day()
    w.audit()
    game.open_day([])
    if tuple(w.trouble)!=weather or w.rng.getstate()!=random_state:
        raise ValueError('unmatched conditions')
    return {n:p.has[E] for n,p in w.people.items()}


class Desk:
    def __init__(self,mode='ok'):
        self.day=ManualDay(mode)
        self.token=token_urlsafe(24)
        self.stage='choose'
        self.comparison=None
        self.history=None
        self.opening={n:p.has[E] for n,p in self.day.game.w.people.items()}
        self.ticket=self.day.preview()

    def choose(self,token,choice):
        if token!=self.token or choice not in OPTIONS[self.stage]:
            raise ValueError('stale form')
        self.token=token_urlsafe(24)
        if choice=='resolve':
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
            try:
                self.comparison=continuation(control,direct,self.day.execution_order,
                                             tuple(w.trouble),w.rng.getstate())
            except (ValueError,AssertionError):
                self.comparison=None
                return
            try:
                self.history=project(self.day.game,control,self.day.seat)
            except (ValueError,AssertionError):
                self.history=None
            return
        self.day.decide(self.ticket,allow=choice=='approve')
        if choice in ('wait','note'):
            self.day.choice=choice
            self.stage='review'
        elif choice=='change':
            self.day.choice=None
            self.stage='choose'
        else:
            self.stage={'approve':'approved','revoke':'revoked','decline':'declined'}[choice]

    def render(self):
        f=self.day
        content=[]
        if f.choice:
            content.append('<p>Your plan · '+OPTIONS['choose'][f.choice]+'</p>')
        if self.stage in ('review','approved'):
            content.append('<h2>Exact observation for the local mock</h2><pre>'+
                           escape(self.ticket.body.decode())+'</pre>')
        messages={'choose':'Choose an invented action for the first seat.',
                  'review':'Nothing sent. Approve only this observation for this day.',
                  'approved':'Approved. You can still revoke before delivery.',
                  'declined':'Declined. No delivery or change to the world.',
                  'revoked':'Revoked. No delivery or change to the world.',
                  'stopped':'Stopped. No day committed. No repeat delivery.',
                  'settled':'Day 1 settled. The balances include overnight costs.'}
        content.append('<p role="status">'+messages[self.stage]+'</p>')
        if OPTIONS[self.stage]:
            content.append(f'<form method="post" action="/"><input type="hidden" name="token" value="{self.token}">')
            for k,v in OPTIONS[self.stage].items():
                content.append(f'<button name="choice" value="{k}">{v}</button>')
            content.append('</form>')
        extra=''
        if self.comparison is not None:
            extra='<th>Control</th>'
            content.append('<h2>One scripted comparison</h2><p>Selected and control show closing energy. '
                           'Only '+escape(f.seat)+' changes controller. In the control a collector acts '
                           'instead of the mock. Your choice, opening observations and turn order match.</p>')
        elif self.stage=='settled':
            content.append('<p>Control unavailable. The selected day remains settled.</p>')
        content.append('<div style="overflow:auto"><table><tr><th>Seat</th><th>Controller</th><th>Opening</th><th>Selected</th>'+extra+'</tr>')
        for n,start in self.opening.items():
            role=('direct-fixture' if n==f.game.name else 'mock' if n==f.seat else 'collector')
            end='—'
            if self.stage=='settled':
                role=f.controllers[n]
                end=f'{f.game.w.people[n].has[E]/100:.2f}'
            other='' if self.comparison is None else f'<td>{self.comparison[n]/100:.2f}</td>'
            content.append(f'<tr><td>{escape(n)}</td><td>{LABELS[role]}</td><td>{start/100:.2f}</td><td>{end}</td>{other}</tr>')
        content.append('</table></div>')
        if self.comparison is not None:
            content.append(panel(self.history))
        return ('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>One day together · World Lab</title><style>
body{max-width:780px;margin:4vh auto;padding:0 4%;background:#102535;color:#edf8f7;font:17px/1.5 system-ui}
small,h2{color:#86e4ce;font-size:15px}h1{font:normal 42px Georgia;margin:.4em 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:16px;background:#193646;font:15px/1.5 monospace}
form{display:flex;flex-wrap:wrap;gap:12px}button{flex:1 1 165px;font:inherit;color:inherit;background:#173143;border:1px solid #86e4ce;border-radius:8px;padding:12px;cursor:pointer}
button:hover,button:focus-visible{background:#86e4ce;color:#102535}
table{width:100%;margin:24px 0;border-collapse:collapse;font-size:clamp(12px,3vw,16px);font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:7px 3px;border-bottom:1px solid #456478}
td:nth-child(n+3),th:nth-child(n+3){text-align:right}
</style><main><small>WORLD LAB　/　SYNTHETIC DAY 1</small><h1>One day together</h1>
<p>One manual choice, a mock neighbor and six scripted collectors. Nothing leaves this computer. No language model or live session.</p>'''+
                ''.join(content)+'</main></html>').encode()


def service(port=0,mode='ok'):
    desk=Desk(mode)
    server=HTTPServer(('127.0.0.1',port),Handler)
    server.host=f'127.0.0.1:{server.server_port}'
    server.review=desk
    return server


if __name__=='__main__':
    with service(8774) as server:
        print('http://'+server.host,flush=True)
        server.serve_forever()
