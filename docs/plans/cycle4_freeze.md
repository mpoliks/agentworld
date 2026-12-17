# Cycle 4 · internal holdout decision sheet

The [prospective design](cycle4_design.md) governs. Market code e591ab4.
Exploration on 81001–81008 showed reserve costs at low risk, more links
under concavity, early service loss with later recovery, and a large
translation-cost effect. Simulate all 48 new seeds 82001–82048 as one block.
No interim analysis, selection, threshold or code changes. Do not call this
formal confirmation under the unmerged shared plan.

Risk panel uses true per-online-turn outage hazards 0, .02, .05, .10, .20,
.40. Hold repair probability at .20 per down turn. Equiprobable setup costs
3 and 8 stay fixed for each outage. At each hazard compare the informed
120-turn private optimizer (discount .93) to continuity, alarm (.40), 2
and 12 turns, .70 and .99 discounts, exponential utility (absolute aversion
.18), optimistic/pessimistic duration and severity, compulsory one-link
protection and no online investment. Compare each with its own uninterrupted
path under identical supply. Use a separate deterministic 0–1 grid at .01
spacing to report optimal renewal at two links with a live partner,
rebuilding from zero with service, and expected reserve versus nonmaintenance.
Report multiple bands. These calculations are model implications.

Primary risk check at .05: informed adoption of reliance requires fewer
online links AND higher expected lifetime W than compulsory reserve, with
lower onset fulfillment. Evidence of anticipation changing actions requires
a positive paired link contrast against continuity at .20. Compare the
direction of observed W to exact expected W. Falsify an unqualified
optimization penalty if risk-aware choices retain more capacity in some
settings. Label all other policy and frontier results descriptive.

N4 uses two independent rolling six-turn supplier registries. Standard is
primary, fragmented and lean are challenges. Apply the paired 5% criteria
in the design to both individual losses and the all-loss, local and shared
arms. Test normalized differences as ratio of paired means with reference
late never welfare re-estimated per bootstrap sample. Require lower bounds
above +5% for both late deficits and upper bound below +5% for the shared
deficit to support functional necessity. An upper bound below +5% for either
direct or decentralized deficit rejects that criterion. Otherwise inconclusive.
Record clone fidelity, entrant differences, early publication minus removal,
decentralized minus publication, standard minus fragmented decentralized
welfare, shared costs and voluntary uptake. Compare operator removal and
function removal separately. No obligation to find a dependence effect.

Use 20,000 paired seed bootstrap resamples, generator 20261217, percentile
95% intervals. Do not treat repeated buyers as independent. Report buyer
10th, median and 90th percentiles and counts of individual cumulative and
late W losses inside positive-mean seeds vs the matched reference. Track
late persistence separately in both last ten-turn blocks. Risk comparison
references are continuity and reserve. N4 reference is never served. Also
report repeat disruption counts, setup costs, recovery loss over the first
up to three restored turns before recurrence and outage-onset delivery.
Use an empirical Pareto comparison of mean lifetime W and onset fulfillment
at each positive hazard, excluding duplicated coordinates. No autonomy term.
