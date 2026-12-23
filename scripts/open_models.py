"""Fetch only the explicitly selected, pinned GGUF files for the local panel."""

import argparse
import fcntl
import hashlib
import shutil
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".agentworld" / "models"
RESERVE = 20 * 1024**3
BLOCK = 8 * 1024**2
STREAMS = 8


@dataclass(frozen=True)
class Model:
    repo: str
    revision: str
    filename: str
    size: int
    sha256: str
    license: str


# Legacy cohort, smoke test and v2 cohort. Digests from HF LFS.
MODELS = {
    "smoke": Model(
        "bartowski/SmolLM2-135M-Instruct-GGUF",
        "09816acd5d99df7be770d85ea30822623dab342c",
        "SmolLM2-135M-Instruct-Q4_K_M.gguf",
        105454432,
        "2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d",
        "Apache-2.0",
    ),
    "smol": Model(
        "bartowski/SmolLM2-1.7B-Instruct-GGUF",
        "1f03464768bfcc0319fc50da8ff5fb20b6417ba2",
        "SmolLM2-1.7B-Instruct-Q4_K_M.gguf",
        1055609824,
        "77665ea4815999596525c636fbeb56ba8b080b46ae85efef4f0d986a139834d7",
        "Apache-2.0",
    ),
    "qwen": Model(
        "Qwen/Qwen2.5-1.5B-Instruct-GGUF",
        "91cad51170dc346986eccefdc2dd33a9da36ead9",
        "qwen2.5-1.5b-instruct-q4_k_m.gguf",
        1117320736,
        "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
        "Apache-2.0",
    ),
    "granite": Model(
        "bartowski/ibm-granite_granite-3.3-2b-instruct-GGUF",
        "4e06dce39d4c5fcf65ca1cc69b92962e411d38e1",
        "ibm-granite_granite-3.3-2b-instruct-Q4_K_M.gguf",
        1545303616,
        "555b91485955bc96eb445b57dd4bbf8809aa7d8cce7c313f4f8bc5b2340896b4",
        "Apache-2.0",
    ),
    "phi": Model(
        "bartowski/Phi-3.5-mini-instruct-GGUF",
        "6d70da17e749a471ccb62ade694486011a75cda3",
        "Phi-3.5-mini-instruct-Q4_K_M.gguf",
        2393232672,
        "e4165e3a71af97f1b4820da61079826d8752a2088e313af0c7d346796c38eff5",
        "MIT",
    ),
    "mistral": Model(
        "bartowski/Mistral-7B-Instruct-v0.3-GGUF",
        "61fd4167fff3ab01ee1cfe0da183fa27a944db48",
        "Mistral-7B-Instruct-v0.3-Q4_K_M.gguf",
        4372812000,
        "1270d22c0fbb3d092fb725d4d96c457b7b687a5f5a715abe1e818da303e562b6",
        "Apache-2.0",
    ),
    "nanbeige43": Model(
        "Nanbeige/Nanbeige4.3-3B-GGUF",
        "fe50591c889c2beeb957f0bc39a9bec23783846f",
        "Nanbeige4.3-3B-Q4_K_M.gguf",
        2793675360,
        "13e6af49c47760a4f05cb438ca6d0828ff351f937e9f3fd78ae87a54b23c67d8",
        "Apache-2.0",
    ),
    "granite42": Model(
        "ibm-granite/granite-4.2-8b-GGUF",
        "40810e10af3567962da08f06a982d795f4238bd5",
        "granite-4.2-8b-Q4_K_M.gguf",
        5347917952,
        "16a9369d0805f80b7377d25d87f937a90c05dc04ad79173a52001e42c9aab311",
        "Apache-2.0",
    ),
    "gemma4": Model(
        "unsloth/gemma-4-12b-it-GGUF",
        "fc034cfff751157913579611efad8462ac1be606",
        "gemma-4-12b-it-Q4_K_M.gguf",
        7121861440,
        "0a270ec9fe6b34f4a0d33992b6135117b484ebc4766ab76b51d4ae8c457e4c42",
        "Apache-2.0",
    ),
    "olmo3": Model(
        "unsloth/Olmo-3-7B-Instruct-GGUF",
        "a2a9ae53f5a95087616b3f45ca96e9d2631344ee",
        "Olmo-3-7B-Instruct-Q4_K_M.gguf",
        4471602048,
        "0de0bc63fae8a73a48e167be48f149c9544bd4af61d223cd3f331c6ea664c5c4",
        "Apache-2.0",
    ),
    "ministral3": Model(
        "unsloth/Ministral-3-14B-Instruct-2512-GGUF",
        "9b948841b705cc11285ff274b84ba6c885908b19",
        "Ministral-3-14B-Instruct-2512-Q4_K_M.gguf",
        8239067840,
        "76ce697c065f2e40f1e8e958118b02cab38e2c10a6015f7d7908036a292dc8c8",
        "Apache-2.0",
    ),
    "qwen4": Model(
        "lmstudio-community/Qwen4-35B-A3B-GGUF",
        "bfb8d610311d828f233e15a756c7e99210ec1bf2",
        "Qwen4-35B-A3B-Q4_K_M.gguf",
        36078191840,
        "f471cd0986419792f35f7f8459f710490375c91eec7960a3a72bbde8fd50b88b",
        "Apache-2.0",
    ),
    "gptoss": Model(
        "ggml-org/gpt-oss-20b-GGUF",
        "41e8a94d15d62070b36cf4553a0250717ecf46b8",
        "gpt-oss-20b-MXFP4.gguf",
        12109566624,
        "27cd6c432c7672cb812a92f611cf3ba7bbc35928262bb1e1253ff4ee6ae35901",
        "Apache-2.0",
    ),
}


