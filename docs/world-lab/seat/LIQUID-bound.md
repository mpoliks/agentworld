# Can temporary aid support a second producer?

Analytical plan. No model decisions. Compare survival, private gain and production separately. The [speech audit](SPEECH-audit.md) excludes many nominal choices from communication opportunities. Here stocks are initially empty so a short message displaces no harvest.

Two workers stand two tiles apart on distinct energy sites. Each begins empty and refills to 1.70 overnight under normal conditions. Use base flow 3.10, cap 1.70, no tools. At day one opening one private balance is either 1.18 or 1.40, the other is 5.00. Workers see positions, never the other's balance. The site stocks and renewal process are independent of balances. Movement remains free to choose. No property rights, loans, promises, credit scores or promised returns in the rules. Examine the default decline and a stationary-flow control. Do not equate renewable with permanent.

Bound these cases before any hosted work.

1. Can the low worker reach a first profitable draw after spending nothing? Can any solo action do better on an empty first day? Compare an unconditional transfer on the first day with one short report then a targeted payment on the next day. Respect timing, energy cost and the minimum 0.20 required before harvesting.
2. With two active workers each gathering twice daily, how long could both support themselves under normal renewal? Bound terminal renewal under the default decline. Show what a drought could invalidate.
3. For the first fully replenished day, enumerate solo use, including crossing to the other site. Compare joint output and each worker's attainable gain with and without a transfer. Ask whether a voluntary return can leave both ahead of their individual fallback. Check an in-place charging convention where efforts have no return. Do not mistake a feasible gift for a market.
4. Calculate when avoiding an unconditional payment could cover the material cost of a report. Include lost slots even if idle. Keep a negative result if payment without information or direct appropriation dominates.

## Results · arithmetic and rules only

[Calculation](liquid_bound.py) uses hundredths. The low worker wakes with 0.18 if idle. Neither gathering at an empty site nor moving can add energy. Waiting preserves energy, but leaves the worker unable even to initiate a 0.20 gather. The high worker wakes with 0.40. A day-one gift of 0.02 removes the shortfall without requiring a message.

A one-packet request costs 0.01, increasing the low worker's shortfall to 0.03. The donor reads the message next morning, gives in slot one while the recipient waits, and both can still gather twice. This timing is independent of shuffle order. The sender must already know or suspect the problem before seeing next morning's replenishment. At least two of six slots per worker can remain unused over these first two days. The report uses one slot and the transfer another, neither needs to displace a productive gather.

### A signal that conserves the resource

If the probability of low balance is p, a blanket gift costs the donor 0.02. A truthful request only in the low state costs the donor 0.03p. The donor spends less below p = 2/3, before any return. This is a private saving. The blanket gift simply changes who holds energy. The request actually destroys 0.01p in total.

There is an alternative within the same physical rules. Send 0.01 **to** the potential donor as the signal. The native transfer receipt arrives next morning and the donor now holds that extra 0.01. Sending 0.03 back restores access at net cost 0.02 to the donor, with no energy destroyed. This assumes a mutually understood code and trust. A transfer followed by a larger return would fit this signaling mechanism even without lending. It would be a mistake to classify that flow from direction and amount alone.

### Private and collective returns

At a full site the first draws are 0.88, 0.81 and 0.01. Among 27 three-slot solo plans, gathering twice nets 1.29 before upkeep. Even gathering once at each site and traveling nets only 1.20. With two active workers each can earn 1.29. The second worker unlocks additional output even when both sites are open to everyone. Gross draws for two dedicated workers total 3.38 versus 1.69 for one maximizing own energy. No-transfer here means the low worker cannot gather, not that the liquid worker can exclude anyone.

After an early 0.02 gift the low worker can gather twice and voluntarily return 0.03 in slot three. They close at 0.46 instead of going to sleep with 0.18. The donor closes at 4.30 versus 4.29 working alone. In other words both can gain under this schedule. Relative to keeping the gift, returning it costs the recipient 0.03. No direct incentive to return follows. If the recipient sends nothing back the donor loses 0.02 relative to solitary work. A request followed by next-day support leaves no free slot for a guaranteed same-day return after two draws.

### Time bounds

After upkeep the two-draw plan generates 0.29 per day per person, or 0.18 after one memory page and one short message. With decline disabled and no drought, even 0.55 times 3.10 restores a completely drained site to its 1.70 cap every night. This is a conditional indefinite self-provision path once both can start. Native drought multiplies renewal by 0.1. Even the seasonal peak then adds at most 0.45, so that guarantee disappears.

At default decline the maximum added on night d before rounding is 3.10 × 1.45 × 0.991^d. From night 753 even this is below half a hundredth and rounds to zero. This is an upper bound on the final renewal date, not a survival duration. No stationary indefinite energy economy exists for these two finite sites at the default decline. Full refills can fail much earlier. This matters for attributing eventual collapse to a social arrangement.
