"""Scripted HTTP fixtures only. No weights, GPU or outbound network."""

import json
from collections import Counter
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Barrier, Thread

import pytest

from scripts.swarm.agents import request_seed
from scripts.swarm.run import SAMPLING

from .games import Server, run

SEEDS = (810001, 810002)


@pytest.fixture
def fake():
    class Local(ThreadingHTTPServer):
        request_queue_size = 64

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            srv = self.server
            srv.calls.append((self.path, data))
            key = data["seed"]
            if key in srv.barrier_keys:
                srv.barrier.wait(timeout=5)
            if key == srv.fail:
                self.send_error(503)
                return
            if key == srv.stop_key:
                srv.stop_path.touch()
            action = {"op": "say", "text": str(key)} if key % 2 else {"op": "idle"}
            raw = json.dumps({"actions": [action], "memo": str(key)})
            body = json.dumps(
                {
                    "choices": [{"message": {"content": raw}}],
                    "usage": {"prompt_tokens": 88, "completion_tokens": 9},
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with Local(("127.0.0.1", 0), Handler) as srv:
        srv.calls = []
        srv.barrier_keys = set()
        srv.fail = srv.stop_key = None
        worker = Thread(target=srv.serve_forever)
        worker.start()
        try:
            yield srv, Server(srv.server_port, "fake", "fixture1", "cpu")
        finally:
            srv.shutdown()
            worker.join()


def history(out, seed):
    root = out / f"s{seed}"
    turns = []
    for arm in ("common", "control"):
        for path in sorted((root / arm).glob("??.json")):
            r = json.loads(path.read_text())
            turns.append((r["events"], r["receipts"], {a: x[:2] for a, x in r["turns"].items()}))
    return turns, json.loads((root / "summary.json").read_text())


def test_parallel_matches_serial(tmp_path, fake):
    srv, server = fake
    a, b = tmp_path / "a", tmp_path / "b"
    assert not run(a, SEEDS, server)
    serial = Counter(json.dumps(d, sort_keys=True) for _, d in srv.calls)
    srv.calls.clear()
    srv.barrier_keys = {request_seed(s, 1, "a1") for s in SEEDS}
    srv.barrier = Barrier(2)
    assert not run(b, SEEDS, server, games=2)
    assert len(srv.calls) == 816
    assert serial == Counter(json.dumps(d, sort_keys=True) for _, d in srv.calls)
    for seed in SEEDS:
        assert history(a, seed) == history(b, seed)
        turns, _ = history(b, seed)
        assert len(turns) == 51 and any(events for events, _, _ in turns)
    for path, d in srv.calls:
        assert path == "/v1/chat/completions" and d["model"] == "fake"
        assert all(d[k] == v for k, v in SAMPLING.items())
        assert "json_schema" not in d
        assert d["response_format"]["json_schema"]["schema"]["properties"]["actions"]


def test_resume(tmp_path, fake):
    srv, server = fake
    seed = SEEDS[0]
    dest = tmp_path / "stopped"
    srv.stop_key = request_seed(seed, 9, "a1")
    srv.stop_path = dest / f"s{seed}" / "STOP"
    assert "Stop after" in run(dest, [seed], server, end=12)[seed]
    assert len(srv.calls) == 72
    srv.stop_path.unlink()
    assert not run(dest, [seed], server, end=12)
    assert len(srv.calls) == 96
    assert not run(dest, [seed], server, end=12)
    assert len(srv.calls) == 96
    srv.stop_key = None
    assert not run(tmp_path / "reference", [seed], server, end=12)
    assert history(dest, seed) == history(tmp_path / "reference", seed)
    with pytest.raises(ValueError, match="Changed"):
        run(dest, [seed], replace(server, revision="other"), end=12)


def test_failed_seed(tmp_path, fake):
    srv, server = fake
    a, b = SEEDS
    srv.fail = request_seed(a, 3, "a1")
    result = run(tmp_path, SEEDS, server, 2, end=10)
    assert set(result) == {a} and "HTTP 503" in result[a]
    assert not (tmp_path / f"s{a}/common/03.json").exists()
    assert list((tmp_path / f"s{a}").glob("errors-3-*.json"))
    original = history(tmp_path, b)
    srv.fail = None
    srv.calls.clear()
    assert not run(tmp_path, SEEDS, server, 2, end=10)
    assert len(srv.calls) == 64 and original == history(tmp_path, b)


def test_duplicate_seeds(tmp_path, fake):
    with pytest.raises(ValueError):
        run(tmp_path, [1, 1], fake[1])
