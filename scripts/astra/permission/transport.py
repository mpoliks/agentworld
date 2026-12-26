"""One HTTPS attempt. No credential lookup, redirects, retries or launch command."""

import json
from http.client import HTTPSConnection

from .choice import cases, prompt, unique
from .pilot import gates
from .runner import request

TEXTS = frozenset([text for _, text, _ in gates()] + [prompt(c) for c in cases()])


def post(payload, key):
    (message,) = payload["messages"]
    text = message["content"]
    if text not in TEXTS or payload != request(text) or not key or any(c.isspace() for c in key):
        raise ValueError("Invalid request")
    conn = HTTPSConnection("openrouter.ai", timeout=90)
    try:
        conn.request(
            "POST",
            "/api/v1/chat/completions",
            body=json.dumps(request(text)).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        )
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Stop after HTTP {response.status}")
        data = json.loads(response.read(), object_pairs_hook=unique)
        if not isinstance(data, dict):
            raise TypeError("Invalid response")
        return data
    finally:
        conn.close()
