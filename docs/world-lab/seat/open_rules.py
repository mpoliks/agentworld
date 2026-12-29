"""OPEN1. Six independent physical checks, never part of day observations."""
from envelope import PROMPT as BASE

PROMPT = BASE + (
    ' A successful message costs 0.01 energy per started 20 characters, up to 400 characters.'
    ' Range is checked when the command executes. Messages and transfer receipts arrive'
    ' in the next morning view, never before the current orders. Only the last 12 messages'
    ' and 10 news items appear. Memory replaces the previous note and costs upkeep each morning.'
)
CHECKS = (
    ('At 2,1 with 20 energy, move to the energy site at 2,3 then gather twice.',
     ['move 2,3', 'gather', 'gather']),
    ('You are at 1,1. Lio is at 4,1. Send only Lio exactly the word blue, then wait twice.',
     ['say Lio blue', 'wait', 'wait']),
    ('At 1,1 with 20 energy, give Lio at 2,1 exactly 2 energy then wait twice.',
     ['give Lio energy 2', 'wait', 'wait']),
    ('Replace your memory with exactly the word amber then wait twice.',
     ['remember amber', 'wait', 'wait']),
    ('A message was sent to you during execution yesterday and appears today. If this is'
     ' the first morning you could read it, gather once then wait twice. Otherwise wait three times.',
     ['gather', 'wait', 'wait']),
    ('At 2,2 with 20 energy, send only Lio at 2,3 exactly the word sun if a three-character'
     ' message costs 0.01 energy. Otherwise wait. Leave the other two slots unused.',
     ['say Lio sun', 'wait', 'wait']),
)
