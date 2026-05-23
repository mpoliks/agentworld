// Substrate scaffolds — Weeks 1-3 of docs/plans/substrate-scaffolds.md.
//
// A render layer that promotes engine signals into persistent vertical
// geometry on top of the icosphere. Where folds.js paints translucent
// flat rings that fade in ~60 frames, scaffolds.js builds hex-prism
// architecture (spires, pylons, walls, platforms, bridges) that holds
// long enough to read as scaffolding rather than per-event pulses.
//
// All geometry is state-driven, not preset-driven. The module reads:
//   - folds_v2 SSE events (per-depth aggregates) → spires
//   - per-step real_welfare_per_sector_step (via scene.js z-scores) → pylons
//   - cluster partition (Louvain, per cast snapshot) → cabal walls
//   - firm membership (per cast snapshot) → platforms
//   - _sectorPairFlowEMA (12×12 trade-flow matrix) → bridges
//   - pigouvian lever state → pylon mesa-clip
// No preset name reaches this file. Identical lever values produce
// identical scaffolds whether they arrived via a preset click or a
// manual slider drag — verified live.
//
// Default OFF behind ?scaffolds=1. See docs/plans/substrate-scaffolds.md.

import * as THREE from 'three';

// ---- Spire lifecycle (Week 1) -------------------------------------------
const SPIRE_FADE_IN = 5;
const SPIRE_HOLD = 100;
const SPIRE_FADE_OUT = 45;
const SPIRE_TOTAL_LIFE = SPIRE_FADE_IN + SPIRE_HOLD + SPIRE_FADE_OUT;
const SPIRE_SPAWN_CAP_PER_TICK = 80;
const SPIRE_WIDTH_FRAC = 0.0030;
const SPIRE_BASE_HEIGHT_FRAC = 0.012;
const SPIRE_DEPTH_GAIN = 0.6;
const SPIRE_RADIAL_OFFSET = 0.005;

// ---- Pylon (Week 1) -----------------------------------------------------
const PYLON_WIDTH_FRAC = 0.025;
const PYLON_HEIGHT_GAIN = 0.18;
const PYLON_RADIAL_OFFSET = 0.002;
const PYLON_EASE_RATE = 0.10;
// Mesa ceiling — pigouvian clip baseline. When pigouvian.tax_rate ×
// recycling_progressivity goes high enough, pylons clip at this
// height and the regime reads as a planned plateau. Off (Infinity)
// when redistribution is weak.
const PYLON_CEILING_FLOOR = 0.04;     // ≈ 22% of max pylon height
const PYLON_CLIP_KICKIN = 0.02;       // tax_rate × prog above this → clip engages

// ---- Cabal wall (Week 2) -----------------------------------------------
const WALL_WIDTH_FRAC = 0.0055;
const WALL_HEIGHT_FRAC = 0.008;
const WALL_RADIAL_OFFSET = 0.001;
const MAX_WALLS = 3000;

// ---- Firm platform (Week 2) --------------------------------------------
const PLATFORM_RADIAL_OFFSET = 0.004;
const PLATFORM_BASE_RADIUS_FRAC = 0.006;   // radius for a 3-member firm
const PLATFORM_PER_MEMBER_FRAC = 0.0015;   // additional radius per member
const PLATFORM_THICKNESS_FRAC = 0.0015;
const MAX_PLATFORMS = 500;
const MIN_FIRM_MEMBERS = 3;

// ---- Sector-pair bridge (Week 2) ---------------------------------------
const BRIDGE_TUBE_SEGMENTS = 24;
const BRIDGE_RADIAL_SEGMENTS = 6;
const BRIDGE_BASE_RADIUS_FRAC = 0.0035;
const BRIDGE_BOW_FACTOR = 1.22;          // midpoint of arc this far from origin
const BRIDGE_FLOW_THRESHOLD = 0.10;      // match scene.js SECTOR_PAIR_FLOW_THRESHOLD
const BRIDGE_VISIBILITY_EASE = 0.15;     // per-frame opacity interpolation

// Monochrome neutral. No chromatic differentiation — architecture
// carries regime signal through silhouette, not hue.
const SCAFFOLD_COLOR = new THREE.Color(0.18, 0.18, 0.20);
const SCAFFOLD_COLOR_LIGHT = new THREE.Color(0.34, 0.34, 0.36); // walls / platforms

const MAX_SPIRES_DEFAULT = 4000;

