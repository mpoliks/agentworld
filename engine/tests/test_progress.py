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
