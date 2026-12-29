"""J26. Local scripted neighbors only. No operator endpoint."""
from copy import deepcopy
from forks import state
import local_fork
from html import escape
from local_map import render_map, STYLE
from integrated import Desk, PAGE, Plan, Session, service
from serve import E, dist
from scripts.swarm.native.sandbox import REACH, HEAR, TALK

BROADCAST='I am here.'
SPEECH_COST=(TALK*len(BROADCAST)+99)//100
SPEECH_NOTE=(f'Broadcast to awake neighbors within {HEAR} tiles when you act. '
             f'Cost if delivered · {SPEECH_COST/100:.2f} energy. '
             '“Heard” counts deliveries. The collectors ignore messages and cannot reply.')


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
        if self.choice=='speak':
            return [dict(do='say',to='all',text=BROADCAST)]
        if self.choice in self.targets:
            return [dict(do='give',to=self.targets[self.choice],what=E,units=1)]
        return super().direct_plan()

    def preview(self):
        return self.opening_day

    def decision(self):
        return (self.opening_day,self.choice,
                tuple(tuple(sorted(a.items())) for a in self.direct_plan()))

    def decide(self,ticket,*,allow):
        self.approved=self.decision() if allow and ticket==self.opening_day else None


def replay(records,frames):
    if not 1<=len(records)<=7 or len(frames)!=len(records)+1:
        return '<p>Replay unavailable.</p>'
    heading='Your two decisions' if len(records)==2 else f'Selected decisions · {len(records)}'
    out=[f'<h2>{heading}</h2><p>Local replay · Energy changes include the night.</p>']
    for (day,choice,actions),start,end in zip(records,frames,frames[1:]):
        if (start['day']!=day or end['day']!=day+1 or start['name']!=end['name']
                or len(actions)!=len(end['feedback'])):
            return '<p>Replay unavailable.</p>'
        source='Delegated collector' if choice=='delegate' else 'Manual choice'
        delta=round(end['energy']*100)-round(start['energy']*100)
        out.append(f'<details><summary>Day {day} · {source} · {delta/100:+.2f} energy</summary>')
        out.append(f'<p>Morning {day} · {start["at"]} · {start["energy"]:.2f} energy</p>')
        out.append(render_map(start,{}))
        out.append('<ol>')
        for command,result in zip(actions,end['feedback']):
            a=dict(command)
            parts=[a.pop('do')]+[f'{k}={v}' for k,v in a.items()]
            out.append('<li><b>'+escape(' '.join(parts))+'</b><br>'+escape(result)+'</li>')
        if not actions:
            out.append('<li>Wait · No action issued.</li>')
        out.append(f'</ol><p>Morning {day+1} · {end["at"]} · {end["energy"]:.2f} energy</p></details>')
    return ''.join(out)


class Participant(Desk):
    day_type=LocalDay
    limit=2

    def start(self,inherited):
        self.records=[]
        super().start(inherited)

    def prepare(self):
        super().prepare()
        self.hypothetical=None
        self.day.targets=recipients(self.day.game.frames[-1])
        self.labels['speak']=f'Broadcast “{BROADCAST}”'
        self.labels.update({k:f'Try giving {name} 1.00 energy'
                            for k,name in self.day.targets.items()})

    def resolve_day(self):
        decision=self.day.decision()
        if self.day.approved!=decision or self.ticket!=decision[0]:
            raise ValueError('unapproved plan')
        self.day.approved=None
        self.stage='stopped'
        final=len(self.records)+1==self.limit and self.previous is not None
        opening_state=state(self.day) if final else None
        selected=deepcopy(self.day.game)
        selected.advance(self.ticket,[dict(a) for a in decision[2]])
        selected.w.audit()
        self.day.record=decision
        self.day.game=selected
        self.stage='settled'
        self.records.append(decision)
        if final and len(selected.views)==8:
            try:
                self.hypothetical=local_fork.compare(self.previous.game,self.day,opening_state)
            except (ValueError,AssertionError):
                self.hypothetical='<p>Hypothetical comparison unavailable.</p>'

    def options(self):
        options=super().options()
        if self.two_days and self.stage=='settled' and len(self.records)<self.limit and len(self.day.game.views)==8:
            options['next']='Continue from this settlement'
        if self.stage=='approved':
            options['resolve']='Play this day'
        return options

    def render(self):
        d=self.day
        frame=d.game.frames[-1]
        opening='Inherited' if self.inherited else 'Genesis'
        out=[PAGE.replace("</style>",STYLE+"</style>"),'<p>Local participant rehearsal · Seven scripted neighbors · No language model</p>',
             f'<h2>{opening} · Morning {frame["day"]} · {escape(frame["name"])}</h2>']
        if self.two_days:
            out.append(f'<p>Decisions completed · {len(self.records)} of {self.limit}</p>')
        if self.stage=='settled' or self.previous:
            out.append('<p>Last action report · '+escape(' / '.join(frame['feedback']) or 'Waited.')+'</p>')
        if any(record[1]=='speak' for record in self.records):
            out.append('<p>'+escape(SPEECH_NOTE)+'</p>')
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
            if d.choice=='speak' and not any(record[1]=='speak' for record in self.records):
                out.append('<p>'+escape(SPEECH_NOTE)+'</p>')
            elif d.choice in d.targets:
                out.append(f'<p>One transfer only. Delivery fails if the recipient moves beyond '
                           f'{REACH} tiles before your turn. No agreement or repayment is implied.</p>')
            elif d.physical:
                out.append('<p>Gathering can cost energy even when the site is empty.</p>')
            out.append('<p>Approval can be revoked until you play the day.</p>')
        if self.stage=='settled':
            out.append('<p>Day settled. Approval expired.</p>' if self.options() else
                       '<p>Rehearsal complete. The world has no final day.</p>')
            if not self.options() and self.two_days:
                if len(d.game.views)!=8:
                    out.append('<p>Stopped because the full roster is no longer awake.</p>')
                out.append(replay(self.records,d.game.frames[-(len(self.records)+1):]))
                if self.hypothetical:
                    out.append(self.hypothetical)
        elif self.stage in ('declined','revoked','stopped'):
            out.append('<p>No action committed this turn.</p>')
        if self.options():
            out.append(f'<form id="orders" method="post" action="/"><input type="hidden" name="token" value="{self.token}">')
            for key,label in self.options().items():
                out.append(f'<button name="choice" value="{escape(key)}">{escape(label)}</button>')
            out.append('</form>')
        return (''.join(out)+'</main></html>').encode()


class Week(Participant):
    limit=7


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--week',action='store_true',help='Allow seven decisions instead of two')
    week=parser.parse_args().week
    with service(8776 if week else 8775,two_days=True,desk_type=Week if week else Participant) as server:
        print('http://'+server.host,flush=True)
        server.serve_forever()