def verify(path: Path, model: Model) -> None:
    if path.stat().st_size != model.size:
        raise ValueError(f"Wrong file length: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(4 * 1024**2), b""):
            digest.update(block)
    if digest.hexdigest() != model.sha256:
        raise ValueError(f"Checksum mismatch: {path}")


def fetch_block(model: Model, start: int) -> bytes:
    end = min(start + BLOCK, model.size) - 1
    url = f"https://huggingface.co/{model.repo}/resolve/{model.revision}/{model.filename}"
    request = Request(url, headers={"Range": f"bytes={start}-{end}"})
    for attempt in range(5):
        try:
            with urlopen(request, timeout=120) as response:
                expected = f"bytes {start}-{end}/{model.size}"
                if response.status != 206 or response.headers.get("Content-Range") != expected:
                    raise ValueError("Unexpected range from model host")
                data = response.read(end - start + 2)
                if len(data) != end - start + 1:
                    raise IncompleteRead(data)
                return data
        except HTTPError as exc:
            if (exc.code < 500 and exc.code != 429) or attempt == 4:
                raise
            retry = exc.headers.get("Retry-After", "")
            time.sleep(int(retry) if retry.isdigit() else 2**attempt)
        except (URLError, TimeoutError, ConnectionError, IncompleteRead):
            if attempt == 4:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("Transfer failed")


def download(model: Model) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / model.filename
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _download_locked(model, path)


def _download_locked(model: Model, path: Path) -> None:
    if path.exists():
        verify(path, model)
        return
    tmp = path.with_suffix(".gguf.part")
    offset = tmp.stat().st_size if tmp.exists() else 0
    if shutil.disk_usage(CACHE).free < RESERVE + model.size - offset:
        raise OSError("Download would breach the 20 GiB free-space reserve")
    # Bound in-flight memory and append in order. Keep streams busy even when
    # one range is slow, without submitting thousands of futures for an MoE.
    starts = iter(range(offset, model.size, BLOCK))
    with ThreadPoolExecutor(STREAMS) as pool, tmp.open("ab") as dst:
        pending = deque()
        while True:
            while len(pending) < 2 * STREAMS and (start := next(starts, None)) is not None:
                pending.append(pool.submit(fetch_block, model, start))
            if not pending:
                break
            data = pending.popleft().result()
            if shutil.disk_usage(CACHE).free < RESERVE + len(data):
                raise OSError("20 GiB free-space reserve reached")
            dst.write(data)
            if (dst.tell() - offset) % (BLOCK * STREAMS) == 0 or dst.tell() == model.size:
                print(f"{model.filename}: {dst.tell() / model.size:.1%}", flush=True)
    verify(tmp, model)
    tmp.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", choices=MODELS, nargs="+")
    for name in parser.parse_args().models:
        print(f"{name}: checking {MODELS[name].filename}", flush=True)
        download(MODELS[name])
        print(f"{name}: verified", flush=True)
