# C7 · Prospective internal decision sheet

[Derivation](cycle7_design.md) before pilot 59dce24. Exclude 111000–16.
Threshold at L=H=5, b=1 is p=.2043242554. Pilot standard deviations
.51235, .51235, .30741. At n=192 marginal power against zero is about
83% at .125, .125 and .075 respectively using rounded-up SDs. Add
single-dimension preference ablations before freezing. No shared protocol
merge. Branch-frozen validation conditional on this CPU model.

Use all 192 seeds 112001–112192. One paired average per initial history,
including zero congestion. 100 epochs (10,000 modeled days), twenty votes
unless contract says otherwise. Time zero precedes the first reassignment.
With probability .25 before each subsequent epoch uniformly permute the
eight positions. Transitions and lotteries indexed independently. One
lottery priority per position each epoch. Approve with five yes votes.
Correct stationary forecast over the full current lease unless specified.
No knowledge of future shocks. Stop arm has an unannounced permanent halt
before epoch index 50. Updated voters immediately learn the new regime.
Learners observe only reset notices with a Beta(1,3) prior.

Three paired t intervals with 191 degrees of freedom, two-sided marginal
1−.05/3. Require the lower bound above zero for direction and above the
following threshold for materiality. Report all failures and contrary signs.

1. Funded fraction, quarter minus fixed, above .125. This is a geometric
   prediction about the distribution of network loads.
2. Fraction funded without a single interruption from inception, quarter
   minus mixed, above .125. Types drawn independently once per person.
   Mixed applies all four dimensions in model.mjs, fixed through time.
3. Post-stop funded fraction, stopLearn minus stopCorrect, above .075.
   Both arms have the same shock history. Learning before the stop differs
   too. This tests residual belief effects, not irreversible state changes.

All else descriptive. Extend the first 32 histories to 1,000 epochs and
the first 16 to 10,000 epochs with seven selected arms. Reuse tape prefixes.
Describe survival conditional on founding, first failure and censoring,
renewals, late vs early funding, turnover, personal incidence, nulls and
matched controls. No additional independent observations from extensions.
Keep one local trajectory. No interim selection. Restart unchanged guarded
jobs after technical interruption. No production feedback or inference.
