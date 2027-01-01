"""The hosted runner against a fake OpenRouter on this machine. Nothing here costs money."""

import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import pytest

from scripts.swarm.firms import hosted, pilot, pilot2

Q = pilot.questions()[0]


def good(sent, answer='{"answer": 1}', **extra):
    host = next(h for h in hosted.PANEL.values() if h.model == sent["model"])
    return 200, {"id": "x", "model": sent["model"], "provider": host.provider,
                 "choices": [{"finish_reason": "stop", "message": {"content": answer, "reasoning": "hm"}}],
                 "usage": {"completion_tokens": 9, "prompt_tokens": 5, "cost": 0.001}, **extra}  # fmt: skip


@contextmanager
def serving(respond):
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            sent = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((sent, self.headers["Authorization"]))
            code, got = respond(len(seen), sent)
            data = json.dumps(got).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", seen
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(autouse=True)
def fake_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "secret-key")


def asker(tmp_path, url, cap=1.0, name="intellect4"):
    ledger = hosted.Ledger(tmp_path / "ledger.jsonl", cap)
    return hosted.Asker(name, ledger, tmp_path / name, url, wait=0.001)


def test_request_is_pinned_kept_and_never_saves_the_key(tmp_path):
    with serving(lambda n, sent: good(sent)) as (url, seen):
        first = asker(tmp_path, url)(Q["payload"])
        assert asker(tmp_path, url)(Q["payload"]) == first  # a new process reads it back
        asker(tmp_path, url)({**Q["payload"], "seed": 99})  # another game's identical turn does not
    assert len(seen) == 2
    sent, auth = seen[0]
    assert auth == "Bearer secret-key"
    assert sent["provider"]["only"] == ["primeintellect/mxfp8"]
    assert sent["provider"]["allow_fallbacks"] is False
    assert sent["max_tokens"] == hosted.LIMIT and "seed" not in sent and "temperature" not in sent
    assert first["cost"] == 0.001 and first["served"]["precision"] == "mxfp8"
    assert not any("secret-key" in p.read_text() for p in tmp_path.rglob("*") if p.is_file())


def test_retries_faults_but_not_refusals_or_another_provider(tmp_path):
    def shaky(n, sent):
        return [(429, {}), (200, {"error": {"code": 502}}), (503, {}), good(sent)][n - 1]

    with serving(shaky) as (url, seen):
        assert len(asker(tmp_path / "a", url)(Q["payload"])["retries"]) == 3
    with serving(lambda n, sent: (402, {"error": "no money"})) as (url, seen):
        ask = asker(tmp_path / "b", url)
        for _ in range(2):
            with pytest.raises(hosted.Refused):
                ask(Q["payload"])
        assert len(seen) == 1 and ask.ledger.total() == 0
    with (
        serving(lambda n, sent: good(sent, provider="Other")) as (url, _),
        pytest.raises(hosted.Refused, match="Other"),
    ):
        asker(tmp_path / "c", url)(Q["payload"])
    with serving(lambda n, sent: (500, {})) as (url, seen):
        with pytest.raises(RuntimeError, match="no reply after"):
            asker(tmp_path / "d", url)(Q["payload"])
        assert len(seen) == hosted.TRIES


def test_a_spare_host_is_asked_at_once_and_stays_until_it_fails(tmp_path):
    from dataclasses import replace

    down = {"primeintellect/mxfp8"}

    def respond(n, sent):
        tag = sent["provider"]["only"][0]
        return (429, {"error": "busy"}) if tag in down else good(sent, provider="Spare" if tag == "spare/mxfp8" else "PrimeIntellect")

    def ready():
        ask = asker(tmp_path, url)
        ask.spares = (replace(ask.host, endpoint="spare/mxfp8", provider="Spare", price_in=0.2, price_out=0.9),)
        return ask

    with serving(respond) as (url, seen):
        ask = ready()
        first = ask(Q["payload"])
        assert first["served"]["endpoint"] == "spare/mxfp8" and len(first["retries"]) == 1 and "429" in first["retries"][0]
        assert seen[1][0]["provider"]["max_price"] == {"prompt": 0.2, "completion": 0.9} and seen[1][0]["messages"] == seen[0][0]["messages"]
        assert ask({**Q["payload"], "seed": 1})["retries"] == [] and len(seen) == 3  # the busy host is left alone
        down.symmetric_difference_update({"primeintellect/mxfp8", "spare/mxfp8"})
        assert ask({**Q["payload"], "seed": 2})["served"]["endpoint"] == "primeintellect/mxfp8"  # and back
        n = len(seen)
        assert ready()(Q["payload"]) == first == asker(tmp_path, url)(Q["payload"]) and len(seen) == n  # found again, with a spare or without
        down.update({"primeintellect/mxfp8", "spare/mxfp8"})
        with pytest.raises(RuntimeError, match="no reply after"):
            ask({**Q["payload"], "seed": 3})
        assert len(seen) == n + 2 * hosted.TRIES and ask.ledger.total() == pytest.approx(0.003)


