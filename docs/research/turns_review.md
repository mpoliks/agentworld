# Homes turns · independent H6 review

## Archived model games

On 6479ea3, `python -m scripts.astra.turns_audit` reproduces both committed score objects from 24 JSON records in scratch storage. The archive lacks morning checkpoints. Archive membership stands in for the checkpoint completion check. The audit cannot independently certify why shortened games ended. Missing days contribute zero as in the published scorer.

**One denominator needs correction.** On kept-2 map 326, Gild-9 leaves on day one and creates Nero. The final homes list grows to five. Multiplying by twelve creates twelve fictitious founders. The log shows 235 awake founder-days, giving 235/480 (48.96%) instead of 235/600 (39.17%). Freeze identities at initialization. Here first-day names with numeric suffix 1–12 recover 48 founders per game. No source or published scores changed.

Recounting without intermediate rounding gives 56.39% simultaneous and 79.36% sequential (+22.97 pp), compared with the posted +23.8 pp. Swaps rise from 0.333 to 5.750 (+5.417). Both improve on all six maps, exact two-sided p=2/64 each. Removing 321 leaves +19.58 pp and +3.2 swaps, with only five maps and a minimum two-sided p of 0.0625. The simultaneous held mean moves to 56.25% and plain is 56.53%. The failed Offers swap test is unaffected. Run order, different visibility and sequential actions still limit inference.

[Recount](turns_audit.json) rows give founder-days, swaps, day-one composed units (one side), days observed. The 116 vs 112 comparison applies to plain games. Pooling both reservation settings gives 116.66 vs 119.56. In simultaneous vs sequential order, day-one amber inputs fall from 72.59 to 67.20 while chalk rises from 44.38 to 56.66. Founders finish day one at 5.33 vs 5.42 distinct sites, with 1.67 vs 3.33 people above eight slots summed over sites. Actual day-two shifts are 27.58 vs 28.00. The whole-game shift gap could reflect longer survival. No clear early dispersion advantage appears in these pooled snapshots.

## Scripted simulations — no LLM decisions

Exploratory, after seeing model scores. Run `python -m scripts.astra.turns_controls` in a single process. [Summary](turns_controls.json) keys give fallback, placement (0 first site, 1 split, 2 second site), input pairs and amount per input per member. Values give awake percent, paired difference vs no composition in pp, its map-level standard error, mean awake on day ten, games with nobody awake then, and mean shifts. The runner also prints per-map counts in ascending seed order (awake member-days, final awake, shifts).

24 fresh maps 884100–884123, four swarms of twelve over ten days. Day one uses fixed simultaneous plans and a map/day shuffle for execution. Everyone moves to a local site. All members combine the specified inputs blindly or skip composition. Days 2–10 attempt one shift per awake member at the chosen site. Ordinary thinking charge, no trade, no subsequent joining or repositioning. Split means six per site. The fallback is the fraction of misaligned strength usable for another need. Both availability and spending change together, skipping zero-rate inputs on partial thinking charges. Same initial maps and daily ordering, subsequent engine random draws can diverge. Every run checks day-one execution and conservation.

In a pilot, 2 units of blue and dun could leave insufficient travel resources. The single-pair grid therefore uses 1 and 1.75. Composition also costs reach, so the no-composition comparison includes that cost. We added the second crowded site and a mixed-recipe grid after inspecting the first results.

| Fallback | No joining | 1 each | 1.75 each |
|---|---:|---:|---:|
| Zero |71.88 / 71.88|65.01 / 65.01|55.74 / 55.76|
| One fifth |97.42 / 99.31|92.62 / 98.13|82.85 / 94.84|
| Half |100 / 100|99.95 / 100|99.92 / 100|

Values are mean percent awake, crowded (average both destinations) / split, averaging the three single recipes equally. With one-fifth fallback at 1.75 units, 15/144 crowded runs and 0/72 split runs ended fully asleep. Fourteen of those 15 used blue and dun. These are repeated conditions on 24 maps. Removing substitution entirely left even all no-join controls asleep by day ten. Raising it to half nearly saturates the measure and may eliminate meaningful scarcity.

**Can blind joining at the observed volume explain the decline?** A mixed control combines 2.5 per member for 120 units per game. Each swarm divides six and six between complementary recipes, consuming 15 of each raw input per swarm. We test all three pairings with fixed total input. At one fifth, mean awake spans 91.83–93.80% crowded and 98.13–98.72% split. The same volume can coexist with high survival. Preassigned recipes balance inputs even though members act blindly. This does not rule out unbalanced composition, repeated decisions or costly thinking as causes. The entire grid has 2,160 trajectories on just 24 maps.

Next isolate later actions by replaying the first-day choices against a common subsequent policy, holding the thinking charge fixed. Compare depletion by input and site occupancy before the first shortage. Changing fallback to half now would make it hard to distinguish policies.

## Inkling held wording · fixed questions with model responses

[Gate frozen at 2fcbb64](../plans/homes_held_gate.md). **Failed**, seller 5/12, buyer 8/12. Three responses hit the length limit and eight completed responses missed at least one field. [Case errors](held_gate.json). Twenty-four requests, no retries, USD 0.01258272, no outstanding charges in the ledger. Offline replay matched exactly. No games authorized by this result. The earlier unreserved questions differed in fields and cases so the contrast cannot isolate wording.

## Data-only validation and operational limits

Run `python -m pytest -q scripts/astra/test_held_gate.py scripts/astra/test_turns_controls.py engine/tests/test_native_homes.py`. Independent small-domain checks agree with all four answer validators across 512 subsets each. Domains use a 3×3 grid, two varying coordinates for caps, and integers 1–9 for the two scalar tasks. This is bounded mathematical agreement. No untrusted code ran.

The Linux runner specifies namespaces, resource limits and a reduced-privilege process. Static inspection on macOS cannot establish isolation. Keep program execution on a dedicated disposable worker with no secrets or mounted project data, disabled networking, external job limits and fail-closed startup checks. No runtime security certification.
