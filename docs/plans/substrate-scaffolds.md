# Substrate scaffolds — constructed geometry as the regime signal

A new dashboard render layer that promotes engine events into persistent
3D objects on top of the icosphere. The substrate stops trying to carry
the entire visual signal of regime difference through two scalar
deformations (heightmap + EBI chaos morph) — which collapses ten presets
onto two visual basins (calm round, bristly lobe) — and the new layer
takes over by building qualitatively distinct architecture per regime.

The principle: every engine signal that today reads as a faint scalar
on the substrate becomes a constructed object the eye can categorise
without conscious effort. Folds → spires. Firms → platforms. Cabals →
enclave walls. Sector welfare → pylons. Sector-pair trade → bridges.
Compute pressure → erosion. The intricacy is the point — "gorgeously
intricate and detailed scaffolded objects built on top of a given
topology" was the user phrase that anchored this plan.

The plan supersedes the EBI-threshold + sector-gain-bump tuning
recommendation from the start-similarity audit. Those tuning fixes
remain useful, but they were the wrong layer to fix; this is the right
layer.

---

## 0. Starting context for a new agent

If you are a fresh Claude session opening this file for the first time,
here is what to know before reading the rest.

**Where this work happens.** All code, docs, and commits live in the
agentworld sub-repo at `/Users/marek/Documents/economy and ecology/agentworld/`.
The outer `economy and ecology` repo carries agentworld as a gitlink;
do not bump the outer pointer — the user does that themselves.

**What problem this solves.** Marek's complaint: every scenario in the
sandbox starts looking the same. The audit found three stacked causes:
(1) every preset reuses `spatial_sandbox()` with fixed seed=24601 and
zeroes the heightmap on restart, so the first ~30 ticks are mechanically
identical; (2) ticks 30–200 are visually identical because the EBI
chaos-morph threshold sits at 2.0 and the calm presets all stay under
it; (3) the only two steady-state geometries the substrate can produce
are "round + speckled" and "bristly lobe," so even when the engine
states diverge, the surface flattens them onto a single visual axis.

**Why scaffolds instead of bigger continents.** Boosting
`SECTOR_TOPO_GAIN` and dropping the chaos threshold are easy fixes but
both still rely on one scalar height field. Scalar values encode
intensity, not kind — a high-α regime and a high-friction regime push
the substrate "harder" in incomparable directions, and the heightmap
squashes both onto a single axis. Constructed objects (spire vs.
platform vs. wall) carry qualitative categorical distinctions that the
eye reads instantly without effort.

**Existing render layers to repurpose, not duplicate.** `folds.js`
already receives per-fold events and places translucent rings at
random cast-member faces — the per-tick face-selection and lifecycle
machinery are correct, just rendered as rings rather than vertical
geometry. `firms.js` already maintains `castIdxByFirm` and per-firm
member sets. `cluster_overlay.js` already paints cabal patches.
`surface.js` exposes `faceCentroids`, `sectorAnchors`,
`vertDisplayAlt`, and `radius`. The scaffold layer reads those, does
not duplicate them.

**Build + repurpose principle.** Add `scaffolds.js` as a new
subsystem; default it OFF behind a `?scaffolds=1` URL flag so the
Sobol baseline + the default visual stay bit-identical. Listen to the
same SSE events the current renderers consume; do not change the
engine.

**Read order.** §1 (vision and signal→object table) →
§3 (Week 1 scope, where work starts) → §4 (Weeks 2–3).

---

## 1. Vision — what each preset becomes

The substrate stays a substrate. Scaffolds grow on it. A regime is
visible from across the room because the *architecture* is different,
not because the sphere is differently bumpy.

