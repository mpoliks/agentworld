"""One disposable, synthetic J7 review. No participant or network model adapter."""
from html import escape
from http.server import HTTPServer, BaseHTTPRequestHandler
from secrets import token_urlsafe
from urllib.parse import parse_qs
from consent import Fixture

OPTIONS = {
    'preview': [('refuse','Refuse'), ('approve','Approve once')],
    'approved': [('revoke','Revoke approval'), ('send','Deliver to local mock')],
    'refused': [('review','Review again')],
    'revoked': [('review','Review again')],
    'sent': [],
}
MESSAGES = {
    'preview': 'Nothing shared. Review this one observation.',
    'approved': 'Approved but not delivered. You may still revoke.',
    'refused': 'Refused. Nothing shared.',
    'revoked': 'Approval revoked. Nothing shared.',
    'sent': 'Delivered once to the mock. The world is still paused.',
}


class Review:
    def __init__(self):
        self.fixture = Fixture('rehearsal')
        self.item = self.fixture.preview()
        self.token = token_urlsafe(24)
        self.stage = 'preview'

    def choose(self, token, choice):
        if (token != self.token or choice not in dict(OPTIONS[self.stage])
                or self.fixture.preview() != self.item):
            raise ValueError('stale choice')
        self.token = token_urlsafe(24)
        if choice == 'send':
            self.fixture.dispatch(self.item)
        else:
            self.fixture.decide(self.item,allow=choice=='approve')
        self.stage = dict(approve='approved', refuse='refused', revoke='revoked',
                          review='preview', send='sent')[choice]

    def render(self):
        p = self.item
        buttons = ''.join(f'<button name="choice" value="{key}">{label}</button>'
                          for key,label in OPTIONS[self.stage])
        form = f'''<form method="post" action="/">
<input type="hidden" name="token" value="{self.token}">{buttons}</form>''' if buttons else ''
        return f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review one observation · World Lab</title>
<style>
body{{margin:6vh auto;padding:0 5%;max-width:760px;background:#102535;color:#f5faf9;font:17px/1.5 system-ui}}
small,h2{{color:#86e4ce;letter-spacing:.08em;font-size:15px}}
h1{{font:normal clamp(32px,5vw,52px) Georgia}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;padding:16px;background:#193646;font:15px/1.6 monospace}}
form{{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:12px}}
button{{padding:14px 5px;background:#173143;color:inherit;border:1px solid #86e4ce;border-radius:8px;font:inherit;cursor:pointer}}
button:hover,button:focus-visible{{background:#86e4ce;color:#102535}}
</style><main><small>WORLD LAB　/　SYNTHETIC REHEARSAL</small>
<h1>Review one observation</h1>
<p>Day {p.day} · Branch {escape(p.branch)} · Neighbor {escape(p.seat)} · Recipient {escape(p.destination)}</p>
<p>All data is invented. Nothing goes to an external model. Approval and delivery are separate steps. Delivery cannot be undone.</p>
<h2>Exact local payload</h2><pre>{escape(p.body.decode())}</pre>
<p role="status">{MESSAGES[self.stage]}</p>{form}</main></html>'''.encode()


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,status):
        body = (self.server.review.render() if status==200 else
                b'Choice unavailable. Open the review again to check the current state.')
        self.send_response(status)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',
                         "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def valid(self):
        return self.path=='/' and self.headers.get('Host')==self.server.host

    def do_GET(self):
        self.reply(200 if self.valid() else 403)

    def do_POST(self):
        if (not self.valid() or self.headers.get('Origin')!='http://'+self.server.host
                or self.headers.get_content_type()!='application/x-www-form-urlencoded'):
            return self.reply(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=512:
                raise ValueError
            fields=parse_qs(self.rfile.read(n).decode(),strict_parsing=True,
                            keep_blank_values=True,max_num_fields=2)
            if set(fields)!={'token','choice'}:
                raise ValueError
            self.server.review.choose(fields['token'][0],fields['choice'][0])
        except ValueError:
            return self.reply(409)
        self.reply(200)


def service(port=0):
    server=HTTPServer(('127.0.0.1',port),Handler)
    server.host=f'127.0.0.1:{server.server_port}'
    server.review=Review()
    return server


if __name__=='__main__':
    with service(8773) as server:
        print('http://'+server.host,flush=True)
        server.serve_forever()
