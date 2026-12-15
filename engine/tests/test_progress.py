"""Live progress is read-only and doesn't infer liveness from saved checkpoints."""

import json

from scripts import progress


def test_queue_and_exit_states(monkeypatch):
    def fake_tmux(op, *args):
        if op == "list-panes":
            return [
                "agentworld-old|%1|1|1|python",
                "agentworld-current|%2|0||systemd-inhibit",
                "agentworld-next|%3|0||bash",
                "other|%4|0||python",
            ]
        if op == "display-message":
            return ["pidwait -P 123 && exec python ..."]
        return ["round 5/40", ""] if args[-1] == "%2" else []

    monkeypatch.setattr(progress, "tmux", fake_tmux)
    assert dict(progress.sessions()) == {
        "agentworld-old": "stopped (exit 1)",
        "agentworld-current": "running  round 5/40",
        "agentworld-next": "queued",
    }


def test_saved_counts_ignore_controls_and_partial_writes(tmp_path):
    for name, policy in (("fixture", "script"), ("gemma4", "model")):
        root = tmp_path / "factory-v1" / name / "s1"
        (root / "common").mkdir(parents=True)
        (root / "manifest.json").write_text(json.dumps({"policy": {policy: {}}}))
        (root / "common/01.json").write_text("{}")
        (root / "common/02.tmp").write_text("{")
    run = tmp_path / "swarm-v0/gemma4/null/s1"
    run.mkdir(parents=True)
    (run / "turns.jsonl").write_text("{}\n{}")
    report = "\n".join(progress.saved(tmp_path))
    assert "1/110 rounds" in report and "fixture" not in report
    assert "1 agent turns saved" in report and "running" not in report


def test_factory_v2_planned_vs_saved_and_unstarted_seeds(tmp_path, monkeypatch):
    import os
    import time

    batch = tmp_path / "factory-v2/stage1-gemma4"
    (batch / "s1/cap6-legacy-closed").mkdir(parents=True)
    (batch / "plan.json").write_text(json.dumps({
        "model": "gemma4", "seeds": [1, 2, 3], "arms": [{}] * 8, "warmup": "inherited-v1",
        "planned_unique_rounds_per_seed": 184,
    }))  # fmt: skip
    (batch / "runner.json").write_text(json.dumps({"pid": os.getpid(), "started": 0, "seeds": [1, 2]}))
    (batch / "s1/manifest.json").write_text("{}")
    now = time.time()
    for t in (9, 10, 11):
        p = batch / f"s1/cap6-legacy-closed/{t:02d}.json"
        p.write_text("{}")
        os.utime(p, (now - 100 + 15 * t, now - 100 + 15 * t))
    report = "\n".join(progress.factory_v2(tmp_path, now=now))
    assert "3/552 planned unique rounds" in report
    assert "s1: 3/184 rounds  running" in report and "15.0s/round" in report
    assert "s2: 0/184 rounds  queued" in report and "s3: 0/184 rounds  not started" in report
    stalled = "\n".join(progress.factory_v2(tmp_path, now=now + 3600))
    assert "stalled?" in stalled
    monkeypatch.setattr(progress, "alive", lambda pid: False)
    (batch / "s1/error.json").write_text(json.dumps({"error": "Stalled('x')"}))
    os.utime(batch / "s1/error.json", (now + 100, now + 100))
    assert "failed: Stalled" in "\n".join(progress.factory_v2(tmp_path, now=now))
