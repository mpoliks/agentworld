"""Offline-only Runpod request builder. No network, credentials or launch mode."""

import argparse
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from .report import BUILD, MODEL, REV, digest, flags, pins, plan

IMAGE = "runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404"


def prepare(rate, other, remaining, minutes, now):
    if not all(x.is_finite() for x in (rate, other, remaining)) or not (
        0 < rate <= Decimal(".89") and 0 < other and 0 < remaining <= 20 and 1 <= minutes <= 45
    ):
        raise ValueError("Invalid budget, rate, reserve or duration")
    ceiling = rate * minutes / 60 + other
    if ceiling > remaining:
        raise ValueError("Exceeds remaining authorization")
    stop = (now + timedelta(minutes=minutes)).isoformat(timespec="seconds")
    return {
        "status": "HOLD — offline preflight only",
        "revision": REV,
        "source_hashes": pins(),
        "model": MODEL.filename,
        "model_sha256": MODEL.sha256,
        "build": BUILD,
        "flags": flags("cuda"),
        "hourly_usd": str(rate),
        "overhead_allowance_usd": str(other),
        "planned_max_usd": str(ceiling),
        "remaining_before_usd": str(remaining),
        "stages": {k: digest(plan(k)) for k in ("smoke", "pilot", "study")},
        "candidate": {
            "name": "astra-replication-preflight",
            "cloud": "SECURE",
            "gpu": {"id": "NVIDIA GeForce RTX 4090", "count": 1, "minCudaVersion": "12.8"},
            "image": IMAGE,
            "disk": 35,
            "ports": [],
            "startSsh": False,
            "startJupyter": False,
            "stopAt": stop,
            "restarts": {"policy": "NEVER", "terminateOnExit": True},
        },
        "required_receipt": [
            "provider",
            "pod_id",
            "data_center",
            "gpu_model",
            "driver",
            "image_digest",
            "actual_rate",
            "start_utc",
            "stop_utc",
            "actual_debit",
            "template_sha256",
            "archive_sha256",
            "offload_log",
            "operator_clearance",
        ],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ["rate", "other", "remaining"]:
        cli.add_argument("--" + key, type=Decimal, required=True)
    cli.add_argument("--minutes", type=int, required=True)
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    data = prepare(a.rate, a.other, a.remaining, a.minutes, datetime.now(timezone.utc))
    with a.output.open("x") as f:
        json.dump(data, f, indent=2)
