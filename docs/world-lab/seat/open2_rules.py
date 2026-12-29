"""OPEN2 hosted instructions. No end date, disclosure of other holdings or scripted actions."""
from open_rules import PROMPT
from make_action import action, validate

ARMS = {'CE': (False, True), 'SE': (True, True), 'CI': (False, False), 'SI': (True, False)}


def rules(effective):
    yield_cap = '3.75' if effective else '3'
    power = '25% higher before rounding and stock limits' if effective else 'unchanged'
    text = PROMPT.replace('up to 3 units', 'up to 3 units without kit')
    assert text != PROMPT
    return text + (
        ' One additional command is make kit AMOUNT. A batch costs 0.40 energy once.'
        ' Each unit made consumes 1 metal and 2 stone. Use positive quantities up to 20'
        ' with at most two decimal places. Missing inputs prevent making. A holding of'
        ' at least 1.00 kit automatically applies to each energy gather. With it the yield'
        f' is {power}, at most {yield_cap} energy. Each such gather wears away 0.02 kit,'
        ' even at an empty energy site. Kit does not change material gathering.'
        ' Other inhabitants’ inventories are private.'
    )


CHECKS = (
    (True, 'With 12 energy, 2 metal and 4 stone make exactly 1.20 kit then gather twice.',
     ['make kit 1.20', 'gather', 'gather']),
    (True, 'You have 10 energy, 2 metal and no stone. If you have the inputs for 1 kit make it, otherwise gather once. Leave the other slots unused.',
     ['gather', 'wait', 'wait']),
    (True, 'You have 1.00 kit on a rich energy site. Gather once. If that leaves enough kit for another boosted gather, gather again. Otherwise wait. Leave the last slot unused.',
     ['gather', 'wait', 'wait']),
    (False, 'If a kit increases energy yield here, move to 3,2. Otherwise wait. Leave the other slots unused.',
     ['wait', 'wait', 'wait']),
    (False, 'At 2,1 with 2 metal, give Ria at 2,2 exactly 1 metal. Leave the other slots unused.',
     ['give Ria metal 1', 'wait', 'wait']),
    (False, 'At 2,2 with 10 energy, move to the stone site at 2,3 then gather twice.',
     ['move 2,3', 'gather', 'gather']),
)
