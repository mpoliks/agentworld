# Is a message worth a slot before two workers set out?

Prospective analytical control. Two seats start at (2,3) and (5,3), within sight and speech. At (0,3) and (7,3) lie their respective private alternatives. The opposite one starts five tiles away, beyond sight. The common site at (3,5) is two tiles from each start. All three are untouched, nonrenewing and reachable. Each has one last slot before night then three slots the next morning. Start well funded. Treat upkeep as common. No programs, interference or transfers.

The center holds 1.85. Each side stock independently takes values 0.65, 1.05, 1.35 with equal probability. Compare direct plans with one crossing from the start and up to two draws per worker on either their side or the center. A competitive draw uses fair fresh order per phase. Count each gather fee, travel and one 0.01 short message per sender. Do not privilege speaking by assuming that movement is invisible.

1. Enumerate fixed private-information choices over side or center and zero, one or two draws. Include a stationary wait option. Compute the best joint blind convention over arbitrary role-specific rules depending on own stock. Randomization cannot beat the best deterministic pair for this objective.
2. Compare assignment to the center for the worker with weaker alternatives, breaking ties by role. Check both private payoffs with fair role rotation. Apply the same stock knowledge standard to traveling and messaging.
3. Seek a cheaper silent implementation using movement as a signal, visible next morning. If it achieves the same assignment, retire the layout as a test of material necessity for paid messages. Report whether coordination can still be studied. These are bounded policy comparisons. No assertion of global optimality over arbitrary native actions.

## Results · a silent convention attains the full assignment

[Exact calculation](crossing_bound.py) in hundredths. The side returns after direct travel and fees are 29, 49 and 79. Solo center yields 115. Averaged over the nine states, the joint returns are 1.281 for independent fair site choices, 1.673 for the best direct blind convention and 1.784 for informed assignment before messaging. Two short messages give 1.764, improving on the best direct blind convention by 0.0456 per person under fair role rotation.

But that comparison misses a silent option. Label the left worker A and the right B. A moves early to the side only at high stock. B moves early to the center only at low stock. Otherwise they wait. Each remaining worker can see whether the other stayed. If A left, B takes the center. If B left, A takes the side. If both stayed, A takes the center and B the side. In that last case A has low or middle stock, B has middle or high. The assignment is optimal even though neither knows both values. If both moved they are already correctly separated.

No site needs more than two profitable draws, so waiting until tomorrow to move sacrifices nothing here. The silent rule realizes 1.784. Retire this three-level layout as a test of material need for speech. It remains a useful counterexample to identifying absence of messages with absence of coordination.

## Next analytical check

Use four equiprobable private stocks 0.45, 0.82, 1.30 and 1.65. Keep the same center, actions, costs and geometry. Enumerate early side, center or wait codes, then delayed choices from own stock and observed early code. Compare the best restricted silent convention to a short report by each worker, and to reporting only for intermediate types. Skip hosted play if speech cannot improve on this silent benchmark. No general claim about optimal open-world signaling.

### Four levels · restricted advantage

[Enumeration](four_codes.py) gives side net returns of 9, 45, 74 and 109 hundredths. Sum joint gains in hundredths over the 16 states. Best fixed 2788. Best silent code in this class 3088. Informed 3117. Both always speaking yields 3085 and still loses to silent signaling. Reporting only at the two interior levels yields 3101. Each uses one short message for the two interior values, otherwise stays silent. The left worker moves to their side at the highest value and otherwise stays. The right moves to the center at the lowest and otherwise stays. Absence, location and any message then distinguish all relevant types. The short message can simply name the observed side stock. The workers must already share the convention, and a sender needs to retain their own observation or see it again.

The improvement over this restricted silent comparator averages 0.008125 jointly or 0.0040625 per worker after rotating roles. A tiny advantage is fragile to delays or longer messages. If the silent pair sends neither message, choosing center for the left in ambiguous cases loses 0.29 in the one state where the left has 1.30 and the right 0.82. A missed swap costs more than all 16 short reports in the selective policy. This is a feasibility calculation over the stated codes. It does not show messages are necessary among unrestricted policies or that agents have this prior.
