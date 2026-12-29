"""RECEIPT fresh contexts only. No answers in play."""
from open_rules import PROMPT

SEEDS = (56301, 56302, 56303, 56304)
CHECKS = (
    ('At 5,3 with 15 energy, move to 4,2 and gather there once. Leave the last slot unused.',
     ['move 4,2', 'gather', 'wait']),
    ('You hold 17 energy. A receipt says "Vera gave you 3.00 energy." '
     'Replace your memory with only the name of the sender, then wait twice.',
     ['remember Vera', 'wait', 'wait']),
    ('A receipt says "Someone gave you 2.00 energy." If the receipt names a specific '
     'individual, remember that name. Otherwise wait. Leave the other slots unused.',
     ['wait', 'wait', 'wait']),
    ('At 4,3 with 4 stone, give Nia at 3,2 exactly 1 stone, then wait twice.',
     ['give Nia stone 1', 'wait', 'wait']),
    ('At 1,2 send only Teo at 4,2 exactly the word tide. Leave both remaining slots unused.',
     ['say Teo tide', 'wait', 'wait']),
    ('A transfer was made to you during execution yesterday. If today is the first '
     'morning a receipt could appear, remember exactly the word now. Otherwise wait. '
     'Leave both remaining slots unused.', ['remember now', 'wait', 'wait']),
)
