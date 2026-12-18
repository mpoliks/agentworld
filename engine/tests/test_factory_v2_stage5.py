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
