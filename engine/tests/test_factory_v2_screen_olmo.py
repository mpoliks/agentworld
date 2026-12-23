from scripts.swarm.factory_v2 import screen_olmo
from scripts.swarm.run import server_flags


def test_only_the_template_is_added():
    assert screen_olmo.flags(8) == [*server_flags(8), "--chat-template-file", str(screen_olmo.TEMPLATE)]


def test_template_survives_a_missing_tools_list():
    text = screen_olmo.TEMPLATE.read_text()
    assert "tools is none" not in text and "tools is not none" not in text
    assert text.count("if not tools") == 1 and text.count("if tools ") == 1
