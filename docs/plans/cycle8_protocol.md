# C8 · Internal prospective decision sheet

Audit b442c03, static design and exhaustive checks 54139da, exploratory
history 0c3b6a1. Exclude 120000–24. Guarded CPU only. Freeze before
generation and push separately. No shared protocol merge or external review.

192 new histories 121001–121192. One independent network, hazard draw and
indexed shock tape per history. Eight downstream firms, n uniform over 3–8
dependent lanes, failure hazard uniform on [.12,.52). Both are pseudo-random
functions of seed, fixed and known. Each day is a dispatch and ballot.
1,000 days, average within history before pairing. Include all histories,
even where nothing fails or nothing passes. No adaptive exclusions.
Use two-sided paired t intervals df 191 at 1−.05/3 for three comparisons.
A lower bound above zero supports direction, above the specified minimum
supports material size. Report all failures. These are stylized units.

1. Supplier exposure vs identical fully reroutable lanes (bare minus
   isolate) increases mean individual yes share by more than .15.
2. Opening two-unit buffers and replenishment reduce funded periods
   (bare minus buffer) by more than .12.
3. At equal buffered capacity a shared outage increases funded periods
   relative to independent outages (commonStock minus splitStock) by
   more than .02. Require equality of commonStock with buffer in funded
   share and deliveries to rule out ownership labels alone.

Pilot SD .435 and .064 for the last two. At 192 histories approximate
80% power against zero for .103 and .015. First contrast bounded [0,1],
worst-case SD .502, approximate 80% sensitivity .118. Power against zero
does not guarantee crossing materiality cutoffs.

Secondary pointwise analyses only. Matched forced on/off, rerouting,
longer leads, private leases and combined mechanisms. Preserve distinct
rights to backups. Extend the first 32 histories to 10,000 decisions
and first eight to 100,000 with a reduced menu. Preserve prefixes.
Store one local detailed path. No new independent observations. Use
the unchanged plan after technical interruption. No model inference.