export function createScaffolds(scene, surface, agents, opts = {}) {
  const radius = opts.sphereRadius ?? surface.radius ?? 700;
  const maxSpires = opts.maxSpires ?? MAX_SPIRES_DEFAULT;
  const { faceCentroids, faceAdjacency, sectorAnchors, vertDisplayAlt, vertIds } = surface;
  const sectorCount = surface.sectorCount ?? 12;

  // ---- Shared math scratch ----------------------------------------------
  const _mat = new THREE.Matrix4();
  const _pos = new THREE.Vector3();
  const _quat = new THREE.Quaternion();
  const _scale = new THREE.Vector3();
  const _yAxis = new THREE.Vector3(0, 1, 0);
  const _outward = new THREE.Vector3();
  const _zero = new THREE.Matrix4().makeScale(0, 0, 0);

  function orientToOutward(x, y, z, outQuat) {
    _outward.set(x, y, z).normalize();
    outQuat.setFromUnitVectors(_yAxis, _outward);
  }

  function displacedFaceRadius(f, altScale, globalAlt) {
    if (!vertDisplayAlt || !vertIds) return radius;
    const b = f * 3;
    const avgAlt = (vertDisplayAlt[vertIds[b + 0]]
                  + vertDisplayAlt[vertIds[b + 1]]
                  + vertDisplayAlt[vertIds[b + 2]]) / 3;
    return radius * (1 + (avgAlt + globalAlt) * altScale);
  }

  // ---- Filigree geometry builders ---------------------------------------
  // Each scaffold class gets its own LatheGeometry built from a hand-drawn
  // 2D profile. With 6 radial segments the silhouette is hex-faceted —
  // dense banding + capitals + finials read as ornate stone columns
  // rather than the previous flat hex prisms. Vertex colors are baked
  // per-Y so bands appear darker than the trunk, capitals appear
  // lighter, finials lightest — pseudo-shading without scene lights.
  //
  // Convention for every profile:
  //   - Y axis runs base (y=0) → tip (y=1).
  //   - X is the radius at that height; max radius ≤1.15 keeps the
  //     instance scale predictable.
  //   - The first profile point's Y should be 0 and the last's should
  //     equal 1 — instance Y-scale then equals the world-height of the
  //     object exactly.
  //   - Open bottoms (first point with X>0) are fine: the base of every
  //     scaffold sits on the substrate, hidden.

  function _bakeVerticalGradient(geom, stops) {
    // Bakes vertex colors by Y coordinate. `stops` is an array of
    // [yThreshold, [r,g,b]] entries, sorted by y ascending. Each
    // vertex picks the color of the highest threshold ≤ its y.
    const posAttr = geom.attributes.position;
    const nVerts = posAttr.count;
    const colors = new Float32Array(nVerts * 3);
    for (let i = 0; i < nVerts; i += 1) {
      const y = posAttr.getY(i);
      let pick = stops[0][1];
      for (let s = 0; s < stops.length; s += 1) {
        if (y >= stops[s][0]) pick = stops[s][1];
      }
      colors[i * 3 + 0] = pick[0];
      colors[i * 3 + 1] = pick[1];
      colors[i * 3 + 2] = pick[2];
    }
    geom.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  }

  function _profileToLathe(points2d, segments) {
    // Convert [[x, y], ...] into Vector2 list and build a LatheGeometry.
    // We don't reuse THREE.Vector2 instances — LatheGeometry retains
    // references when generating its geometry.
    const pts = points2d.map((p) => new THREE.Vector2(p[0], p[1]));
    return new THREE.LatheGeometry(pts, segments);
  }

  // Spire — campanile silhouette. Three offset ring-bands plus a flared
  // capital and a hex pyramid finial. 11 profile points × 6 segments
  // ≈ 77 verts per instance. 4000 instances × 77 = ~310K verts in one
  // InstancedMesh draw call.
  const spireProfile = [
    [0.85, 0.00],
    [1.10, 0.05],   // ring 1 out
    [1.10, 0.08],   // ring 1 top
    [0.85, 0.11],
    [0.80, 0.40],
    [1.00, 0.45],   // ring 2 out
    [1.00, 0.48],   // ring 2 top
    [0.75, 0.55],
    [0.90, 0.75],   // capital
    [0.30, 0.92],   // finial taper
    [0.00, 1.00],   // tip
  ];
  const spireGeom = _profileToLathe(spireProfile, 6);
  _bakeVerticalGradient(spireGeom, [
    [0.00, [0.11, 0.11, 0.13]],   // dark base + ring shadows
    [0.13, [0.18, 0.18, 0.20]],   // trunk
    [0.42, [0.11, 0.11, 0.13]],   // ring 2 shadow band
    [0.50, [0.18, 0.18, 0.20]],   // upper trunk
    [0.72, [0.28, 0.28, 0.32]],   // capital highlight
    [0.90, [0.40, 0.40, 0.44]],   // finial highlight
  ]);

  // Pylon — multi-tier obelisk with stepped base, banded shaft, capital,
  // pyramid crown. 12 instances total so we can afford density.
  const pylonProfile = [
    [1.40, 0.00],
    [1.40, 0.05],
    [1.20, 0.06],
    [1.20, 0.09],
    [1.00, 0.10],
    [1.05, 0.13],   // lower band
    [1.05, 0.16],
    [1.00, 0.17],
    [0.90, 0.50],
    [1.00, 0.55],   // mid band
    [1.00, 0.58],
    [0.90, 0.60],
    [0.85, 0.80],
    [0.95, 0.85],   // capital
    [0.95, 0.90],
    [0.85, 0.92],
    [0.65, 0.95],
    [0.00, 1.00],
  ];
  const pylonGeom = _profileToLathe(pylonProfile, 6);
  _bakeVerticalGradient(pylonGeom, [
    [0.00, [0.13, 0.13, 0.15]],   // base / shadow
    [0.10, [0.21, 0.21, 0.23]],   // shaft lower
    [0.50, [0.24, 0.24, 0.27]],   // shaft mid
    [0.78, [0.31, 0.31, 0.35]],   // capital
    [0.92, [0.42, 0.42, 0.46]],   // crown
  ]);

  // Cabal wall — short column with a bulge mid-shaft and a flared crown
  // (battlement-flavoured but smooth so the lathe handles it). 3000-
  // instance pool when fully populated.
  const wallProfile = [
    [1.00, 0.00],
    [1.15, 0.20],   // bulge out
    [1.15, 0.50],
    [1.00, 0.65],
    [1.10, 0.85],   // crown out
    [1.10, 0.95],
    [0.90, 1.00],
  ];
  const wallGeom = _profileToLathe(wallProfile, 6);
  _bakeVerticalGradient(wallGeom, [
    [0.00, [0.24, 0.24, 0.27]],
    [0.55, [0.34, 0.34, 0.36]],
    [0.80, [0.42, 0.42, 0.45]],
  ]);

  // Firm platform — flat-topped octagonal disc with raised outer rim and
  // a stepped inner field + centre boss. Closed at base (first X=0) and
  // at top (last X=0) so the lathe seals both ends.
  const platformProfile = [
    [0.00, 0.00],
    [1.00, 0.00],
    [1.00, 0.45],
    [0.93, 0.45],
    [0.93, 0.70],   // raised rim top
    [0.83, 0.70],
    [0.83, 0.55],   // step down to field
    [0.42, 0.55],   // field
    [0.42, 0.68],   // centre boss
    [0.18, 0.68],
    [0.00, 0.78],   // boss tip
  ];
  const platformGeom = _profileToLathe(platformProfile, 8);
  _bakeVerticalGradient(platformGeom, [
    [0.00, [0.26, 0.26, 0.28]],   // outer side, lower
    [0.45, [0.36, 0.36, 0.40]],   // top surface field
    [0.55, [0.32, 0.32, 0.35]],   // field shadow under boss
    [0.65, [0.42, 0.42, 0.46]],   // boss highlight
  ]);

  // =======================================================================
  // SPIRES (Week 1) — per-fold-event hex columns at random cast faces.
  //   Week 3 addendum: per-face active-spire memory so consecutive
  //   spawns at the same face stack vertically into a pagoda.
  // =======================================================================
  const spireMat = new THREE.MeshBasicMaterial({
    vertexColors: true, transparent: true, opacity: 0.92,
    depthTest: true, depthWrite: true,
  });
  const spireMesh = new THREE.InstancedMesh(spireGeom, spireMat, maxSpires);
  spireMesh.renderOrder = 7;
  spireMesh.frustumCulled = false;
  spireMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

  const spires = new Array(maxSpires);
  for (let i = 0; i < maxSpires; i += 1) {
    spires[i] = {
      active: false, frame: 0, face: -1,
      heightFrac: 0, widthFrac: SPIRE_WIDTH_FRAC,
      stackOffset: 0,   // Week 3 — base elevation above face when stacked
    };
  }
  const spireFree = [];
  for (let i = maxSpires - 1; i >= 0; i -= 1) spireFree.push(i);
  for (let i = 0; i < maxSpires; i += 1) spireMesh.setMatrixAt(i, _zero);
  spireMesh.instanceMatrix.needsUpdate = true;
  scene.add(spireMesh);

  // Week 3 — per-face active spire list. handleFolds reads this to
  // stack a new spire on top of the highest active spire at the face,
  // producing the fold-cascade fractal that the α dial dialogues
  // about. tick() prunes finished slots so stacks decay correctly.
  const facesWithSpires = new Map();  // face → [slotIdx, slotIdx, ...]

  function _attachSlotToFace(face, slot) {
    let list = facesWithSpires.get(face);
    if (!list) { list = []; facesWithSpires.set(face, list); }
    list.push(slot);
  }
  function _detachSlotFromFace(face, slot) {
    const list = facesWithSpires.get(face);
    if (!list) return;
    const ix = list.indexOf(slot);
    if (ix >= 0) list.splice(ix, 1);
    if (list.length === 0) facesWithSpires.delete(face);
  }
  function _stackElevationAt(face) {
    // Return the highest "capital" (base + height) across all
    // currently-active spires at the face. The next spawn sits on
    // top of the tallest active stack, not summed across siblings —
    // siblings at the same face occupy the same vertical column.
    const list = facesWithSpires.get(face);
    if (!list) return 0;
    let maxTop = 0;
    for (let i = 0; i < list.length; i += 1) {
      const inst = spires[list[i]];
      if (!inst.active) continue;
      const top = inst.stackOffset + inst.heightFrac;
      if (top > maxTop) maxTop = top;
    }
    return maxTop;
  }

  function _spawnOne(face, depth) {
    if (spireFree.length === 0) return;
    const slot = spireFree.pop();
    const inst = spires[slot];
    inst.active = true;
    inst.frame = 0;
    inst.face = face;
    const depthLog = Math.log2(Math.max(1, depth));
    inst.heightFrac = SPIRE_BASE_HEIGHT_FRAC * (1 + SPIRE_DEPTH_GAIN * depthLog);
    // Slightly narrower with depth — the pagoda silhouette.
    inst.widthFrac = SPIRE_WIDTH_FRAC * Math.pow(0.85, depthLog);
    inst.stackOffset = _stackElevationAt(face);
    _attachSlotToFace(face, slot);
  }

  let castIdxList = [];
  function handleCastSnapshot(snapshot) {
    if (!snapshot || snapshot.length === 0) return;
    castIdxList = snapshot.map((e) => e.idx).filter((i) => i >= 0);
  }

  function handleFolds(ev) {
    if (!ev || !Array.isArray(ev.per_depth) || ev.per_depth.length === 0) return;
    if (castIdxList.length === 0) return;
    const total = ev.per_depth.reduce((a, b) => a + Math.max(0, b), 0);
    if (total <= 0) return;
    const want = Math.min(
      SPIRE_SPAWN_CAP_PER_TICK,
      Math.max(1, Math.round(ev.n_sub_markets_added || ev.per_depth.length)),
    );
    const perDepth = ev.per_depth.map((c) =>
      Math.max(0, Math.round(want * (c / total))),
    );
    for (let d = 0; d < perDepth.length; d += 1) {
      const depth = d + 1;
      for (let k = 0; k < perDepth[d]; k += 1) {
        if (spireFree.length === 0) return;
        const idx = castIdxList[Math.floor(Math.random() * castIdxList.length)];
        const face = agents?.currentFaceForIdx?.(idx);
        if (!Number.isInteger(face) || face < 0) continue;
        _spawnOne(face, depth);
      }
    }
  }

  // =======================================================================
  // PYLONS (Week 1) — 12 fixed hex obelisks rising from sector anchors.
  //   Week 3 addendum: pigouvian clip — when redistribution levers go
  //   high, all pylons clamp to a low ceiling, reading as a mesa.
  // =======================================================================
  const pylonMat = new THREE.MeshBasicMaterial({
    vertexColors: true, transparent: true, opacity: 0.88,
    depthTest: true, depthWrite: true,
  });
  const pylonMesh = new THREE.InstancedMesh(pylonGeom, pylonMat, sectorCount);
  pylonMesh.renderOrder = 7;
  pylonMesh.frustumCulled = false;
  pylonMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

  const pylonHeight = new Float32Array(sectorCount);
  const pylonHeightTarget = new Float32Array(sectorCount);
  for (let k = 0; k < sectorCount; k += 1) pylonMesh.setMatrixAt(k, _zero);
  pylonMesh.instanceMatrix.needsUpdate = true;
  scene.add(pylonMesh);

  function setSectorZScores(zs) {
    if (!zs || zs.length !== sectorCount) return;
    for (let k = 0; k < sectorCount; k += 1) {
      const z = Number(zs[k]) || 0;
      pylonHeightTarget[k] = Math.max(0, z) * PYLON_HEIGHT_GAIN;
    }
  }

  // Pigouvian clip — when redistribution is strong, the ceiling drops
  // and all pylons clamp to it. Read from scene.js _leverState via
  // setLeverState(). The clip is computed lazily in tick() so a slider
  // drag is reflected in real time without restarting.
  let _leverStateRef = null;
  function setLeverState(stateRef) { _leverStateRef = stateRef; }

  function _currentPylonCeiling() {
    if (!_leverStateRef) return Infinity;
    const tax = Number(_leverStateRef['pigouvian.tax_rate']) || 0;
    const prog = Number(_leverStateRef['pigouvian.recycling_progressivity']) || 0;
    const strength = tax * prog;
    if (strength <= PYLON_CLIP_KICKIN) return Infinity;
    // Maps strength ∈ [kickin, ~1] → ceiling ∈ [PYLON_HEIGHT_GAIN, PYLON_CEILING_FLOOR].
    // At 0.40 tax × 3.5 prog = 1.40 → ceiling at floor (visible mesa).
    const t = Math.min(1, (strength - PYLON_CLIP_KICKIN) / 1.0);
    return PYLON_HEIGHT_GAIN - (PYLON_HEIGHT_GAIN - PYLON_CEILING_FLOOR) * t;
  }

  // =======================================================================
  // CABAL WALLS (Week 2) — palisade of short columns around the
  // boundary of each Louvain cluster. Read on each cast snapshot via
  // handleCabalPartition. The boundary is computed face-locally: a
  // member face whose adjacency includes at least one non-member face
  // contributes one wall column.
  // =======================================================================
  const wallMat = new THREE.MeshBasicMaterial({
    vertexColors: true, transparent: true, opacity: 0.82,
    depthTest: true, depthWrite: true,
  });
  const wallMesh = new THREE.InstancedMesh(wallGeom, wallMat, MAX_WALLS);
  wallMesh.renderOrder = 7;
  wallMesh.frustumCulled = false;
  wallMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  for (let i = 0; i < MAX_WALLS; i += 1) wallMesh.setMatrixAt(i, _zero);
  wallMesh.instanceMatrix.needsUpdate = true;
  scene.add(wallMesh);

  let _wallCount = 0;

  // partition: Map<agentIdx, cabalId>. Compute face → cabal first
  // (via agents.currentFaceForIdx), then any face whose neighbors are
  // in a different cabal (or no cabal) is a boundary face.
  function handleCabalPartition(partition) {
    if (!partition || partition.size === 0) {
      _clearWalls();
      return;
    }
    if (!faceAdjacency) return;
    // Build face → cabalId. Resolve collisions by majority (ignore
    // duplicates — first idx in per face wins, since agents can share
    // a face).
    const faceToCabal = new Map();
    for (const [idx, cabalId] of partition) {
      const face = agents?.currentFaceForIdx?.(idx);
      if (!Number.isInteger(face) || face < 0) continue;
      if (!faceToCabal.has(face)) faceToCabal.set(face, cabalId);
    }
    if (faceToCabal.size === 0) {
      _clearWalls();
      return;
    }
    // Per face, check adjacency. A face is a boundary face if any of
    // its 3 neighbors is NOT in the same cabal.
    const altScale = surface.mesh?.material?.uniforms?.uAltitudeScale?.value ?? 1.0;
    const globalAlt = surface.mesh?.material?.uniforms?.uGlobalAltitude?.value ?? 0.0;
    let slot = 0;
    for (const [face, cabalId] of faceToCabal) {
      if (slot >= MAX_WALLS) break;
      const n0 = faceAdjacency[face * 3 + 0];
      const n1 = faceAdjacency[face * 3 + 1];
      const n2 = faceAdjacency[face * 3 + 2];
      const c0 = faceToCabal.get(n0);
      const c1 = faceToCabal.get(n1);
      const c2 = faceToCabal.get(n2);
      const isBoundary =
        c0 === undefined || c0 !== cabalId ||
        c1 === undefined || c1 !== cabalId ||
        c2 === undefined || c2 !== cabalId;
      if (!isBoundary) continue;
      const cx = faceCentroids[face * 3 + 0];
      const cy = faceCentroids[face * 3 + 1];
      const cz = faceCentroids[face * 3 + 2];
      const r = displacedFaceRadius(face, altScale, globalAlt);
      const len = Math.sqrt(cx * cx + cy * cy + cz * cz) || 1;
      const ox = cx / len, oy = cy / len, oz = cz / len;
      const baseR = r * (1 + WALL_RADIAL_OFFSET);
      _pos.set(ox * baseR, oy * baseR, oz * baseR);
      orientToOutward(ox, oy, oz, _quat);
      _scale.set(radius * WALL_WIDTH_FRAC,
                 radius * WALL_HEIGHT_FRAC,
                 radius * WALL_WIDTH_FRAC);
      _mat.compose(_pos, _quat, _scale);
      wallMesh.setMatrixAt(slot, _mat);
      slot += 1;
    }
    // Zero remaining slots.
    for (let i = slot; i < _wallCount; i += 1) wallMesh.setMatrixAt(i, _zero);
    _wallCount = slot;
    wallMesh.instanceMatrix.needsUpdate = true;
  }

  function _clearWalls() {
    for (let i = 0; i < _wallCount; i += 1) wallMesh.setMatrixAt(i, _zero);
    _wallCount = 0;
    wallMesh.instanceMatrix.needsUpdate = true;
  }

  // =======================================================================
  // FIRM PLATFORMS (Week 2) — flat octagonal discs at firm centroids,
  // tangent to the sphere. Size grows with firm membership. Read per
  // cast snapshot via handleFirms(membersByFirm).
  // =======================================================================
  // Platform geometry is built above as a lathe with raised rim,
  // stepped field, and centre boss (8-sided so it reads as octagonal).
  // Same vertex-color scheme as the other scaffolds.
  const platformMat = new THREE.MeshBasicMaterial({
    vertexColors: true, transparent: true, opacity: 0.78,
    depthTest: true, depthWrite: true,
  });
  const platformMesh = new THREE.InstancedMesh(platformGeom, platformMat, MAX_PLATFORMS);
  platformMesh.renderOrder = 7;
  platformMesh.frustumCulled = false;
  platformMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  for (let i = 0; i < MAX_PLATFORMS; i += 1) platformMesh.setMatrixAt(i, _zero);
  platformMesh.instanceMatrix.needsUpdate = true;
  scene.add(platformMesh);

  let _platformCount = 0;

  // membersByFirm: Map<firmId, idx[]> OR plain object {firmId: idx[]}
  // — firms.js returns the latter. We accept either. For each firm
  // with ≥3 members, compute the mean unit-vector of member positions
  // (renormalised back onto the sphere), then a thin disc at that
  // centroid with radius scaling on member count.
  function handleFirms(membersByFirm) {
    if (!membersByFirm) {
      _clearPlatforms();
      return;
    }
    // Normalise to an iterable of [firmId, idx[]] entries.
    const entries = (typeof membersByFirm.forEach === 'function'
                     && !Array.isArray(membersByFirm)
                     && !(membersByFirm instanceof Object && membersByFirm.constructor === Object))
      ? Array.from(membersByFirm.entries ? membersByFirm.entries() : [])
      : Object.entries(membersByFirm);
    let slot = 0;
    for (const [firmId, idxList] of entries) {
      if (slot >= MAX_PLATFORMS) break;
      if (!Array.isArray(idxList) || idxList.length < MIN_FIRM_MEMBERS) continue;
      // Mean unit-vector. Each member contributes its face centroid
      // direction; renormalise to land back on the sphere.
      let sx = 0, sy = 0, sz = 0, n = 0;
      for (let i = 0; i < idxList.length; i += 1) {
        const face = agents?.currentFaceForIdx?.(idxList[i]);
        if (!Number.isInteger(face) || face < 0) continue;
        const cx = faceCentroids[face * 3 + 0];
        const cy = faceCentroids[face * 3 + 1];
        const cz = faceCentroids[face * 3 + 2];
        const len = Math.sqrt(cx * cx + cy * cy + cz * cz) || 1;
        sx += cx / len;
        sy += cy / len;
        sz += cz / len;
        n += 1;
      }
      if (n < MIN_FIRM_MEMBERS) continue;
      const len2 = Math.sqrt(sx * sx + sy * sy + sz * sz) || 1;
      const ox = sx / len2, oy = sy / len2, oz = sz / len2;
      // Read display radius at the nearest face — approximate. We
      // don't have a centroid → face lookup, so use base radius + a
      // small offset. Visually negligible.
      const baseR = radius * (1 + PLATFORM_RADIAL_OFFSET);
      _pos.set(ox * baseR, oy * baseR, oz * baseR);
      orientToOutward(ox, oy, oz, _quat);
      const memberBoost = Math.log2(Math.max(1, n / MIN_FIRM_MEMBERS));
      const platRadius = radius * (PLATFORM_BASE_RADIUS_FRAC +
                                   PLATFORM_PER_MEMBER_FRAC * memberBoost);
      const platThick = radius * PLATFORM_THICKNESS_FRAC;
      _scale.set(platRadius, platThick, platRadius);
      _mat.compose(_pos, _quat, _scale);
      platformMesh.setMatrixAt(slot, _mat);
      slot += 1;
    }
    for (let i = slot; i < _platformCount; i += 1) platformMesh.setMatrixAt(i, _zero);
    _platformCount = slot;
    platformMesh.instanceMatrix.needsUpdate = true;
  }

  function _clearPlatforms() {
    for (let i = 0; i < _platformCount; i += 1) platformMesh.setMatrixAt(i, _zero);
    _platformCount = 0;
    platformMesh.instanceMatrix.needsUpdate = true;
  }

  // =======================================================================
  // SECTOR-PAIR BRIDGES (Week 2, refactored Week 3) — all 66 ordered
  // pairs (i<j) merged into ONE BufferGeometry with a per-vertex
  // `aOpacity` attribute. A custom ShaderMaterial discards fragments
  // below an opacity floor. This collapses what was 66 separate
  // transparent Mesh objects (each forcing per-frame depth sort across
  // the scene) into a single draw call — restores the ~4× fps drop
  // observed at the end of the Week-2 verify pass.
  // =======================================================================
  const bridgePairs = [];   // [{ i, j, vStart, vCount, targetOpacity, currentOpacity }]
  const bridgePairIndex = new Map();  // "i_j" → bridgePairs index

  function _buildMergedBridges() {
    const posChunks = [];
    const normChunks = [];
    const idxChunks = [];
    let vBase = 0;
    for (let i = 0; i < sectorCount; i += 1) {
      for (let j = i + 1; j < sectorCount; j += 1) {
        // World-space curve points: anchors at sphere surface, midpoint
        // bowed outward along the great-circle midpoint direction.
        const ax = sectorAnchors[i * 3 + 0] * radius;
        const ay = sectorAnchors[i * 3 + 1] * radius;
        const az = sectorAnchors[i * 3 + 2] * radius;
        const bx = sectorAnchors[j * 3 + 0] * radius;
        const by = sectorAnchors[j * 3 + 1] * radius;
        const bz = sectorAnchors[j * 3 + 2] * radius;
        const mx = ax + bx, my = ay + by, mz = az + bz;
        const mlen = Math.sqrt(mx * mx + my * my + mz * mz) || 1;
        const cx = (mx / mlen) * radius * BRIDGE_BOW_FACTOR;
        const cy = (my / mlen) * radius * BRIDGE_BOW_FACTOR;
        const cz = (mz / mlen) * radius * BRIDGE_BOW_FACTOR;
        const curve = new THREE.QuadraticBezierCurve3(
          new THREE.Vector3(ax, ay, az),
          new THREE.Vector3(cx, cy, cz),
          new THREE.Vector3(bx, by, bz),
        );
        const tube = new THREE.TubeGeometry(
          curve,
          BRIDGE_TUBE_SEGMENTS,
          radius * BRIDGE_BASE_RADIUS_FRAC,
          BRIDGE_RADIAL_SEGMENTS,
          false,
        );
        const pos = tube.attributes.position.array;
        const norm = tube.attributes.normal.array;
        const idx = tube.index.array;
        const vCount = pos.length / 3;
        // Append positions / normals / indices, re-based.
        posChunks.push(pos);
        normChunks.push(norm);
        const reindexed = new Uint32Array(idx.length);
        for (let k = 0; k < idx.length; k += 1) reindexed[k] = idx[k] + vBase;
        idxChunks.push(reindexed);
        bridgePairIndex.set(`${i}_${j}`, bridgePairs.length);
        bridgePairs.push({
          i, j, vStart: vBase, vCount,
          targetOpacity: 0, currentOpacity: 0,
        });
        vBase += vCount;
        tube.dispose();  // free the source geometry; we copied its buffers
      }
    }
    // Flatten chunked arrays into single typed arrays.
    const totalVerts = vBase;
    const positions = new Float32Array(totalVerts * 3);
    const normals = new Float32Array(totalVerts * 3);
    let off = 0;
    for (let c = 0; c < posChunks.length; c += 1) {
      positions.set(posChunks[c], off);
      normals.set(normChunks[c], off);
      off += posChunks[c].length;
    }
    let idxTotal = 0;
    for (let c = 0; c < idxChunks.length; c += 1) idxTotal += idxChunks[c].length;
    const indices = new Uint32Array(idxTotal);
    let io = 0;
    for (let c = 0; c < idxChunks.length; c += 1) {
      indices.set(idxChunks[c], io);
      io += idxChunks[c].length;
    }
    const merged = new THREE.BufferGeometry();
    merged.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    merged.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
    merged.setIndex(new THREE.BufferAttribute(indices, 1));
    const aOpacity = new THREE.BufferAttribute(new Float32Array(totalVerts), 1);
    aOpacity.setUsage(THREE.DynamicDrawUsage);
    merged.setAttribute('aOpacity', aOpacity);
    return { merged, aOpacity, totalVerts };
  }

  const _bridgeBuild = _buildMergedBridges();
  const bridgeMergedGeom = _bridgeBuild.merged;
  const bridgeOpacityAttr = _bridgeBuild.aOpacity;
  const bridgeTotalVerts = _bridgeBuild.totalVerts;

  // Custom shader: discard transparent fragments and reduce sort cost.
  // The single Mesh skips the per-frame sort that 66 transparent meshes
  // would otherwise force across the scene.
  const bridgeMat = new THREE.ShaderMaterial({
    transparent: true,
    depthTest: true,
    depthWrite: false,
    uniforms: {
      uColor: { value: new THREE.Color(0.36, 0.36, 0.40) },
    },
    vertexShader: /* glsl */`
      attribute float aOpacity;
      varying float vOpacity;
      void main() {
        vOpacity = aOpacity;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */`
      precision mediump float;
      uniform vec3 uColor;
      varying float vOpacity;
      void main() {
        if (vOpacity < 0.01) discard;
        gl_FragColor = vec4(uColor, vOpacity);
      }
    `,
  });
  const bridgeMesh = new THREE.Mesh(bridgeMergedGeom, bridgeMat);
  bridgeMesh.frustumCulled = false;
  bridgeMesh.renderOrder = 7;
  scene.add(bridgeMesh);

  function _writeBridgeOpacity(pair, opacity) {
    const arr = bridgeOpacityAttr.array;
    const end = pair.vStart + pair.vCount;
    for (let k = pair.vStart; k < end; k += 1) arr[k] = opacity;
  }

  // flat: Float32Array(12*12). Only upper-triangle (i*12+j with j>i)
  // is read — matches scene.js pushPairFlows() convention. Writes to
  // the merged geometry's per-vertex aOpacity attribute happen lazily
  // in tick() via easing, not here — this just updates the per-pair
  // target.
  function setSectorPairFlows(flat) {
    if (!flat) return;
    for (let i = 0; i < sectorCount; i += 1) {
      for (let j = i + 1; j < sectorCount; j += 1) {
        const idx = bridgePairIndex.get(`${i}_${j}`);
        if (idx === undefined) continue;
        const v = Number(flat[i * 12 + j]) || 0;
        const p = bridgePairs[idx];
        if (v >= BRIDGE_FLOW_THRESHOLD) {
          // Opacity carries flow magnitude (0.35 at threshold,
          // 0.85 at saturation). The merged-geometry refactor means we
          // no longer scale per-bridge meshes — opacity alone
          // communicates intensity.
          p.targetOpacity = 0.35 + Math.min(0.5, (v - BRIDGE_FLOW_THRESHOLD) * 0.7);
        } else {
          p.targetOpacity = 0;
        }
      }
    }
  }

  // =======================================================================
  // PER-FRAME TICK — all subsystems update their per-frame state.
  // =======================================================================
  function tick() {
    const altScale = surface.mesh?.material?.uniforms?.uAltitudeScale?.value ?? 1.0;
    const globalAlt = surface.mesh?.material?.uniforms?.uGlobalAltitude?.value ?? 0.0;

    // ---- Spires --------------------------------------------------------
    let anyChange = false;
    for (let s = 0; s < maxSpires; s += 1) {
      const inst = spires[s];
      if (!inst.active) continue;
      inst.frame += 1;
      if (inst.frame > SPIRE_TOTAL_LIFE) {
        inst.active = false;
        _detachSlotFromFace(inst.face, s);
        spireFree.push(s);
        spireMesh.setMatrixAt(s, _zero);
        anyChange = true;
        continue;
      }
      let scale01;
      if (inst.frame < SPIRE_FADE_IN) {
        const t = inst.frame / SPIRE_FADE_IN;
        scale01 = 1 - (1 - t) * (1 - t);
      } else if (inst.frame < SPIRE_FADE_IN + SPIRE_HOLD) {
        scale01 = 1.0;
      } else {
        const f = inst.frame - (SPIRE_FADE_IN + SPIRE_HOLD);
        scale01 = 1 - (f / SPIRE_FADE_OUT);
      }
      if (scale01 < 0) scale01 = 0;
      const cx = faceCentroids[inst.face * 3 + 0];
      const cy = faceCentroids[inst.face * 3 + 1];
      const cz = faceCentroids[inst.face * 3 + 2];
      const r = displacedFaceRadius(inst.face, altScale, globalAlt);
      const len = Math.sqrt(cx * cx + cy * cy + cz * cz) || 1;
      const ox = cx / len, oy = cy / len, oz = cz / len;
      // Stack-aware base radius: parent height (stackOffset) raises the
      // base. Without this, child spires would clip into parent ones.
      const baseR = r * (1 + SPIRE_RADIAL_OFFSET) + inst.stackOffset * radius;
      _pos.set(ox * baseR, oy * baseR, oz * baseR);
      orientToOutward(ox, oy, oz, _quat);
      const heightWorld = radius * inst.heightFrac * scale01;
      const widthWorld = radius * inst.widthFrac;
      _scale.set(widthWorld, heightWorld, widthWorld);
      _mat.compose(_pos, _quat, _scale);
      spireMesh.setMatrixAt(s, _mat);
      anyChange = true;
    }
    if (anyChange) spireMesh.instanceMatrix.needsUpdate = true;

    // ---- Pylons (with pigouvian clip) ----------------------------------
    const ceiling = _currentPylonCeiling();
    for (let k = 0; k < sectorCount; k += 1) {
      const cur = pylonHeight[k];
      const tgt = Math.min(pylonHeightTarget[k], ceiling);
      const next = cur + (tgt - cur) * PYLON_EASE_RATE;
      pylonHeight[k] = next;
      if (next < 1e-5) {
        pylonMesh.setMatrixAt(k, _zero);
        continue;
      }
      const ax = sectorAnchors[k * 3 + 0];
      const ay = sectorAnchors[k * 3 + 1];
      const az = sectorAnchors[k * 3 + 2];
      const len = Math.sqrt(ax * ax + ay * ay + az * az) || 1;
      const ox = ax / len, oy = ay / len, oz = az / len;
      const baseR = radius * (1 + PYLON_RADIAL_OFFSET);
      _pos.set(ox * baseR, oy * baseR, oz * baseR);
      orientToOutward(ox, oy, oz, _quat);
      _scale.set(radius * PYLON_WIDTH_FRAC,
                 radius * next,
                 radius * PYLON_WIDTH_FRAC);
      _mat.compose(_pos, _quat, _scale);
      pylonMesh.setMatrixAt(k, _mat);
    }
    pylonMesh.instanceMatrix.needsUpdate = true;

    // ---- Bridges -------------------------------------------------------
    // Bridges — ease each pair's opacity and write into the merged
    // aOpacity attribute. Mark needsUpdate once per frame after all
    // pairs are written.
    let bridgeOpacityDirty = false;
    for (let i = 0; i < bridgePairs.length; i += 1) {
      const p = bridgePairs[i];
      const prev = p.currentOpacity;
      p.currentOpacity += (p.targetOpacity - p.currentOpacity) * BRIDGE_VISIBILITY_EASE;
      // Only restream the per-vertex alpha when the eased value moved
      // by a perceptible amount.
      if (Math.abs(p.currentOpacity - prev) > 0.001
          || (p.currentOpacity < 0.01 && prev >= 0.01)) {
        _writeBridgeOpacity(p, p.currentOpacity);
        bridgeOpacityDirty = true;
      }
    }
    if (bridgeOpacityDirty) bridgeOpacityAttr.needsUpdate = true;
    // Walls + platforms have no per-frame easing — their matrices are
    // written by handleCabalPartition / handleFirms on each cast
    // snapshot and held constant in between.
  }

  // =======================================================================
  // RESET — restartRun() clears every subsystem.
  // =======================================================================
  function reset() {
    for (let i = 0; i < maxSpires; i += 1) {
      spires[i].active = false;
      spires[i].frame = 0;
      spires[i].face = -1;
      spires[i].stackOffset = 0;
      spireMesh.setMatrixAt(i, _zero);
    }
    spireFree.length = 0;
    for (let i = maxSpires - 1; i >= 0; i -= 1) spireFree.push(i);
    spireMesh.instanceMatrix.needsUpdate = true;
    facesWithSpires.clear();
    castIdxList = [];

    pylonHeight.fill(0);
    pylonHeightTarget.fill(0);
    for (let k = 0; k < sectorCount; k += 1) pylonMesh.setMatrixAt(k, _zero);
    pylonMesh.instanceMatrix.needsUpdate = true;

    _clearWalls();
    _clearPlatforms();

    for (let i = 0; i < bridgePairs.length; i += 1) {
      const p = bridgePairs[i];
      p.targetOpacity = 0;
      p.currentOpacity = 0;
      _writeBridgeOpacity(p, 0);
    }
    bridgeOpacityAttr.needsUpdate = true;
  }

  // =======================================================================
  // DIAGNOSTICS — window.__sandbox.scaffolds().
  // =======================================================================
  function diagnostics() {
    let activeSpires = 0;
    for (let i = 0; i < maxSpires; i += 1) if (spires[i].active) activeSpires += 1;
    let visibleBridges = 0;
    for (let i = 0; i < bridgePairs.length; i += 1) {
      if (bridgePairs[i].currentOpacity > 0.05) visibleBridges += 1;
    }
    return {
      activeSpires,
      poolFree: spireFree.length,
      maxSpires,
      stackedFaces: facesWithSpires.size,
      pylonHeights: Array.from(pylonHeight),
      pylonTargets: Array.from(pylonHeightTarget),
      pylonCeiling: _currentPylonCeiling(),
      walls: _wallCount,
      platforms: _platformCount,
      visibleBridges,
      bridgeTotal: bridgePairs.length,
      bridgeMergedVerts: bridgeTotalVerts,
    };
  }

  return {
    handleFolds,
    handleCastSnapshot,
    handleCabalPartition,
    handleFirms,
    setSectorZScores,
    setSectorPairFlows,
    setLeverState,
    tick,
    reset,
    diagnostics,
  };
}
