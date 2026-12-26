"""Private offline replay for H6. No API client. Missing decisions stop replay."""

import hashlib
import json
from pathlib import Path

from scripts.swarm.transition import live, pair


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def checkpoint(path, obj):
    text = json.dumps(obj, sort_keys=True, allow_nan=False)
    try:
        with path.open("x") as f:
            f.write(text)
    except FileExistsError:
        if path.read_text() != text:
            raise ValueError("Replay diverged") from None


def schedule(arm, number):
    if arm not in ("A", "B") or not 1 <= number <= 80:
        raise ValueError("Outside design")
    return "today" if arm == "A" and number <= 35 else "words free"


class Replay(live.Live):
    def __init__(self, root, arm, seed, model):
        self.arm = arm
        initial = schedule(arm, 1)
        self.folder = Path(root) / f"{seed}-{arm}"
        self.folder.mkdir(mode=0o700, exist_ok=True)
        checkpoint(
            self.folder / "manifest.json",
            {"arm": arm, "seed": seed, "model": model, "engine": "46d083c"},
        )
        self.events = []
        self.halt = []
        self.failed = False
        super().__init__({model: self.read}, seed, initial, world="pair")

    def read(self, x):
        key = digest(x)
        path = self.folder / (key + ".reply")
        if not path.exists():
            raise live.Paused("Missing archived response")
        data = json.loads(path.read_text())
        if data["request"] != key:
            raise ValueError("Wrong request")
        r = data["reply"]
        if (
            not isinstance(r["content"], str)
            or not r["content"].strip()
            or any(type(r[k]) is not int or r[k] <= 0 for k in ("tokens", "prompt_tokens"))
        ):
            raise ValueError("Incomplete reply")
        return r

    def look(self, who, turn):
        x = super().look(who, turn)
        if x is not None:
            x["seed"] = f"h6-switch80:{self.arm}:" + x["seed"]
        return x

    def slot(self, turn, who, outcome, row=None):
        super().slot(turn, who, outcome, row)
        self.events.append([self.w.day, turn, who, outcome, row])

    def day(self):
        if self.halt or self.failed:
            raise live.Paused("Stopped or interrupted. Reconstruct from archive.")
        self.failed = True
        number = self.w.day - self.since + 1
        price = schedule(self.arm, number)
        self.w.costs = pair.COSTS[price]
        first = len(self.events)
        super().day()
        events = self.events[first:]
        if self.w.day != self.since + number or len(self.events) != self.slots.total():
            raise ValueError("Missing day or look")
        if number in live.LOOKED:
            self.halt = self.trouble()
        checkpoint(
            self.folder / f"day-{number:02}.json",
            {
                "schedule": price,
                "day": number,
                "looks": digest(events),
                "economy": digest(self.w.days[-1]),
                "stop": self.halt,
            },
        )
        self.failed = False

    def complete(self):
        days = [d["day"] for d in self.w.days if d["day"] >= self.since]
        return (
            not self.failed
            and not self.halt
            and days == list(range(self.since, self.since + 80))
            and self.w.day == self.since + 80
            and len(self.events) == self.slots.total()
        )
