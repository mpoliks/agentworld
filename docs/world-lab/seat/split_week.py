"""Optional second recipient. Both commands require a single fresh review."""
from html import escape
from amount_week import AmountDay, AmountWeek, E


class SplitDay(AmountDay):
    pair = ()

    def direct_plan(self):
        if self.choice=='pair':
            return [dict(do='give',to=name,what=E,units=n/100) for name,n in self.pair]
        return super().direct_plan()


class SplitWeek(AmountWeek):
    day_type = SplitDay

    def _extras(self):
        d = self.day
        if self.stage!='review' or d.choice not in d.targets:
            return {}
        first=d.targets[d.choice]
        return {f'second-{k}-{n}':((first,d.cents),(name,n))
                for k,name in d.targets.items() if name!=first
                for n in range(1,self._limit()-d.cents+1)}

    def choose(self,token,choice):
        if choice.startswith('second-'):
            if token!=self.token:
                raise ValueError('stale selection')
            self._verify()
            pair=self._extras().get(choice)
            if not pair:
                raise ValueError('invalid second transfer')
            super().choose(token,'change')
            self._single=self._frozen
            self.day.pair=pair
            self.labels['pair']='Review both transfers'
            self._frozen=self._menu()
            return super().choose(self.token,'pair')
        super().choose(token,choice)
        if choice=='change' and self.day.pair:
            self.day.pair=()
            self.labels.pop('pair')
            self._frozen=self._single

    def render(self):
        html=super().render().decode()
        extras=self._extras()
        if extras:
            options=''.join(f'<option value="{key}">{escape(name)} · {n/100:.2f}</option>'
                            for key,(_, (name,n)) in extras.items())
            form=(f'<form method="post" action="/"><input type="hidden" name="token" value="{self.token}">'
                  '<label>Optional second transfer · energy <select required name="choice">'
                  '<option value="">Choose another recipient and amount</option>'
                  +options+'</select></label><button type="submit">Review both transfers</button></form>')
            html=html.replace('<form id="orders"',form+'<form id="orders"',1)
        if self.day.choice=='pair' and self.stage in ('review','approved'):
            items=''.join(f'<li>Give {escape(name)} {n/100:.2f} energy</li>' for name,n in self.day.pair)
            total=sum(n for _,n in self.day.pair)
            start=html.index('<ol>')
            end=html.index('</ol>',start)+5
            html=(html[:start]+'<ol>'+items+'</ol>'
                  +f'<p>Total requested · {total/100:.2f} energy. Each transfer can fail independently '
                  'if the recipient moves away. Failed amounts stay with you.</p>'+html[end:])
        return html.encode()
