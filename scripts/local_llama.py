"""One offline llama.cpp worker, reachable only through a private Unix socket."""

import json
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path

from scripts.open_models import ROOT

SERVER = ROOT / ".agentworld/runtime/llama-b13304/llama-server"
BUILD = "b13304-2dbf557c4"
FLAGS = [
    "--offline",
    "--no-ui",
    "--parallel",
    "1",
    "--ctx-size",
    "4096",
    "--jinja",
    "--reasoning",
    "off",
    "--threads",
    "6",
    "--fit",
    "on",
    "--fit-target",
    "2048",
    "--cache-ram",
    "0",
]


class LocalConnection(HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost", timeout=180)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)

    def query(self, endpoint, payload=None):
        try:
            if payload is None:
                self.request("GET", endpoint)
            else:
                self.request(
                    "POST", endpoint, json.dumps(payload), {"Content-Type": "application/json"}
                )
            response = self.getresponse()
            data = response.read()
            if endpoint == "/props" and response.status == 503:
                return None
            if response.status != 200:
                raise RuntimeError(f"{endpoint}: HTTP {response.status}: {data[:500]!r}")
            return json.loads(data)
        finally:
            self.close()


@contextmanager
def worker(weights, log, flags=FLAGS):
    devices = subprocess.check_output(
        [SERVER, "--list-devices"], stderr=subprocess.STDOUT, text=True
    )
    if "CUDA0:" not in devices:
        raise RuntimeError("The local panel requires a CUDA device")
    with tempfile.TemporaryDirectory() as tmp, log.open("w") as output:
        sock = str(Path(tmp) / "llama.sock")
        command = [SERVER, "--model", weights, "--host", sock, *flags]
        with subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT) as process:
            try:
                deadline = time.monotonic() + 300
                client = LocalConnection(sock)
                while True:
                    if process.poll() is not None:
                        raise RuntimeError(f"llama-server exited during startup; see {log}")
                    if time.monotonic() >= deadline:
                        raise TimeoutError(f"Model startup timed out; see {log}")
                    try:
                        props = client.query("/props")
                        if props is not None:
                            break
                    except (FileNotFoundError, ConnectionRefusedError):
                        pass
                    time.sleep(0.25)
                if props["build_info"] != BUILD or not props.get("chat_template"):
                    raise RuntimeError(f"Expected {BUILD} with a chat template")
                yield client, props["chat_template"]
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
