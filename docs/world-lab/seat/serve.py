"""Loopback-only single participant rehearsal with the native Sandbox."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from scripts.swarm.native.sandbox import E, SEE, Sandbox, dist

PAGES = {'/': HERE/'play.html', '/atlas': ROOT/'dashboard/index.html',
         '/replay': ROOT/'outputs/native/replay.html',
         '/ventures': ROOT/'outputs/firms/commons/replay-ventures2.html',
         '/observatory': HERE.parent/'index.html'}
ALLOWED = {'move','gather','give','say','remember','nothing','wait'}


def observe(w, name):
    p = w.people[name]
    awake = bool(p.awake and not p.gone)
    return dict(day=w.day, name=name, size=w.size, at=p.at, energy=p.has[E]/100,
                awake=awake, view=w.view(name) if awake else ('Gone' if p.gone else 'Asleep'),
                sites=[dict(at=k, what=v['what'], left=v['left']/100)
                       for k,v in w.sites.items() if awake and dist(k,p.at)<=SEE],
                others=[dict(at=q.at, name=q.name, awake=q.awake)
                        for q in w.living() if awake and q is not p and dist(q.at,p.at)<=SEE])


def collect(o):
    targets = [s for s in o['sites'] if s['what']==E and s['left']>.2]
    if not targets:
        return [{'do':'move','to':f"{o['size']//2},{o['size']//2}"}]
    at = min(targets,key=lambda s:dist(o['at'],s['at']))['at']
    moves = [] if at==o['at'] else [{'do':'move','to':f'{at[0]},{at[1]}'}]
    return moves + [{'do':'gather'} for _ in range(3-len(moves))]


def validate(acts):
    if type(acts)!=list or len(acts)>3:
        raise ValueError('Choose up to three actions.')
    for a in acts:
        if (type(a)!=dict or set(a)-{'do','what','to','units','text'}
            or any(type(v) not in (str,int,float) or len(str(v))>4800 for v in a.values())
            or a.get('do') not in ALLOWED):
            raise ValueError('Unsupported action.')


class Session:
    def __init__(self):
        self.w = Sandbox(55001, people=8)
        self.name = next(iter(self.w.people))
        self.frames = []
        self.token = secrets.token_urlsafe(24)
        self.open_day([])

    def open_day(self, feedback):
        self.views = {p.name:observe(self.w,p.name) for p in self.w.awake()}
        seat = self.views.get(self.name) or observe(self.w,self.name)
        self.frames.append(dict(seat,feedback=feedback))

    def advance(self, day, acts):
        validate(acts)
        w = self.w
        if day!=w.day or (acts and self.name not in self.views):
            raise ValueError('Stale day or inactive seat. Refresh the page.')
        if w.people[self.name].gone:
            raise ValueError('Your history has ended.')
        orders = {n:(acts if n==self.name else collect(o)) for n,o in self.views.items()}
        names = list(orders)
        w.rng.shuffle(names)
        feedback = []
        for n in names:
            for a in orders[n]:
                result = w.act(n,a) if a['do']!='wait' else 'Waited.'
                if n==self.name:
                    feedback.append(a['do']+' · '+result)
        w.end_day()
        self.open_day(feedback)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self, body, status=200, mime='application/json'):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        if self.path=='/':
            self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def state(self):
        self.send(json.dumps(dict(frames=game.frames, token=game.token)).encode())

    def do_GET(self):
        if self.headers.get('Host')!=host:
            return self.send_error(403)
        if self.path=='/state':
            return self.state()
        if self.path in PAGES:
            return self.send(PAGES[self.path].read_bytes(),mime='text/html')
        self.send_error(404)

    def do_POST(self):
        if (self.path!='/step' or self.headers.get('Origin')!='http://'+host
                or self.headers.get('Host')!=host or self.headers.get_content_type()!='application/json'):
            return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=32768:
                raise ValueError('Invalid request size.')
            data=json.loads(self.rfile.read(n))
            if not isinstance(data,dict) or data.get('token')!=game.token:
                return self.send_error(403)
            game.advance(data.get('day'),data.get('acts'))
        except ValueError as exc:
            return self.send(json.dumps(dict(error=str(exc))).encode(),400)
        self.state()


if __name__=='__main__':
    game=Session()
    server=HTTPServer(('127.0.0.1',int(sys.argv[1]) if len(sys.argv)>1 else 8769),Handler)
    host='127.0.0.1:'+str(server.server_port)
    print('http://'+host,flush=True)
    server.serve_forever()
