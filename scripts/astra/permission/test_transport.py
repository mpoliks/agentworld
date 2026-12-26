import json
from unittest.mock import patch

import pytest

from . import transport
from .pilot import gates
from .runner import MODEL, request, run
from .transport import TEXTS, post


@pytest.mark.parametrize("status", [302, 429, 500, 200, None])
def test_stop(status):
    with patch.object(transport, "HTTPSConnection") as connector:
        conn = connector.return_value
        response = conn.getresponse.return_value
        response.status = status
        response.read.return_value = b'{"usage":{},"usage":{}}'
        if status is None:
            conn.getresponse.side_effect = TimeoutError
        with pytest.raises((RuntimeError, ValueError, TimeoutError)):
            post(request(next(iter(TEXTS))), "dummy")
        conn.request.assert_called_once()
        conn.close.assert_called_once()


def test_unsigned():
    with patch.object(transport, "HTTPSConnection") as connector:
        for payload in (request("unknown"), dict(request(next(iter(TEXTS))), temperature=1)):
            with pytest.raises(ValueError):
                post(payload, "dummy")
        connector.assert_not_called()


def test_sequence(tmp_path):
    keys = {q: k for _, q, k in gates()}
    seen = []
    with patch.object(transport, "HTTPSConnection") as connector:
        conn = connector.return_value
        response = conn.getresponse.return_value
        response.status = 200

        def respond():
            call = conn.request.call_args
            assert call.args == ("POST", "/api/v1/chat/completions")
            data = json.loads(call.kwargs["body"])
            text = data["messages"][0]["content"]
            assert data == request(text)
            seen.append(text)
            return json.dumps(
                {
                    "model": MODEL,
                    "provider": "PrimeIntellect",
                    "usage": {"cost": 0.001},
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {"content": json.dumps(keys.get(text, {}))},
                        }
                    ],
                }
            ).encode()

        response.read.side_effect = respond
        run(
            tmp_path,
            lambda p: post(p, "dummy"),
            merged_revision="fixture",
            available=0.25,
            ids_clear=True,
            route_verified=True,
        )
        assert seen[:4] == list(keys)
        assert set(seen) == TEXTS and len(seen) == 22
        assert connector.call_count == conn.close.call_count == 22
        connector.assert_called_with("openrouter.ai", timeout=90)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Real socket in offline test")

    monkeypatch.setattr("socket.getaddrinfo", forbidden)
    monkeypatch.setattr("socket.create_connection", forbidden)