| Preset | Scaffold landscape |
|---|---|
| **coasean paradise** | Sparse plain. A handful of low scattered spires; no platforms; no walls. Reads as savanna. |
| **universal advocate** | Near-empty plain. A few well-built platforms; one moderate pylon. Reads as a *cared-for* commons. |
| **mission economy** | Central capitol. One large platform, one tall pylon at the coordinator sector; aqueducts running outward. Reads as a planned city. |
| **baroque cathedral** | Hilbert-curve forest of nested spires. Cabal walls enclose districts. Cloister pillars surround syndicate halls. Reads as Piranesi. |
| **exo-baroque singularity** | Cathedral, more so. Spires stacking to 10 levels. Bridges crossing bridges. Reads as the labyrinth. |
| **slop market** | Forest of *stunted* spires, dense but short. No platforms (firms can't form at low capability). Reads as a shantytown. |
| **hemispherical schism** | One sector grows a colossal pylon. The other 11 stay flat. Most cross-sector bridges absent; a few thick bridges remain inside the dominant hemisphere. Reads as a citadel above a sunken plain. |
| **pigouvian heavy** | All pylons clipped to a uniform ceiling; spires present but height-capped. Reads as a planned plateau. |
| **compute famine** | Almost no spires; the ones present are short and eroded. Reads as a drought-ravaged settlement. |
| **synthetic consumers** | Dense platforms stacked on each other (firms forming rapidly); bridge web saturated; spires of medium height. Reads as a hyperactive trading floor. |

These are direct geometric translations, not metaphors. Every
appearance above corresponds to a specific engine-signal pattern
listed in §2.

---

## 2. Signal → object mapping

Every constructed object listed below is driven by an engine signal
already on the SSE stream. The work is rendering, not new modelling.

| Engine signal | Currently rendered as | Scaffold object | Why it carries regime info |
|---|---|---|---|
| `folds_v2` per-depth + `n_sub_markets_added` | Translucent torus rings, fade in 60 frames | **Spire** at the spawn face. Cylindrical column, height ∝ `log(depth)`, diameter ∝ `value^(1/3)`. Decay ~150 ticks. | Fold density × depth distribution distinguishes baroque from coasean cleanly. |
| Fold cascade (parent fold → child fold within session) | Nothing | **Stacked spire**. Child spire grows on top of parent's capital. A depth-7 fold becomes a 7-storey tower. | Visual fractal mirrors conceptual fractal — the point of the α dial. |
| Firm (member set, lifespan) from `firms` event | Faint spoke lines | **Platform**. Thin polygonal plate at the convex hull centroid of member faces, hovering at altitude ∝ firm age. | Cross-sector firms vs. within-sector firms read as wide flat plates vs. tight discs. |
| Cabal (Louvain partition) | Translucent filled patch | **Enclave wall**. Low-relief extruded ring along cabal boundary edges, thickness ∝ intra-cabal edge density. | Cabal walls are the only way to *see* the population stratifying. |
| Syndicate (SBM secondary) | Outline + centroid dot | **Cloister of pillars**. Ring of slender columns outside the enclave wall. Spacing ∝ inverse cohesion. | Differentiates "tight cabal alone" from "cabal nested inside syndicate." |
| Per-sector welfare z-score | ±0.18 altitude bias | **Pylon**. Hex prism rising from sector centroid along the sector axis. Height ∝ `max(0, z-score)`, with floor 0 (suppressed sectors → no pylon). | Dominant sector grows a tower; flattened economy has none. |
| Sector-pair trade flow | Rifts/trenches between centroids | **Bridge / aqueduct**. Lit arc spanning the airspace between two sector centroids, geometric detail ∝ flow magnitude. Hidden below threshold. | Hemispherical schism = bridges absent. Synthetic consumers = dense web. |
| `norms.certified_fraction` | Nothing visible | **Pennant**. Tiny triangular flag on the caterpillar mesh for certified agents. | Certified-fraction shifts the texture of the cast without changing geometry density. |
| `compute.budget_per_tick` pressure | HUD readout only | **Erosion uniform**. Spires under compute famine spawn with rough/abraded silhouettes; compute-rich spires polished. | The constraint becomes the look of the constraint. |
| `mission.enabled` levy routing | Nothing visible | **Aqueduct** from mission-target sector pylon to the coordinator sector pylon. | Mission economy gets a literal aqueduct moving welfare on screen. |
| `pigouvian.tax_rate` redistribution | Wealth bar percentages | **Pylon clip**. Pylons exceeding `pylonCeiling` clipped flat at top. | "Flattened" regime becomes a literal mesa. |

That is nine new geometry types. Every preset hits a different
combination, and the combinations are visually orthogonal.

---

## 3. Week 1 — spires + pylons

Deliverable: a new `dashboard/sandbox/scaffolds.js` module that adds
the two highest-value object types (spire + sector pylon), wired
behind `?scaffolds=1`. Sufficient on its own to make exo-baroque,
baroque cathedral, hemispherical schism, and the default mid-state
visually distinct from coasean / universal advocate / mission /
slop / compute / pigouvian / synthetic — and even those calm presets
distinguish by sparsity of spires.

### 3.1 Module shape

```js
// dashboard/sandbox/scaffolds.js
export function createScaffolds(scene, surface, agents, opts = {}) {
  // Two InstancedMeshes: spires + pylons.
  // Spires: ~4000-instance pool, free-list allocation, decay over ~150 ticks.
  // Pylons: 12 fixed instances, one per sector; updated on every step event.
  return {
    handleFolds(ev),       // listen to folds_v2 events, spawn spires.
    setSectorZScores(zs),  // 12-length array, drives pylon heights.
    tick(),                // per-frame animation: spire fade + pylon ease.
    reset(),               // clear on restartRun.
    diagnostics(),         // for window.__sandbox.scaffolds().
  };
}
```

### 3.2 Spire spawn

Reuse the `folds.handleFolds` logic: distribute `n_sub_markets_added`
spawns across `per_depth`, pick a random cast member's `currentFace`,
place at the displaced face centroid. Spire-specific:

- Geometry: thin cylinder (`CylinderGeometry(1, 1, 1, 6)`), aligned to
  outward radial. Six sides — hex prism. Top tapered slightly via
  geometry scale or by using `CylinderGeometry(0.6, 1, 1, 6)` (radii
  set so the base is wider than the cap).
- Per-instance scale: width `= sphereRadius * 0.003`, height
  `= sphereRadius * 0.012 * (1 + 0.6 * log2(depth))`. Depth-1 → 0.012R;
  depth-7 → ~0.034R; depth-10 → ~0.048R.
- Per-instance position: face centroid offset outward by
  `RADIAL_OFFSET = 0.005R` so the base sits flush on the deformed
  substrate. Orient so Y-axis maps to outward radial.
- Lifecycle: fade-in 5 ticks, hold 100 ticks, fade-out 45 ticks
  (`TOTAL_LIFE = 150`). The longer hold (vs. fold rings' 60-tick life)
  is the architecture point — spires represent accumulated state, not
  just events.
- Color: monochrome dark grey `[0.18, 0.18, 0.20]`. No chromatic
  differentiation by depth — depth is communicated through height
  alone, per the user's "no color as differentiator" constraint.

### 3.3 Sector pylons

Twelve fixed-instance hex prisms anchored on `surface.sectorAnchors`,
heights driven by the existing per-step sector welfare EMA z-scores.

- scene.js calls `scaffolds?.setSectorZScores(weights)` at the bottom
  of `updateSectorTopography()` (the `weights` Float32Array is already
  computed there — pylons reuse the squashed-z array, no new compute).
- Per-pylon transform: position at `sectorAnchors[k] * sphereRadius *
  (1 + outwardOffset)`, where `outwardOffset` rises with the pylon's
  own height so the pylon sits on the substrate's outer surface, not
  inside it. Orient hex axis to the anchor's outward radial.
- Height: `max(0, z) * 0.18 * sphereRadius`. Suppressed sectors
  (`z < 0`) get zero-height pylons (invisible). One dominant sector at
  `z = 1.5` → pylon height ~0.27R, conspicuously taller than the
  sphere's surface bumps.
- Width: `0.025 * sphereRadius` — clearly visible but not blocking
  cabal/firm overlays behind.
- Color: same dark grey as spires.
- Ease: pylons interpolate toward the new height each tick at 10%/tick
  so a hemispherical-schism transition reads as a continent slowly
  rising over ~30 ticks, not snapping in instantly.

### 3.4 Wiring into scene.js

Five touch points in `dashboard/sandbox/scene.js`:

1. **Import.** Add `import { createScaffolds } from './scaffolds.js';`
   near the top of scene.js imports.
2. **URL gate + init.** In `main()`, after `initScene()` and before
   `animate()`, check `URLSearchParams.has('scaffolds')`. If true,
   `scaffolds = createScaffolds(scene, surface, agents)`.
3. **onFolds hook.** In `onFolds(ev)`, after `folds?.handleFolds(ev)`,
   add `scaffolds?.handleFolds(ev)`.
4. **Sector welfare hook.** In `updateSectorTopography(step)`, after
   the existing `surface?.setSectorActivityWeights?.(weights)`, add
   `scaffolds?.setSectorZScores?.(weights)`.
5. **Reset chain.** In `restartRun()`, after `folds?.reset()`, add
   `scaffolds?.reset()`. In `animate()`, after `folds?.tick()`, add
   `scaffolds?.tick()`.

### 3.5 Performance budget

- Spires: 4000 instances × 12 verts (hex prism) = 48K verts. One draw
  call (InstancedMesh). Matrix updates only on event/decay, ≤200 per
  tick. Negligible.
- Pylons: 12 instances × 16 verts (hex prism with caps) = 192 verts.
  Matrix updates 12/tick. Negligible.
- Total Week-1 budget: ~48K verts, two InstancedMesh draw calls. The
  existing 792K-face substrate dwarfs this.

### 3.6 Acceptance

Open `?scaffolds=1` and verify:

1. **Exo-baroque after ~60s of dwell**: a visible forest of spires
   covers the sphere, density correlated to the fold rate; the calm
   default at the same dwell shows ~10× fewer spires.
2. **Hemispherical schism after ~90s**: one sector pylon visibly
   towers above the others; the other 11 are at zero height.
3. **Coasean paradise**: <50 active spires at any time, all short
   (low depth). Pylons mostly flat.
4. **Reset between presets**: spires immediately clear; pylons ease
   to zero over ~10 ticks.
5. **No `?scaffolds=1`**: dashboard renders identically to today (no
   regressions to the default visuals).

---

## 4. Weeks 2–3 — platforms, walls, bridges, cascades, erosion

### 4.1 Week 2

- **Firm platforms.** Convex hull of member faces, triangulated as a
  thin polygonal plate hovering above the substrate. ~30 verts per
  firm at ~200 firms = 6K verts. Listen to the existing firm
  cast-snapshot stream that `firms.js` already consumes.
- **Cabal enclave walls.** Extruded ring along the cabal partition's
  boundary edges. ~50 verts per cabal at ~10 cabals = 500 verts. Reuse
  the boundary-edge set already computed in `cluster_overlay.js`.
- **Sector-pair bridges.** Cubic Bézier arcs between sector centroids
  for the hot pairs (top-K by flow). Hidden when flow < threshold.
  ~80 verts per arc at ~20 hot pairs = 1.6K verts. Listen to the
  existing `_sectorPairFlowEMA` already maintained in scene.js.

### 4.2 Week 3

- **Stacked spires (fold cascades).** Track the engine's
  `fold_per_depth_contribution` history per session; for each
  deepening at the same face, stack the child spire on the parent's
  capital. Geometry is the same spire, recursively transformed.
- **Compute erosion uniform.** A shader uniform on the spire material
  driven by `compute.budget_per_tick` — modulates noise amplitude on
  the spire silhouette. Famine spires read as rough/cracked.
- **Mission aqueduct.** When `mission.enabled`, render an explicit
  aqueduct (multi-segment beam) from the mission-source sector pylon
  to the coordinator sector pylon, with per-tick flow particles.
- **Pigouvian clip.** Vertex shader on pylon material clips heights
  above `pylonCeiling`, with `pylonCeiling` driven by an inverse
  function of `pigouvian.tax_rate * recycling_progressivity`.

### 4.3 Total final budget

~56K verts of new geometry, three InstancedMesh draw calls plus one
arc mesh. ~1% of the existing icosphere budget.

---

## 5. Cheap fixes that land in the Week-1 PR

The four tuning fixes from the start-similarity audit. All small,
none of them load-bearing once scaffolds are on, but each closes a
real gap in the no-scaffolds path:

- **`SECTOR_TOPO_GAIN` 0.12 → 0.30.** Existing continents become
  legible at the 1× zoom default. Risk: changes the visual default,
  which existing screenshots reference. Mitigation: keep the value
  conditional on `?scaffolds=1` for now; promote unconditionally
  after a week of internal use.
- **Seed lever in the controls panel.** Wire a numeric input to
  `LEVERS.seed` in scene.js (currently hardcoded `24601`). Restart on
  edit. Adds one control; structural lever per the existing
  data-kind convention.
- **EBI chaos threshold 2.0 → 1.6.** Find the `applyShape` /
  `_shapeChaosTarget` computation in scene.js and drop the EBI
  pivot. Mid-α presets read as visibly textured without going full
  baroque.
- **Pre-warm topography on Start.** Use the existing
  `alpha_ebi_curve.js` projection to seed `sectorBaseTarget` to the
  preset's predicted attractor before the engine's first emit, so the
  30-tick warm-up window where everything looks default disappears.

These four are independent from each other; ship whichever are ready.

---

## 6. Out of scope

- **Color differentiation** — explicitly out. The user's directive:
  "way more interested in like gorgeously intricate and detailed
  scaffolded objects built on top of a given topology." Architecture
  carries the signal, not chromatic gradients.
- **Engine changes** — none. Every signal needed is already on the
  SSE stream.
- **Camera changes** — none. The scaffolds are visible at the
  existing default zoom.
- **Per-agent geometry beyond pennants** — agents stay caterpillars.

---

## 7. File layout

```
agentworld/
└── dashboard/
    └── sandbox/
        ├── scaffolds.js         # new — Week 1 spires + pylons,
        │                          Week 2 platforms + walls + bridges,
        │                          Week 3 stacked + erosion + clip
        ├── scene.js             # +5 touch points (§3.4)
        ├── folds.js             # unchanged — read for face-pick logic
        ├── firms.js             # Week 2 reads castIdxByFirm
        ├── cluster_overlay.js   # Week 2 reads boundary edges
        └── surface.js           # unchanged — read faceCentroids,
                                   sectorAnchors, vertDisplayAlt
```
