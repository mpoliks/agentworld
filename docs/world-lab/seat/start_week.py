"""Entry point at the root of a verified week export."""
import argparse
import errno
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=0, help='Default 0 selects a free port')
    port = parser.parse_args().port
    if not 0 <= port <= 65535:
        parser.error('Port must be between 0 and 65535')
    root = Path(__file__).resolve().parent
    if not (root / 'VERIFIED.txt').is_file():
        parser.error('Incomplete export. Obtain a fresh verified folder.')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root / 'docs/world-lab/seat'))
    from participant import Week, service
    try:
        server = service(port, two_days=True, desk_type=Week)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            parser.error('Port in use. Leave that session alone and run without --port.')
        raise
    with server:
        print('http://' + server.host + '/', flush=True)
        print('Local rehearsal only. Ctrl+C ends this session and clears its history.', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
