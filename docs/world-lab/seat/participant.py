"""J26. Local scripted neighbors only. No operator endpoint."""
from copy import deepcopy
from html import escape
from local_map import render_map, STYLE
from integrated import Desk, PAGE, Plan, Session, service
from serve import E, dist
from scripts.swarm.native.sandbox import REACH


def recipients(view):
    if not view['awake'] or view['energy']<1:
        return {}
    return {f'give-{i}':p['name'] for i,p in enumerate(view['others'])
            if dist(view['at'],p['at'])<=REACH}


class LocalDay(Plan):
    def __init__(self,mode):
        if mode!='ok':
            raise ValueError('local only')
        self.game=Session()
        self.branch='local'
        self.opening_day=self.game.w.day
        self.approved=None

    def direct_plan(self):
        if self.choice in self.targets:
            return [dict(do='give',to=self.targets[self.choice],what=E,units=1)]
        return super().direct_plan()

    def preview(self):
        return self.opening_day

    def decide(self,ticket,*,allow):
        self.approved=self.direct_plan() if allow and ticket==self.opening_day else None


class Participant(Desk):
    day_type=LocalDay

    def prepare(self):
        super().prepare()
        self.day.targets=recipients(self.day.game.frames[-1])
        self.labels.update({k:f'Try giving {name} 1.00 energy'
                            for k,name in self.day.targets.items()})

    def resolve_day(self):
        plan=self.day.direct_plan()
        if self.day.approved!=plan:
            raise ValueError('unapproved plan')
        self.day.approved=None
        self.stage='stopped'
        selected=deepcopy(self.day.game)
        selected.advance(self.ticket,plan)
        selected.w.audit()
        self.day.game=selected
        self.stage='settled'

    def options(self):
        options=super().options()
        if self.stage=='approved':
            options['resolve']='Play this day'
        return options

    def render(self):
        d=self.day
        frame=d.game.frames[-1]
        opening='Inherited' if self.inherited else 'Genesis'
        out=[PAGE.replace("</style>",STYLE+"</style>"),'<p>Local participant rehearsal · Seven scripted neighbors · No language model</p>',
             f'<h2>{opening} · Morning {frame["day"]} · {escape(frame["name"])}</h2>']
        if self.stage=='settled' or self.previous:
            out.append('<p>Last action report · '+escape(' / '.join(frame['feedback']) or 'Waited.')+'</p>')
        out.append(render_map(frame,self.options()))
        out.append('<details open><summary>Local observation</summary><pre>'+escape(frame['view'])+'</pre></details>')
        if self.stage in ('review','approved'):
            label='Local collector' if d.choice=='delegate' else 'Manual choice'
            out.append(f'<h2>{label} · Day {self.ticket} only</h2><ol>')
            for act in d.direct_plan():
                item=(self.labels[d.choice] if d.choice in d.targets else
                      ' '.join(str(v) for v in act.values()))
                out.append('<li>'+escape(item)+'</li>')
            if not d.direct_plan():
                out.append('<li>Wait</li>')
            out.append('</ol>')
            if d.choice in d.targets:
                out.append(f'<p>One transfer only. Delivery fails if the recipient moves beyond '
                           f'{REACH} tiles before your turn. No agreement or repayment is implied.</p>')
            elif d.physical:
                out.append('<p>Gathering can cost energy even when the site is empty.</p>')
            out.append('<p>Approval can be revoked until you play the day.</p>')
        if self.stage=='settled':
            out.append('<p>Day settled. Approval expired.</p>' if self.options() else
                       '<p>Rehearsal complete. The world has no final day.</p>')
        elif self.stage in ('declined','revoked','stopped'):
            out.append('<p>No action committed this turn.</p>')
        if self.options():
            out.append(f'<form id="orders" method="post" action="/"><input type="hidden" name="token" value="{self.token}">')
            for key,label in self.options().items():
                out.append(f'<button name="choice" value="{escape(key)}">{escape(label)}</button>')
            out.append('</form>')
        return (''.join(out)+'</main></html>').encode()


if __name__=='__main__':
    with service(8775,two_days=True,desk_type=Participant) as server:
        print('http://'+server.host,flush=True)
        server.serve_forever()
