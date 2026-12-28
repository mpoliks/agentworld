"""One disposable loopback desk. No recording, participants or model calls."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import serve
from rehearsal import Desk, Handler, page

if __name__ == '__main__':
    with serve.HTTPServer(('127.0.0.1', 0), Handler) as server:
        serve.host = '127.0.0.1:' + str(server.server_port)
        serve.game = Desk()
        server.page = page(serve.game)
        def client():
            try:
                subprocess.run(['node', Path(__file__).with_suffix('.mjs'), 'http://'+serve.host],
                               check=True, timeout=15)
            finally:
                server.shutdown()

        with ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(client)
            server.serve_forever(poll_interval=0.05)
            result.result()
        assert serve.game.state()['sources'] == ['direct-fixture','collector','direct-fixture']
        serve.game.book.game.w.audit()
        serve.game.book.db.close()
    print('J3 HTTP and simulated DOM passed')
