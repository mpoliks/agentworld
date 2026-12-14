"""Named, independent random streams.

Each component draws from its own stream, derived from the run seed and a
stable hash of the component's name, so adding a new stream never shifts the
draws of an existing one.
"""

from __future__ import annotations

import zlib

import numpy as np


def stream(seed: int, name: str) -> np.random.Generator:
    key = zlib.crc32(name.encode("utf-8"))
    return np.random.default_rng(np.random.SeedSequence(entropy=seed, spawn_key=(key,)))


def derived_int(seed: int, name: str, bits: int = 31) -> int:
    """A deterministic integer for a (seed, name) pair, e.g. a per-request model seed."""
    return int(stream(seed, name).integers(0, 2**bits))
