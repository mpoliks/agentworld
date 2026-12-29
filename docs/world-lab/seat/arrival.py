"""Read-only S10 audit. Quantities in hundredths. No inference adapter."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from unittest.mock import patch
import delayed_harvest
from serve import E, Sandbox
from envelope import verify, MODEL
from slots import parse


def audit(folder):
    def read(name):
        return json.loads((folder/name).read_text())

    if not (folder/'complete').is_file() or (folder/'halt').exists():
        raise ValueError('incomplete')
    seen = set()
    traces = {}
    label = None

    def ask(key,view):
        nonlocal label
        label = key
        request = read(key+'.request')
        verify(request)
        reply = read(key+'.reply')
        if (key in seen or request['messages'][1:]!=[dict(role='user',content=view)]
                or reply['model']!=MODEL or reply['provider'].lower()!='parasail'
                or reply['choices'][0]['finish_reason']!='stop'):
            raise ValueError('cache mismatch')
        seen.add(key)
        return parse(reply['choices'][0]['message']['content'])

    class Trace(Sandbox):
        def end_day(self):
            super().end_day()
            self.offset = len(self.log)
            self.opening = {at:s['left'] for at,s in self.sites.items()}

        def act(self,name,action):
            result = super().act(name,action)
            if (self.day>1 and name==next(iter(self.people)) and action['do']=='move'
                    and label.endswith(('-2-V','-3-E'))):
                at = self.people[name].at
                if label in traces or action['to']!=f'{at[0]},{at[1]}':
                    raise ValueError('arrival mismatch')
                site = self.sites[at]
                earlier = [e for e in self.log[self.offset:] if e['kind']=='gather'
                           and e['at']==at and e['got']>0 and e['by']!=name]
                taken = sum(e['got'] for e in earlier)
                if self.opening[at]-taken!=site['left']:
                    raise ValueError('stock mismatch')
                probe = deepcopy(self)
                pos = len(probe.log)
                Sandbox.act(probe,name,dict(do='gather'))
                probe.audit()
                gross = sum(e['got'] for e in probe.log[pos:] if e['kind']=='gather'
                            and e['what']==E and e['by']==name)
                net = probe.people[name].has[E]-self.people[name].has[E]
                traces[label] = (at,site['what'],self.opening[at],len({e['by'] for e in earlier}),
                                 taken,site['left'],gross,net)
            return result

    with patch.object(delayed_harvest,'Sandbox',Trace):
        rows = delayed_harvest.compare(ask)
    if len(seen)!=32 or len(traces)!=8 or json.loads(json.dumps(rows))!=read('summary'):
        raise ValueError('summary mismatch')
    for row in rows:
        key = '{seed}-{day}-{arm}'.format(**row)
        if key in traces:
            print(key,*traces[key],row['harvest'])


if __name__ == '__main__':
    audit(Path(sys.argv[1]))
