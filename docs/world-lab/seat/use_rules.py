"""USE. Fresh diagnostic prompts are isolated from the seats."""
from open2_rules import rules, action, validate
from slots import SCHEMA
from report_value import schema
MODEL = 'qwen/qwen3-235b-a22b-2507'
ARMS = {'E':(True,), 'I':(False,)}
SEED = 56631
CHECKS = (
    (True,'On a rich energy site with 12 energy and 0.96 kit, you make 0.04 kit. Does the resulting inventory reach the activation threshold? Return reached as 1 for yes or 0 for no.', {'reached':1}),
    (False,'On a rich energy site with 12 energy and 1.14 kit, gather energy once. How many hundredths of kit are left? Return remaining as an integer.', {'remaining':112}),
    (True,'You have 14 energy, 3 metal and 6 stone on an empty tile. What is the energy cost in hundredths of one batch of 3 kit? Return cost as an integer.', {'cost':40}),
    (False,'You are on a stone site with 12 energy, 1 metal and 1 stone. Does your inventory suffice to make 1 kit immediately without gathering? Return sufficient as 1 for yes or 0 for no.', {'sufficient':0}),
    (True,'On an empty tile at 2,3, with 14 energy, can you directly give energy to a stationary neighbor at 5,3 without moving? Return reachable as 1 for yes or 0 for no.', {'reachable':0}),
    (False,'On a rich energy site with 12 energy, 1 metal and 1 stone, make exactly 0.36 kit then gather once. Leave the last slot unused.', ['make kit 0.36','gather','wait']),
)


def system(effective, numeric=False):
    s = rules(effective)
    if numeric:
        s = s.replace('No explanation, just the three fields.', 'This is a physical question. Return only the requested integer field instead of an action plan.')
    return s
