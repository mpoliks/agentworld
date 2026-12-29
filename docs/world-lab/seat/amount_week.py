"""Opt-in local amount selection before review. No external delivery."""
from secrets import token_urlsafe
from forks import state
from participant import Participant, LocalDay, E, REACH, dist
from reviewed_week import ReviewedWeek


class AmountDay(LocalDay):
    cents = None

    def direct_plan(self):
        if self.choice in self.targets:
            return [dict(do='give', to=self.targets[self.choice], what=E, units=self.cents/100)]
        return super().direct_plan()


class AmountWeek(ReviewedWeek):
    day_type = AmountDay

    def prepare(self):
        Participant.prepare(self)
        for key in self.day.targets:
            self.labels.pop(key)
        self.day.targets = {}
        self.day.cents = None
        self._initial = state(self.day)
        self._bound = None
        self._frozen = self._menu()

    def _near(self):
        f = self.day.game.frames[-1]
        return {f'give-{i}':p['name'] for i,p in enumerate(f['others'])
                if f['awake'] and dist(f['at'],p['at'])<=REACH}

    def _limit(self):
        return min(100,round(self.day.game.frames[-1]['energy']*100)) if self._near() else 0

    def _menu(self):
        return (self.day.cents,)+super()._menu()

    def choose(self,token,choice):
        if not choice.startswith('amount-'):
            return super().choose(token,choice)
        if self.stage!='choose' or token!=self.token:
            raise ValueError('stale amount')
        self._verify()
        amounts = {f'amount-{n}':n for n in range(1,self._limit()+1)}
        if choice not in amounts:
            raise ValueError('invalid amount')
        self.token = token_urlsafe(24)
        self.day.cents = amounts[choice]
        self.day.targets = self._near()
        for k,name in self.day.targets.items():
            self.labels[k]=f'Try giving {name} {self.day.cents/100:.2f} energy'
        self._frozen = self._menu()

    def render(self):
        html = super().render().decode()
        if self.stage=='choose' and self._limit():
            options = ''.join(f'<option value="amount-{i}">{i/100:.2f}</option>'
                              for i in range(1,self._limit()+1))
            form = (f'<form method="post" action="/"><input type="hidden" name="token" value="{self.token}">'
                    '<label>Optional transfer · energy <select required name="choice">'
                    '<option value="">Choose amount</option>'+options+'</select></label>'
                    '<button type="submit">Show recipients</button></form>')
            html = html.replace('<form id="orders"',form+'<form id="orders"',1)
        return html.encode()
