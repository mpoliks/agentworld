"""Read the archived game as data only, without unpacking or evaluating any program."""

import hashlib
import json
import tarfile
from pathlib import Path


def read(path):
    assert (
        hashlib.sha256(Path(path).read_bytes()).hexdigest()
        == "386ca6fe54642727ce8a00ef045709cb398158ef6d3df90202cfa8d4bc74ad48"
    )
    with tarfile.open(path) as f:
        m = f.getmember("sandbox-machines/game.json")
        assert m.isfile()
        return json.load(f.extractfile(m))
