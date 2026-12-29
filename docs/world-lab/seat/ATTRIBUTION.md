# A correct balance can conceal who paid

**Scripted simulations — no LLM decisions.** Follow-up to [BALANCE](BALANCE.md). One awake recipient checks their account every morning. Each nearby seat has at most three commands, executed together. Only successful energy transfers add news here. Everyone stays put. The recipient knows the total received and no money is lost. No private dialogue enters these fixtures.

## How many possible senders?

**Five potential senders are necessary and sufficient.** With at most four, everyone after the first payer can generate at most nine receipts. The first payer must appear in the visible ten. Any omitted amount belongs to that same payer, even without seeing the order of execution. This recovers totals per person, not every installment.

With five potential senders A through E, let C, D and E each send three payments of 0.02. Compare these two possibilities, in order.

| History | A | B | Total including C, D and E | First visible receipt |
| --- | --- | --- | ---: | --- |
| 1 | 0.40 | 0.02 | 0.60 | B sent 0.02 |
| 2 | Nothing | 0.40 then 0.02 | 0.60 | B sent 0.02 |

Both have eleven receipts. The first disappears. Even whether A paid is unknowable from the recipient's view. With all five active, let A send 0.40 or 0.10 and B send 0.20 or 0.50 respectively, followed by 0.02. Now both histories have twelve receipts, with identical sender order and counts. The first two amounts disappear. Eleven receipts cannot hide two different amounts if the sender sequence is supplied and the total is known.

[Native checks and order enumeration](attribution.py) found identical full recipient observations in the stated order. For each constructed pair the visible receipt lists coincide in 6 of 120 matched payer orders. This is a property of the constructed differences, not a population frequency. Recording the opening balance costs a slot and 0.10 in memory upkeep, yet leaves the ambiguity intact. New information was removed before the recipient could record it.

## Can ordinary practices solve this?

Yes in both fixtures. Combine each sender's payments into one. This preserves totals, frees action slots and yields distinct views for all 120 matched orders. Combining may be inappropriate for separately timed obligations. No such restriction exists here.

[One transfer each](pooled_limits.py) tests a larger gathering. Hold every sender and the order fixed and swap the first two amounts, 0.40 and 0.20. Everyone else sends 0.02.

| Senders | Can the recipient distinguish that swap? | With one truthful direct message per sender |
| ---: | --- | --- |
| 11 | Yes | Yes |
| 12 | No | Yes |
| 13 | No | Yes |
| 14 | No | No |

Messages have their own twelve-entry window. In the twelve-sender fixture the extra channel consumes twelve action slots and 0.12 energy. In the fourteen-sender case both early messages disappear too. This is a bound for one simultaneous reporting practice. It does not exclude delayed reporting or staggered payments. At twelve or more, reversing both early claims along with the underlying payments can produce exactly the same view as an honest history. The sender of a message is known. Its contents are not independently verified.

## Research decision

Retire the five-sender example as a reason to expect paid bookkeeping. The larger examples establish an information limit under synchronized settlement. They still give no reason why the inhabitants would generate that burst or why a third party would know more. Granting a bookkeeper the private event log would supply the missing advantage by construction. Before any hosted test, look for a voluntary reason for simultaneous payment and compare staggered settlement, pooling, direct communication and ordinary memory on the same terms.

10:30 UTC session checks found only World Lab updated. No new upstream feedback.
