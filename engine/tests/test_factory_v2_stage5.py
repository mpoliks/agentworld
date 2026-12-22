from scripts.swarm.factory_v2 import analyze5
from scripts.swarm.factory_v2.engagement import engagement
from scripts.swarm.factory_v2.mechanisms import Rules
from scripts.swarm.factory_v2.stage5 import COMPARISON, PLAIN, PROBE, STATED, prompts, screen


def test_stated_arm_adds_the_comparison_without_changing_the_payoff():
    plain, stated = PROBE
    assert plain.name == PLAIN and stated.name == STATED
    assert plain.rules.rest == stated.rules.rest == 1
    assert plain.rules.consume == stated.rules.consume == 6
    assert not isinstance(plain.rules, type(stated.rules))
    assert stated.rules.stated is True
    plain_prompt, plain_notice = prompts(plain)
    stated_prompt, stated_notice = prompts(stated)
    assert COMPARISON not in plain_prompt and COMPARISON not in plain_notice
    assert COMPARISON in stated_prompt and COMPARISON in stated_notice
    assert "idle restores 1" in plain_prompt and "restore 6" in plain_prompt


def test_scripted_agent_renews_under_both_wordings(tmp_path):
    summary = screen(tmp_path)
    for arm in (PLAIN, STATED):
        for window in ("t32-41", "t42-51"):
            assert summary[arm]["renewal"][window]["renewed"] > 0
    assert summary[PLAIN]["renewal"] == summary[STATED]["renewal"]


def test_plain_rules_remain_the_stage4_rule_type():
    assert PROBE[0].rules == Rules(rest=1, consume=6)


def _renewal(plain, stated):
    windows = ("t32-41", "t42-51")
    return {
        309 + i: {
            arm: {"renewal": {w: {"renewed": counts[w][i]} for w in windows}}
            for arm, counts in ((PLAIN, plain), (STATED, stated))
        }
        for i in range(len(plain[windows[0]]))
    }


def test_readout_needs_a_positive_median_in_both_windows():
    zero = {"t32-41": [0, 0, 0], "t42-51": [0, 0, 0]}
    both = {"t32-41": [1, 2, 0], "t42-51": [1, 1, 0]}
    one = {"t32-41": [1, 2, 0], "t42-51": [0, 1, 0]}
    assert analyze5.decision(_renewal(zero, both)).startswith("RENEWS")
    assert analyze5.decision(_renewal(zero, one)).startswith("NOT ENOUGH")
    assert analyze5.decision(_renewal(both, both)).startswith("NOT ENOUGH")


def test_engagement_pools_seeds_and_counts_producers():
    def seed(rejected, attempts, made):
        row = {
            "agent_turns": 10,
            "rejected": rejected,
            "make_attempts": attempts,
            "units_made": made,
            "ops": {"make": attempts},
            "rejection_reasons": {"missing_input": rejected},
        }
        return {"control": {"windows": {"post": row}}}

    out = engagement({401: seed(9, 0, 0), 402: seed(3, 4, 2)}, "control")
    assert (out["turns"], out["rejected"], out["units_made"]) == (20, 12, 2)
    assert (out["seeds_producing"], out["seeds"]) == (1, 2)
    assert out["reasons"]["missing_input"] == 12
