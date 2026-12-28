"""J3. Standalone synthetic rehearsal. Never imported by the participant server."""
import argparse
import json
import serve
from handoff import Rehearsal


class Desk:
    def __init__(self, path=None, resume=False):
        self.book = Rehearsal(path, record=path is not None, reopen=resume)
        self.token = self.book.game.token
        self.recording = path is not None

    def advance(self, day, packet):
        if type(day) is not int or type(packet) is not dict:
            raise ValueError('Missing day or controller.')
        if packet == {'source':'collector'}:
            self.book.advance(day, 'collector')
        elif set(packet)=={'source','plan'} and packet['source']=='direct-fixture':
            self.book.advance(day, 'direct-fixture', packet['plan'])
        else:
            raise ValueError('Choose exactly one controller.')

    def state(self):
        return dict(frames=self.book.game.frames, token=self.token,
                    sources=[entry['source'] for entry in self.book.history],
                    pending=self.book.pending)


def page(desk):
    html = (serve.HERE/'play.html').read_text()
    def replace(old, new):
        nonlocal html
        if html.count(old)!=1:
            raise RuntimeError('Check rehearsal template compatibility')
        html = html.replace(old,new)
    nav = html[html.index('<nav>'):html.index('</nav>')+6]
    replace(nav, '<strong>Synthetic rehearsal · '+(
        'Recording actions locally in plain text' if desk.recording else 'Memory only')+'</strong>')
    replace('One human seat','One test seat')
    if desk.recording:
        replace("Unsaved · Refresh retains the running session. Stopping the server ends it.",
                "Saved locally after each day. Stop and use --resume to reopen.")
    replace('<div id="notice"', '''<p id="previous" aria-live="polite"></p>
<button id="delegate" disabled>Give the collector one day →</button>
<p>The script seeks nearby energy. Control returns after one day. Use invented data only.</p>
<div id="notice"''')
    replace("  $('station').hidden=false", """  $('station').hidden=false
  $('previous').textContent=session.pending?'Unresolved day · read only':
    index===0?'Initial state':'Day '+index+' · '+(session.sources[index-1]==='collector'?'Scripted collector':'Direct input')
  $('delegate').disabled=busy||!live||!frame.awake||session.pending""")
    replace('const live=index===session.frames.length-1,','const live=!session.pending&&index===session.frames.length-1,')
    replace('async function step(){', """$('delegate').onclick=()=>step(true)
async function step(delegate=false){
  if(session.pending)return
  if(delegate===true && (queue.length || $('command').value.trim()))
    return $('notice').textContent='Clear your plan before delegating.'""")
    replace('acts:queue.map(q=>q.act)',"""acts:delegate===true?
        {source:'collector'}:{source:'direct-fixture',plan:queue.map(q=>q.act)}""")
    return html.encode()


class Handler(serve.Handler):
    def state(self):
        self.send(json.dumps(serve.game.state()).encode())

    def do_GET(self):
        if self.headers.get('Host')!=serve.host:
            return self.send_error(403)
        if self.path=='/':
            return self.send(self.server.page, mime='text/html')
        if self.path=='/state':
            return self.state()
        self.send_error(404)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--new', metavar='PRIVATE_FOLDER')
    mode.add_argument('--resume', metavar='PRIVATE_FOLDER')
    args=parser.parse_args()
    serve.host='127.0.0.1:8771'
    with serve.HTTPServer(('127.0.0.1',8771),Handler) as server:
        serve.game=Desk(args.new or args.resume, args.resume is not None)
        server.page=page(serve.game)
        print('http://'+serve.host,flush=True)
        server.serve_forever()