def test_cap_holds_with_many_calls_at_once_and_after_a_restart(tmp_path):
    with serving(lambda n, sent: good(sent)) as (url, seen):
        ask = asker(tmp_path, url, cap=0.02)
        over = []

        def one(i):
            try:
                ask({**Q["payload"], "seed": i})
            except hosted.OverBudget:
                over.append(i)

        threads = [threading.Thread(target=one, args=(i,)) for i in range(40)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        assert over and len(seen) + len(over) == 40
        assert ask.ledger.total() == pytest.approx(0.001 * len(seen)) and ask.ledger.total() <= 0.02
    lost = ask.ledger.reserve("intellect4", 0.0001)  # sent, then the machine died
    again = hosted.Ledger(tmp_path / "ledger.jsonl", 0.02)
    assert again.total() == pytest.approx(ask.ledger.total()) and lost in again.open


def test_unknown_cost_counts_as_the_worst_case(tmp_path):
    with serving(lambda n, sent: good(sent, usage={"completion_tokens": 1, "prompt_tokens": 1})) as (url, _):
        ask = asker(tmp_path, url)
        ask(Q["payload"])
    assert ask.ledger.total() > hosted.LIMIT * 0.40 / 1e6


def test_schema_and_note():
    got = hosted.loose(pilot.ORDER)
    assert "maximum" not in json.dumps(got) and "maxLength" not in json.dumps(got)
    assert got["properties"]["ask_first"]["type"] == "string"
    assert "maximum" in json.dumps(pilot.ORDER)
    turn = {"quantity": 3, "ask_first": "North", "other_may_fill": True, "buy_forecast": False, "note": "x" * 900}

    def tidy(**change):
        return hosted.tidy(json.dumps({**turn, **change}), pilot.ORDER)

    assert json.loads(tidy()) == {**turn, "note": "x" * 200}
    assert json.loads(hosted.tidy(f"```json\n{json.dumps(turn)}\n```", pilot.ORDER))["quantity"] == 3
    assert tidy(quantity="3") == tidy(quantity=True) == tidy(ask_first="A") == tidy(note=None) == ""
    assert json.loads(tidy(quantity=99))["quantity"] == 99  # the market refuses it, and counts it
    assert hosted.tidy("not json", pilot.ORDER) == hosted.tidy("[1]", pilot.ORDER) == ""
    assert not pilot.right(Q, {"content": hosted.tidy('{"answer": "?"}', Q["payload"]["json_schema"])})


def test_whole_study_on_the_fake_server(tmp_path):
    """Two good models and one that fails the check, all the way to a score."""
    answers = {q["payload"]["messages"][1]["content"] + q["payload"]["messages"][0]["content"]: q["answer"]
               for q in pilot2.questions("gptoss-medium")}  # fmt: skip

    def respond(n, sent):
        system, user = (m["content"] for m in sent["messages"])
        if user.startswith("QUESTION"):
            answer = answers[user + system.split("\n\nReply with only")[0]]
            return good(sent, json.dumps({"answer": answer if "gpt-oss" not in sent["model"] else "?"}))
        most = int(user.split("The most you can order now is ")[1].split(".")[0])
        return good(sent, json.dumps({"quantity": min(5, most), "ask_first": "North", "other_may_fill": True,
                                      "buy_forecast": False, "note": "n"}))  # fmt: skip

    names = ["intellect4", "haiku55", "gptoss120b"]
    seeds = pilot.SEEDS[:2]
    with serving(respond) as (url, _), hosted.settings(), patch.object(pilot, "SEEDS", seeds):
        ledger = hosted.Ledger(tmp_path / "ledger.jsonl", 100)
        asks = {n: hosted.Asker(n, ledger, tmp_path / n, url, wait=0.001) for n in names}
        got = hosted.study(names, asks, ledger, tmp_path)
        assert not got["gptoss120b"]["pass"] and "practice" not in got["gptoss120b"]
        for n in names[:2]:
            assert got[n]["share_right"] == 1 and got[n]["pilot"] == {"done": True}
            with patch.object(pilot, "OUT", tmp_path / n):
                assert set(pilot.score()["tests"]) == {"control", "stake"}
        ledger.cap = ledger.total() + 0.0001
        assert hosted.afford(names[:2], ledger, tmp_path) == []
