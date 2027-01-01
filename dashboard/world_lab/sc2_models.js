// WORLD LAB · High-Resolution 512px/384px 3D-CGI StarCraft Remastered Asset Factory
// Renders ultra-detailed pre-rendered 3D-CGI Terran structures, CMC Marines/SCVs,
// Cryo-Stasis pods, and refractive Mineral Crystal Clusters as crisp 3D-anchored
// billboard standees with soft directional AO shadows, live PointLights, and 3D VFX!

import * as THREE from './vendor/three.module.min.js';
import { resolveFactionKey, getFactionSkin } from './sprites.js';

function makeSoftDiscTexture(innerRgba, midRgba, outerRgba = 'rgba(0,0,0,0)') {
  const c = document.createElement('canvas');
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(64, 64, 2, 64, 64, 62);
  g.addColorStop(0.0, innerRgba);
  g.addColorStop(0.52, midRgba);
  g.addColorStop(1.0, outerRgba);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export class SC2AssetFactory {
  constructor() {
    this.loader = new THREE.TextureLoader();
    this.texCache = new Map();

    // Shared soft shadow & volumetric light-pool textures (zero harsh edges!)
    this.shadowTex = makeSoftDiscTexture('rgba(4,6,10,0.72)', 'rgba(4,6,10,0.34)', 'rgba(0,0,0,0)');
    this.cyanPoolTex = makeSoftDiscTexture('rgba(56,240,255,0.52)', 'rgba(20,180,220,0.18)', 'rgba(0,0,0,0)');
    this.firePoolTex = makeSoftDiscTexture('rgba(255,146,48,0.56)', 'rgba(220,82,20,0.18)', 'rgba(0,0,0,0)');
    this.mineralPoolTex = makeSoftDiscTexture('rgba(64,210,255,0.34)', 'rgba(24,130,210,0.10)', 'rgba(0,0,0,0)');
    this.copperPoolTex = makeSoftDiscTexture('rgba(255,156,64,0.34)', 'rgba(180,92,24,0.10)', 'rgba(0,0,0,0)');
    this.deepPoolTex = makeSoftDiscTexture('rgba(52,255,204,0.42)', 'rgba(16,180,140,0.14)', 'rgba(0,0,0,0)');
    this.cometGoldTex = makeSoftDiscTexture('rgba(255,248,200,1.0)', 'rgba(255,196,64,0.55)', 'rgba(255,160,20,0)');
    this.cometCyanTex = makeSoftDiscTexture('rgba(210,252,255,1.0)', 'rgba(64,226,255,0.55)', 'rgba(20,160,255,0)');
    this.cometGreenTex = makeSoftDiscTexture('rgba(215,255,228,1.0)', 'rgba(78,245,142,0.52)', 'rgba(24,200,110,0)');
    this.steamTex = makeSoftDiscTexture('rgba(160,248,255,0.55)', 'rgba(72,220,245,0.22)', 'rgba(40,180,220,0)');
    this.sparkTex = makeSoftDiscTexture('rgba(255,244,180,1.0)', 'rgba(255,128,36,0.65)', 'rgba(255,60,10,0)');

    this.shadowMat = new THREE.MeshBasicMaterial({
      map: this.shadowTex, transparent: true, depthWrite: false, opacity: 0.92,
    });
    this.radarConeMat = new THREE.MeshBasicMaterial({
      color: 0x4ef2ff, transparent: true, opacity: 0.16, side: THREE.DoubleSide,
      depthWrite: false, blending: THREE.AdditiveBlending,
    });
    this.ringGlowMat = new THREE.MeshBasicMaterial({
      color: 0x52f6ff, transparent: true, opacity: 0.65, side: THREE.DoubleSide,
      depthWrite: false, blending: THREE.AdditiveBlending,
    });
  }

  _loadSpriteTex(url) {
    if (this.texCache.has(url)) return this.texCache.get(url);
    const tex = this.loader.load(url);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.anisotropy = 16;
    this.texCache.set(url, tex);
    return tex;
  }

  _makeStandee(url, width, height, yAnchor = 0.06) {
    const tex = this._loadSpriteTex(url);
    const mat = new THREE.SpriteMaterial({
      map: tex,
      transparent: true,
      alphaTest: 0.05,
      depthTest: true,
      depthWrite: true,
    });
    const sp = new THREE.Sprite(mat);
    sp.center.set(0.5, yAnchor);
    sp.scale.set(width, height, 1);
    return sp;
  }

  _makeGroundShadow(radius, offsetX = 0.25, offsetZ = 0.2) {
    const g = new THREE.Group();
    // Tight AO contact shadow directly beneath structure/boots
    const ao = new THREE.Mesh(new THREE.PlaneGeometry(radius * 2.1, radius * 2.1), this.shadowMat);
    ao.rotation.x = -Math.PI / 2;
    ao.position.y = 0.04;
    g.add(ao);
    // Soft directional cast shadow stretched subtly away from key sunlight
    const cast = new THREE.Mesh(new THREE.PlaneGeometry(radius * 2.5, radius * 1.9), this.shadowMat);
    cast.rotation.x = -Math.PI / 2;
    cast.position.set(offsetX, 0.03, offsetZ);
    g.add(cast);
    return g;
  }

  _makeLightPool(tex, radius) {
    const mat = new THREE.MeshBasicMaterial({
      map: tex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.85,
    });
    const disc = new THREE.Mesh(new THREE.PlaneGeometry(radius * 2, radius * 2), mat);
    disc.rotation.x = -Math.PI / 2;
    disc.position.y = 0.06;
    return disc;
  }

  createBuilding(kind, enableLight = true) {
    const root = new THREE.Group();
    const validKind = ['deep', 'fire', 'mind', 'wind', 'sun', 'dig'].includes(kind) ? kind : 'dig';
    const url = `/world_lab/assets/buildings/${validKind}.png`;
    root.userData.anim = { kind: validKind };

    // Crisp 512x512 3D-CGI StarCraft Remastered Terran structure standee!
    const sz = validKind === 'deep' || validKind === 'wind' ? 4.9 : 4.6;
    const sp = this._makeStandee(url, sz, sz, 0.07);
    root.add(sp);
    root.add(this._makeGroundShadow(2.1, 0.55, 0.35));

    // Operational tactical perimeter ring beneath structure
    const ringCol = validKind === 'deep' ? 0x4ef2ff : validKind === 'fire' ? 0xff9e44 : 0x62e8ff;
    const baseRing = new THREE.Mesh(
      new THREE.RingGeometry(1.72, 1.84, 32),
      new THREE.MeshBasicMaterial({ color: ringCol, side: THREE.DoubleSide, transparent: true, opacity: 0.32, depthWrite: false }),
    );
    baseRing.rotation.x = -Math.PI / 2;
    baseRing.position.y = 0.07;
    root.add(baseRing);

    // Live 3D volumetric lights & animated VFX layered cleanly on top of the 512px CGI building
    if (validKind === 'deep') {
      root.add(this._makeLightPool(this.cyanPoolTex, 3.2));
      const rings = [];
      for (let i = 0; i < 2; i++) {
        const ring = new THREE.Mesh(new THREE.RingGeometry(0.42, 0.56, 20), this.ringGlowMat);
        ring.rotation.x = -Math.PI / 2;
        ring.position.y = 0.6 + i * 1.5;
        root.add(ring);
        rings.push(ring);
      }
      root.userData.anim.rings = rings;
      if (enableLight) {
        const pt = new THREE.PointLight(0x36eeff, 5.2, 15, 1.5);
        pt.position.set(0, 2.2, 0);
        root.add(pt);
        root.userData.anim.light = pt;
      }
    } else if (validKind === 'fire') {
      root.add(this._makeLightPool(this.firePoolTex, 3.1));
      if (enableLight) {
        const pt = new THREE.PointLight(0xff6e20, 5.6, 15, 1.5);
        pt.position.set(0, 1.6, 0.4);
        root.add(pt);
        root.userData.anim.light = pt;
      }
    } else if (validKind === 'mind') {
      // Rotating translucent 3D holographic radar sweep wedge skimming across the desert terrain!
      const turret = new THREE.Group();
      const wedge = new THREE.Mesh(new THREE.CircleGeometry(4.4, 18, -0.35, 0.7), this.radarConeMat);
      wedge.rotation.x = -Math.PI / 2;
      wedge.position.y = 0.12;
      turret.add(wedge);
      root.add(turret);
      root.userData.anim.turret = turret;
    }

    return root;
  }

  createUnit(model, asleep = false) {
    const root = new THREE.Group();
    const key = resolveFactionKey(model);
    const url = asleep ? '/world_lab/assets/units/stasis.png' : `/world_lab/assets/units/${key}.png`;

    // Crisp 384x384 3D-CGI StarCraft Remastered Terran Marine / SCV / Cryo-Stasis Pod!
    const sz = asleep ? 2.35 : 2.55;
    const sp = this._makeStandee(url, sz, sz, 0.06);
    root.add(sp);
    root.add(this._makeGroundShadow(asleep ? 1.05 : 0.85, 0.25, 0.18));

    // Crisp thin faction-colored SC2 ground ring under feet
    const skin = getFactionSkin(model);
    const ringCol = asleep ? 0xffa63a : new THREE.Color(skin.color).getHex();
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(asleep ? 0.92 : 0.68, asleep ? 1.02 : 0.77, 28),
      new THREE.MeshBasicMaterial({ color: ringCol, side: THREE.DoubleSide, transparent: true, opacity: asleep ? 0.52 : 0.44, depthWrite: false }),
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.06;
    root.add(ring);

    root.userData.unitAnim = { asleep, sprite: sp, baseY: 0, phase: Math.random() * Math.PI * 2 };
    return root;
  }

  createMineralCluster(kind = 'mineral') {
    const root = new THREE.Group();
    const k = ['mineral', 'copper', 'salt', 'deep'].includes(kind) ? kind : 'mineral';
    const url = `/world_lab/assets/resources/${k}.png`;

    // Crisp 384x384 3D-CGI Refractive Crystal Field erupting from jagged volcanic basalt!
    const sp = this._makeStandee(url, 3.05, 3.05, 0.08);
    root.add(sp);
    root.add(this._makeGroundShadow(1.25, 0.32, 0.22));

    const poolTex = k === 'copper' ? this.copperPoolTex : k === 'deep' ? this.deepPoolTex : this.mineralPoolTex;
    if (k !== 'salt') {
      root.add(this._makeLightPool(poolTex, 2.0));
    }
    return root;
  }

  createTradeComet(kind = 'energy') {
    const tex = kind === 'energy' ? this.cometGoldTex : kind === 'matter' ? this.cometCyanTex : this.cometGreenTex;
    const mat = new THREE.SpriteMaterial({
      map: tex,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    const sp = new THREE.Sprite(mat);
    sp.scale.setScalar(kind === 'energy' ? 0.95 : 0.75);
    return sp;
  }

  createParticle(isSteam = true) {
    const mat = new THREE.SpriteMaterial({
      map: isSteam ? this.steamTex : this.sparkTex,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      opacity: isSteam ? 0.55 : 0.95,
    });
    const sp = new THREE.Sprite(mat);
    sp.scale.setScalar(isSteam ? 0.65 : 0.36);
    return sp;
  }
}

// ---------------------------------------------------------------------------
// What things are made of, and their colours. One table for the ground, the
// crystals, the dust of digging and what is handed over, so that a colour
// always means the same thing.
// ---------------------------------------------------------------------------
const MATERIALS = {
  energy: 0xffcf4a,
  coal: 0x8d93ad,
  salt: 0xf6f0e6,
  copper: 0xff8b4d,
  ore: 0xd2553a,
  sand: 0xf2d28c,
  clay: 0xdd9450,
  stone: 0xb4bbc0,
  fibre: 0xa6d463,
  timber: 0xc2935b,
  sulfur: 0xebd346,
  quartz: 0xc8deff,
  herbs: 0x6dd68c,
  resin: 0xf5aa36,
  obsidian: 0x5c517a,
  iron: 0x9fb6cc,
  glass: 0xb6f2e2,
};
const OTHER_NAMES = { metal: 'ore', rust: 'ore', wood: 'timber', fiber: 'fibre', plant: 'herbs', rock: 'stone', chalk: 'salt', amber: 'resin' };

export function materialKey(what) {
  const w = String(what || '').toLowerCase();
  if (MATERIALS[w] !== undefined) return w;
  for (const k of Object.keys(MATERIALS)) if (w.includes(k)) return k;
  for (const [k, v] of Object.entries(OTHER_NAMES)) if (w.includes(k)) return v;
  return 'stone';
}

export function materialColor(what) {
  return new THREE.Color(MATERIALS[materialKey(what)]);
}

// Crystals are seen against the ground and not as light against the dark: coal and stone are darker there.
export function crystalColor(what) {
  const k = materialKey(what);
  return new THREE.Color(
    k === 'coal' ? 0x3a3d4e
      : k === 'stone' ? 0x9aa4ac
        : k === 'obsidian' ? 0x3d3556
          : k === 'energy' ? 0x5ce8ff
            : MATERIALS[k],
  );
}

// ---------------------------------------------------------------------------
// The ground, painted from the world itself
// ---------------------------------------------------------------------------
export const PLANET_R = 64.0;

// The map of the beings has edges and does not join up with itself. It lies on
// the globe as a window; what is outside is barren land where nobody lives.
export const MAP = { u0: 0.10, u1: 0.90, v0: 0.11, v1: 0.89 };

const PLAIN = 0;
const COAL = 1;
const SALT = 2;
const COPPER = 3;
const ORE = 4;
const SAND = 5;
const CLAY = 6;
const STONE = 7;
const FIBRE = 8;
const KINDS = 9;
const GROUND_OF = {
  coal: COAL, sulfur: COAL, obsidian: COAL,
  salt: SALT, quartz: SALT,
  copper: COPPER,
  ore: ORE, iron: ORE,
  sand: SAND, glass: SAND,
  clay: CLAY,
  stone: STONE,
  fibre: FIBRE, timber: FIBRE, herbs: FIBRE, resin: FIBRE,
  energy: PLAIN,
};

// Three tones for each kind of ground (dark, middle, light), in sRGB from 0 to 1.
//             plain coal salt copper ore sand clay stone fibre
const LEAN = [1.0, 4.5, -7.0, 3.0, 5.0, -5.0, 2.0, 7.0, -2.0];
const TONES = [
  [[0.33, 0.27, 0.22], [0.48, 0.39, 0.32], [0.61, 0.52, 0.43]], // plain: dusty umber
  [[0.09, 0.09, 0.10], [0.16, 0.155, 0.165], [0.28, 0.26, 0.26]], // coal: black basalt
  [[0.55, 0.51, 0.47], [0.69, 0.655, 0.61], [0.81, 0.78, 0.745]], // salt: pale crust
  [[0.17, 0.27, 0.22], [0.29, 0.41, 0.33], [0.45, 0.55, 0.43]], // copper: verdigris hills
  [[0.22, 0.10, 0.07], [0.39, 0.175, 0.105], [0.53, 0.29, 0.18]], // ore: rust red
  [[0.55, 0.40, 0.23], [0.71, 0.55, 0.34], [0.84, 0.71, 0.50]], // sand: dunes
  [[0.40, 0.22, 0.12], [0.61, 0.37, 0.19], [0.75, 0.54, 0.33]], // clay: ochre badlands
  [[0.26, 0.27, 0.29], [0.39, 0.39, 0.39], [0.55, 0.54, 0.52]], // stone: grey mountains
  [[0.20, 0.21, 0.12], [0.33, 0.33, 0.19], [0.46, 0.44, 0.28]], // fibre: dry olive scrub
];
const BARREN = [[0.16, 0.14, 0.135], [0.27, 0.245, 0.235], [0.43, 0.395, 0.37]];

function makeRandom(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Smooth noise in space, so that the globe has neither a seam nor pinched poles.
function makeNoise(rand) {
  const p = new Uint8Array(512);
  for (let i = 0; i < 256; i++) p[i] = i;
  for (let i = 255; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    const t = p[i]; p[i] = p[j]; p[j] = t;
  }
  for (let i = 0; i < 256; i++) p[i + 256] = p[i];
  const GX = new Float32Array([1, -1, 1, -1, 1, -1, 1, -1, 0, 0, 0, 0, 1, 0, -1, 0]);
  const GY = new Float32Array([1, 1, -1, -1, 0, 0, 0, 0, 1, -1, 1, -1, 1, -1, 1, -1]);
  const GZ = new Float32Array([0, 0, 0, 0, 1, 1, -1, -1, 1, 1, -1, -1, 0, 1, 0, -1]);
  return (x, y, z) => {
    const fx = Math.floor(x); const fy = Math.floor(y); const fz = Math.floor(z);
    const X = fx & 255; const Y = fy & 255; const Z = fz & 255;
    x -= fx; y -= fy; z -= fz;
    const a = x * x * x * (x * (x * 6 - 15) + 10);
    const b = y * y * y * (y * (y * 6 - 15) + 10);
    const c = z * z * z * (z * (z * 6 - 15) + 10);
    const A = p[X] + Y; const AA = p[A] + Z; const AB = p[A + 1] + Z;
    const B = p[X + 1] + Y; const BA = p[B] + Z; const BB = p[B + 1] + Z;
    const x1 = x - 1; const y1 = y - 1; const z1 = z - 1;
    let h = p[AA] & 15; const g000 = GX[h] * x + GY[h] * y + GZ[h] * z;
    h = p[BA] & 15; const g100 = GX[h] * x1 + GY[h] * y + GZ[h] * z;
    h = p[AB] & 15; const g010 = GX[h] * x + GY[h] * y1 + GZ[h] * z;
    h = p[BB] & 15; const g110 = GX[h] * x1 + GY[h] * y1 + GZ[h] * z;
    h = p[AA + 1] & 15; const g001 = GX[h] * x + GY[h] * y + GZ[h] * z1;
    h = p[BA + 1] & 15; const g101 = GX[h] * x1 + GY[h] * y + GZ[h] * z1;
    h = p[AB + 1] & 15; const g011 = GX[h] * x + GY[h] * y1 + GZ[h] * z1;
    h = p[BB + 1] & 15; const g111 = GX[h] * x1 + GY[h] * y1 + GZ[h] * z1;
    const l0 = g000 + (g100 - g000) * a; const l1 = g010 + (g110 - g010) * a;
    const l2 = g001 + (g101 - g001) * a; const l3 = g011 + (g111 - g011) * a;
    const m0 = l0 + (l1 - l0) * b; const m1 = l2 + (l3 - l2) * b;
    return m0 + (m1 - m0) * c;
  };
}

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

// A name for a world's ground: the same places give the same ground, whether it is replayed or running.
export function groundKey(terrain) {
  let h = 2166136261;
  const eat = (s) => { for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); };
  eat(`size ${terrain?.size};`);
  for (const s of terrain?.sites || []) eat(`${s.x},${s.y},${s.what};`);
  for (const r of terrain?.regions || []) eat(`r${r.x},${r.y},${r.what};`);
  if (terrain?.biomes?.cells) eat(`b${terrain.biomes.step},${terrain.biomes.cells.length};`);
  return h >>> 0;
}

// How much each kind of ground counts at each part of the map, on a coarse grid that reaches a little past the edges.
function kindsOnGrid(terrain, size) {
  const sites = (terrain.sites || []).filter((s) => s.x >= 0 && s.y >= 0);
  const regions = terrain.regions || [];
  const per = size <= 64 ? 3 : size <= 128 ? 1.6 : 1;
  const pad = Math.max(2, size * 0.08);
  const n = Math.ceil((size + 2 * pad) * per) + 1;
  const raw = new Float32Array(n * n * KINDS);
  const matter = sites.filter((s) => GROUND_OF[materialKey(s.what)] !== PLAIN);
  const spacing = size / Math.sqrt(Math.max(4, matter.length));
  const put = (x, y, kind, sigma, weight) => {
    const reach = Math.ceil(sigma * 3 * per);
    const cx = (x + 0.5 + pad) * per; const cy = (y + 0.5 + pad) * per;
    for (let j = Math.max(0, Math.floor(cy) - reach); j <= Math.min(n - 1, Math.ceil(cy) + reach); j++) {
      for (let i = Math.max(0, Math.floor(cx) - reach); i <= Math.min(n - 1, Math.ceil(cx) + reach); i++) {
        const d2 = ((i - cx) ** 2 + (j - cy) ** 2) / (per * per);
        raw[(j * n + i) * KINDS + kind] += weight * Math.exp(-d2 / (2 * sigma * sigma));
      }
    }
  };
  for (const r of regions) {
    if (!Number.isFinite(r.x) || !Number.isFinite(r.y)) continue;
    const words = (Array.isArray(r.what) ? r.what.flat(3) : String(r.what || '').split(/[^a-z]+/i)).filter((w) => w && String(w).length > 2);
    for (const w of words) put(r.x, r.y, GROUND_OF[materialKey(w)], 0.42 * (size / Math.sqrt(Math.max(1, regions.length))), 1.1 / words.length);
  }
  const own = regions.length ? 0.6 : 1;
  for (const s of sites) {
    const kind = GROUND_OF[materialKey(s.what)];
    if (kind === PLAIN) put(s.x, s.y, PLAIN, 0.36 * spacing, 0.30);
    else put(s.x, s.y, kind, 0.50 * spacing, own);
  }
  for (let c = 0; c < n * n; c++) {
    let sum = 0;
    for (let k = 0; k < KINDS; k++) {
      const o = c * KINDS + k;
      const w = raw[o] + (k === PLAIN ? 0.16 : 0);
      raw[o] = Math.pow(w, 2.3);
      sum += raw[o];
    }
    for (let k = 0; k < KINDS; k++) raw[c * KINDS + k] /= sum;
  }
  return { data: raw, n, per, pad, spacing };
}

/**
 * Paint the ground of one world.
 * Returns colour and relief as pixels, the heights on the corners of the globe's mesh, a small picture for the
 * minimap, and where the deep stores shine through. `v` runs from the north pole (0) to the south pole (1).
 */
export function paintGround(terrain) {
  const began = performance.now();
  const size = Math.max(4, Number(terrain?.size) || 28);
  const rand = makeRandom(groundKey(terrain));
  const noise = makeNoise(rand);
  const fbm = (x, y, z, oct) => {
    let sum = 0; let amp = 0.5;
    for (let o = 0; o < oct; o++) { sum += amp * noise(x, y, z); x = x * 2.03 + 11.3; y = y * 2.03 + 5.7; z = z * 2.03 + 3.1; amp *= 0.5; }
    return sum;
  };
  const ridged = (x, y, z, oct) => {
    let sum = 0; let amp = 0.55; let prev = 1;
    for (let o = 0; o < oct; o++) {
      let r = 1 - Math.abs(noise(x, y, z)) * 1.55; if (r < 0) r = 0; r *= r;
      sum += amp * r * prev; prev = r;
      x = x * 2.07 + 7.1; y = y * 2.07 + 1.9; z = z * 2.07 + 4.3; amp *= 0.5;
    }
    return sum;
  };
  const kinds = kindsOnGrid(terrain || {}, size);

  // 1. Broad fields on a small grid: how borders wander, and light and dark stretches of land.
  const LW = 256; const LH = 128;
  const low = new Float32Array((LW + 1) * (LH + 1) * 3);
  for (let j = 0; j <= LH; j++) {
    const th = (j / LH) * Math.PI; const s = Math.sin(th); const y = Math.cos(th);
    for (let i = 0; i <= LW; i++) {
      const ph = (i / LW) * Math.PI * 2; const x = -Math.cos(ph) * s; const z = Math.sin(ph) * s;
      const o = (j * (LW + 1) + i) * 3;
      low[o] = fbm(x * 5 + 31, y * 5, z * 5, 4);
      low[o + 1] = fbm(x * 5, y * 5 + 47, z * 5, 4);
      low[o + 2] = fbm(x * 2.6, y * 2.6, z * 2.6 + 19, 3);
    }
  }

  // 2. Heights and colours at half the final size.
  const W = 1024; const H = 512;
  const height = new Float32Array(W * H);
  const rgb = new Float32Array(W * H * 3);
  const rough = new Float32Array(W * H); // how willingly the ground takes a crater
  const character = new Uint8Array(W * H * 4); // dunes, salt crust, rock, scrub
  const { data: kd, n: kn, per, pad, spacing } = kinds;
  const cosP = new Float32Array(W); const sinP = new Float32Array(W);
  for (let i = 0; i < W; i++) { const ph = ((i + 0.5) / W) * Math.PI * 2; cosP[i] = Math.cos(ph); sinP[i] = Math.sin(ph); }
  const w = new Float32Array(KINDS);
  let h = 0; let r = 0; let g = 0; let b = 0;
  const add = (part, hh, tone, t) => {
    h += part * hh;
    const a0 = t < 0.5 ? tone[0] : tone[1]; const a1 = t < 0.5 ? tone[1] : tone[2];
    const f = clamp01(t < 0.5 ? t * 2 : t * 2 - 1);
    r += part * (a0[0] + (a1[0] - a0[0]) * f);
    g += part * (a0[1] + (a1[1] - a0[1]) * f);
    b += part * (a0[2] + (a1[2] - a0[2]) * f);
  };
  const wander = Math.min(spacing * 0.9, size * 0.12);
  const bGrid = terrain?.biomes?.cells?.length ? terrain.biomes : null;
  // Six dry-geology planetary biome tints (strictly mineral/arid — zero water):
  // highlands (basalt slate), alkali (salt pan), badlands (red clay), rift (obsidian), steppe (ochre loam), frontier (quartz silver)
  const BIOME_TINT = [
    [0.24, 0.25, 0.29],
    [0.74, 0.72, 0.63],
    [0.58, 0.30, 0.20],
    [0.14, 0.13, 0.16],
    [0.44, 0.43, 0.27],
    [0.52, 0.56, 0.61],
  ];
  const tile = { w: ((MAP.u1 - MAP.u0) * Math.PI * 2 * PLANET_R) / size, h: ((MAP.v1 - MAP.v0) * Math.PI * PLANET_R) / size };
  for (let j = 0; j < H; j++) {
    const v = (j + 0.5) / H; const th = v * Math.PI; const s = Math.sin(th); const y0 = Math.cos(th);
    const my = ((v - MAP.v0) / (MAP.v1 - MAP.v0)) * size;
    const outY = Math.max(0, -my, my - size) * tile.h;
    const ly = v * LH; const lj = Math.min(LH - 1, Math.floor(ly)); const lty = ly - lj;
    for (let i = 0; i < W; i++) {
      const u = (i + 0.5) / W; const px = -cosP[i] * s; const pz = sinP[i] * s;
      // the noise lies askew in the globe, or its square grain would show where a side of it touches the ground
      const x = 0.48 * px + 0.64 * y0 + 0.60 * pz; const y = -0.80 * px + 0.60 * y0; const z = -0.36 * px - 0.48 * y0 + 0.80 * pz;
      const lx = u * LW; const li = Math.min(LW - 1, Math.floor(lx)); const ltx = lx - li;
      const lo = (lj * (LW + 1) + li) * 3; const lp = lo + (LW + 1) * 3;
      const c00 = (1 - ltx) * (1 - lty); const c10 = ltx * (1 - lty); const c01 = (1 - ltx) * lty; const c11 = ltx * lty;
      const wx = low[lo] * c00 + low[lo + 3] * c10 + low[lp] * c01 + low[lp + 3] * c11;
      const wy = low[lo + 1] * c00 + low[lo + 4] * c10 + low[lp + 1] * c01 + low[lp + 4] * c11;
      const broad = low[lo + 2] * c00 + low[lo + 5] * c10 + low[lp + 2] * c01 + low[lp + 5] * c11;
      const mx = ((u - MAP.u0) / (MAP.u1 - MAP.u0)) * size;
      const outX = Math.max(0, -mx, mx - size) * tile.w * Math.max(0.15, s);
      const out = Math.hypot(outX, outY);

      // what lies here, with borders that wander
      const gx = Math.max(0, Math.min(kn - 1.001, (mx + wx * wander * 1.7 + pad) * per));
      const gy = Math.max(0, Math.min(kn - 1.001, (my + wy * wander * 1.7 + pad) * per));
      const gi = Math.floor(gx); const gj = Math.floor(gy); const tx = gx - gi; const ty = gy - gj;
      const o00 = (gj * kn + gi) * KINDS; const o01 = o00 + kn * KINDS;
      const q00 = (1 - tx) * (1 - ty); const q10 = tx * (1 - ty); const q01 = (1 - tx) * ty; const q11 = tx * ty;
      const fine = fbm(x * 15, y * 15, z * 15, 3);
      let sum = 0;
      for (let k = 0; k < KINDS; k++) {
        let q = kd[o00 + k] * q00 + kd[o00 + KINDS + k] * q10 + kd[o01 + k] * q01 + kd[o01 + KINDS + k] * q11;
        if (q < 0.004) { w[k] = 0; continue; }
        // rock keeps the heights and salt and sand the hollows, so that borders are ragged like real ones
        q *= q * Math.exp(fine * LEAN[k]); w[k] = q; sum += q;
      }
      const edge = out > 0 ? smooth(0.1, 2.2, out + wx * 1.5) : 0;
      const inside = (1 - edge) / (sum || 1);

      h = r = g = b = 0;
      for (let k = 0; k < KINDS; k++) {
        const part = w[k] * inside;
        w[k] = part;
        if (part < 0.02) continue;
        if (k === PLAIN) {
          add(part, 0.30 + 0.5 * broad + 0.45 * fine, TONES[k], 0.5 + broad * 0.9 + fine * 0.8);
        } else if (k === COAL) {
          // old flows, one over the other, with broken edges
          const run = fbm(x * 10, y * 10 + 2, z * 10, 4) * 5 + fine * 1.2; const f = run - Math.floor(run);
          const flow = f < 0.86 ? f / 0.86 : (1 - f) / 0.14;
          add(part, 0.25 + 0.26 * flow + 0.35 * broad, TONES[k], 0.20 + flow * 0.36 + fine * 0.9);
        } else if (k === SALT) {
          add(part, 0.02 + 0.05 * fine, TONES[k], 0.62 + fine * 0.7 + broad * 0.6);
        } else if (k === COPPER) {
          const hill = fbm(x * 9, y * 9 + 8, z * 9, 4);
          const vein = smooth(0.80, 0.97, 1 - Math.abs(noise(x * 11, y * 11 + 3, z * 11)) * 1.6);
          add(part, 0.45 + 1.1 * hill, TONES[k], 0.48 + hill * 1.3);
          r += part * vein * 0.24; g += part * vein * 0.02; b -= part * vein * 0.05;
        } else if (k === ORE) {
          const raw = 0.42 + 1.25 * fbm(x * 7 + 5, y * 7, z * 7, 4);
          const step = Math.floor(raw * 4) / 4; const t = raw * 4 - Math.floor(raw * 4);
          const mesa = step + 0.25 * smooth(0.55, 0.95, t);
          add(part, 0.1 + 1.25 * mesa + 0.12 * fine, TONES[k], 0.22 + mesa * 0.6 + fine * 0.55 - 0.25 * smooth(0.5, 0.75, t) * smooth(1.0, 0.8, t));
        } else if (k === SAND) {
          const run = (x * 0.55 + y * 0.35 + z * 0.76) * 118 + wx * 16 + fine * 2.2;
          const f = run - Math.floor(run);
          const dune = f < 0.72 ? f / 0.72 : (1 - f) / 0.28;
          const tall = 0.5 + 0.5 * smooth(-0.15, 0.25, broad + wy);
          add(part, 0.22 + 0.34 * dune * dune * tall + 0.3 * broad, TONES[k], 0.34 + 0.42 * dune + broad * 0.6);
        } else if (k === CLAY) {
          const cut = smooth(0.70, 0.96, 1 - Math.abs(noise(x * 8 + 2, y * 8, z * 8 + wx * 0.9)) * 1.9);
          const top = 0.85 + 0.55 * fbm(x * 6, y * 6, z * 6 + 9, 3);
          const hh = top - 0.95 * cut;
          const band = Math.sin(hh * 26 + fine * 3);
          add(part, hh, TONES[k], 0.5 + 0.24 * band - 0.22 * cut + fine * 0.5);
        } else if (k === STONE) {
          const peak = ridged(x * 8, y * 8, z * 8 + 6, 5);
          add(part, 0.20 + 1.95 * peak, TONES[k], 0.14 + peak * 0.62 + fine * 0.6);
        } else {
          const roll = fbm(x * 8 + 4, y * 8, z * 8, 3);
          add(part, 0.32 + 0.7 * roll + 0.15 * fine, TONES[k], 0.5 + roll * 0.9 + fine * 1.0);
        }
      }
      if (bGrid && edge < 0.99) {
        const bx = clamp(Math.floor((mx + wx * wander * 1.3) / bGrid.step), 0, bGrid.cells[0].length - 1);
        const by = clamp(Math.floor((my + wy * wander * 1.3) / bGrid.step), 0, bGrid.cells.length - 1);
        const bIdx = bGrid.cells[by][bx];
        const bt = BIOME_TINT[bIdx];
        if (bt) {
          const blend = 0.42 * (1 - edge);
          r = r * (1 - blend) + bt[0] * blend;
          g = g * (1 - blend) + bt[1] * blend;
          b = b * (1 - blend) + bt[2] * blend;
          if (bIdx === 0) h += 0.35 * (1 - edge) * ridged(x * 7, y * 7, z * 7, 3);
          else if (bIdx === 1) h *= 1 - 0.32 * (1 - edge);
          else if (bIdx === 3) {
            const crack = smooth(0.86, 0.98, 1 - Math.abs(noise(x * 13, y * 13, z * 13)) * 1.65);
            r += crack * 0.22 * (1 - edge); g += crack * 0.06 * (1 - edge);
          }
        }
      }
      if (edge > 0.01) {
        const rock = ridged(x * 10 + 3, y * 10, z * 10, 4);
        // a wall of hills stands where the map ends
        const wall = Math.exp(-((out - 3.0) ** 2) / 3.2);
        add(edge, 0.25 + 0.55 * rock + 0.5 * broad + wall * (0.75 + 0.8 * rock), BARREN, 0.34 + 0.36 * rock + broad * 0.7 + fine * 0.5);
      }
      const o = j * W + i;
      height[o] = h;
      rgb[o * 3] = r; rgb[o * 3 + 1] = g; rgb[o * 3 + 2] = b;
      rough[o] = edge + w[PLAIN] * 0.8 + (w[COAL] + w[STONE] + w[ORE]) * 0.6 + w[COPPER] * 0.4 + w[FIBRE] * 0.25;
      character[o * 4] = 255 * clamp01(w[SAND] * 1.1 + w[PLAIN] * 0.15);
      character[o * 4 + 1] = 255 * clamp01(w[SALT] * 1.1 + w[CLAY] * 0.3);
      character[o * 4 + 2] = 255 * clamp01(w[COAL] + w[STONE] + w[ORE] * 0.6 + w[COPPER] * 0.4 + edge);
      character[o * 4 + 3] = 255 * clamp01(w[FIBRE] * 1.1 + w[COPPER] * 0.25);
    }
  }

  // 3. Craters: many on the barren land, few and small where the beings live.
  for (let c = 0; c < 340; c++) {
    const cy = rand() * 2 - 1; const cu = rand(); const cr = Math.sqrt(1 - cy * cy);
    const ph = cu * Math.PI * 2; const cx = -Math.cos(ph) * cr; const cz = Math.sin(ph) * cr;
    const cv = Math.acos(cy) / Math.PI;
    const onMap = cu > MAP.u0 && cu < MAP.u1 && cv > MAP.v0 && cv < MAP.v1;
    if (onMap && rand() < 0.62) continue;
    const big = 0.010 + 0.055 * rand() ** 3.2;
    const rad = onMap ? Math.min(big, 0.026) : big;
    const deep = Math.min(0.9, rad * 26);
    const j0 = Math.max(0, Math.floor((cv - (rad * 1.7) / Math.PI) * H)); const j1 = Math.min(H - 1, Math.ceil((cv + (rad * 1.7) / Math.PI) * H));
    for (let j = j0; j <= j1; j++) {
      const th = ((j + 0.5) / H) * Math.PI; const s = Math.sin(th); const y = Math.cos(th);
      const half = Math.min(W / 2, Math.ceil(((rad * 1.7) / Math.max(0.02, s) / (Math.PI * 2)) * W) + 1);
      const ic = Math.floor(cu * W);
      for (let q = -half; q < half; q++) {
        const i = (ic + q + W) % W;
        const dx = -cosP[i] * s - cx; const dy = y - cy; const dz = sinP[i] * s - cz;
        const d = Math.sqrt(dx * dx + dy * dy + dz * dz) / rad;
        if (d > 1.65) continue;
        const o = j * W + i; const k = deep * rough[o];
        const bowl = d < 1 ? d * d - 1 : 0;
        const rim = Math.exp(-((d - 1) ** 2) / 0.030);
        height[o] += k * (0.9 * bowl + 0.42 * rim);
        const shade = (d < 1 ? -0.10 * (1 - d * d) : 0) + 0.10 * rim;
        rgb[o * 3] += shade * rough[o]; rgb[o * 3 + 1] += shade * rough[o]; rgb[o * 3 + 2] += shade * rough[o];
      }
    }
  }

  // 4. Hollows are darker and heights lighter: a blurred copy of the land tells which is which.
  const blur = boxBlur(boxBlur(height, W, H, 7), W, H, 7);

  // 5. Full size: a last octave of fine rock, slopes, and colour.
  const FW = 2048; const FH = 1024;
  const fineTile = softGrain(rand, 256, [[1, 0.14], [3, 0.20], [7, 0.22]]);
  const colour = new Uint8ClampedArray(FW * FH * 4);
  const relief = new Uint8ClampedArray(FW * FH * 4);
  let above = new Float32Array(FW); let here = new Float32Array(FW); let below = new Float32Array(FW);
  const hRow = (J, into) => {
    const fy = Math.max(0, Math.min(H - 1, (J + 0.5) / 2 - 0.5)); const j0 = Math.floor(fy); const j1 = Math.min(H - 1, j0 + 1); const t = fy - j0;
    const fj = ((J >> 0) & 255) * 256; const a = j0 * W; const b = j1 * W;
    for (let I = 0; I < FW; I++) {
      const i0 = ((I + 1) >> 1) - 1; const f = I & 1 ? 0.25 : 0.75;
      const p = i0 < 0 ? W - 1 : i0; const n = i0 + 1 >= W ? 0 : i0 + 1;
      const top = height[a + p] + (height[a + n] - height[a + p]) * f;
      const bot = height[b + p] + (height[b + n] - height[b + p]) * f;
      into[I] = top + (bot - top) * t + fineTile[fj + (I & 255)] * (0.05 + 0.13 * rough[a + p]);
    }
  };
  hRow(0, above); hRow(0, here); hRow(1, below);
  for (let J = 0; J < FH; J++) {
    const th = ((J + 0.5) / FH) * Math.PI; const s = Math.max(0.03, Math.sin(th));
    const east = FW / (Math.PI * 2 * PLANET_R * s) / 2; const south = FH / (Math.PI * PLANET_R) / 2;
    const fy = Math.max(0, Math.min(H - 1, (J + 0.5) / 2 - 0.5)); const j0 = Math.floor(fy); const j1 = Math.min(H - 1, j0 + 1); const t = fy - j0;
    const fj = (J & 255) * 256;
    for (let I = 0; I < FW; I++) {
      const o = (J * FW + I) * 4;
      const l = here[I === 0 ? FW - 1 : I - 1]; const r = here[I === FW - 1 ? 0 : I + 1];
      const sx = (l - r) * east; const sy = (above[I] - below[I]) * south;
      relief[o] = 128 + 60 * sx;
      relief[o + 1] = 128 + 60 * sy;
      relief[o + 3] = 255;
      const i0 = ((I + 1) >> 1) - 1; const f = I & 1 ? 0.25 : 0.75;
      const p = i0 < 0 ? W - 1 : i0; const n = i0 + 1 >= W ? 0 : i0 + 1;
      const a = j0 * W + p; const a2 = j0 * W + n; const b = j1 * W + p; const b2 = j1 * W + n;
      const hollow = here[I] - (blur[a] + (blur[b] - blur[a]) * t);
      const lit = Math.max(0.56, Math.min(1.34, 1 + hollow * 0.62 + fineTile[fj + ((I * 3) & 255)] * 0.30));
      const q00 = (1 - f) * (1 - t); const q10 = f * (1 - t); const q01 = (1 - f) * t; const q11 = f * t;
      const a3 = a * 3; const c3 = a2 * 3; const b3 = b * 3; const d3 = b2 * 3; const k = lit * 255;
      colour[o] = (rgb[a3] * q00 + rgb[c3] * q10 + rgb[b3] * q01 + rgb[d3] * q11) * k;
      colour[o + 1] = (rgb[a3 + 1] * q00 + rgb[c3 + 1] * q10 + rgb[b3 + 1] * q01 + rgb[d3 + 1] * q11) * k;
      colour[o + 2] = (rgb[a3 + 2] * q00 + rgb[c3 + 2] * q10 + rgb[b3 + 2] * q01 + rgb[d3 + 2] * q11) * k;
      colour[o + 3] = 255;
    }
    const spare = above; above = here; here = below; below = spare;
    hRow(Math.min(FH - 1, J + 2), below);
  }

  // 6. Where the deep stores lie: each part of the map belongs to the nearest store, and shines most at the places that reach down to it.
  let stores = (terrain?.stores || []).map((st) => ({ x: st.x, y: st.y }));
  const lasting = !stores.length && (terrain?.sites || []).some((q) => (q.deep || 0) > 0);
  if (lasting) stores = [{ x: 0, y: 0 }];
  const GW = 256; const GH = 128;
  const depth = { w: GW, h: GH, lasting, store: new Int16Array(GW * GH).fill(-1), strength: new Float32Array(GW * GH) };
  if (stores.length) {
    const wells = (terrain.sites || []).filter((q) => (q.deep || 0) > 0);
    const wide = Math.max(1.1, size * 0.045);
    for (let j = 0; j < GH; j++) {
      const my = (((j + 0.5) / GH - MAP.v0) / (MAP.v1 - MAP.v0)) * size - 0.5;
      if (my < -0.5 || my > size - 0.5) continue;
      for (let i = 0; i < GW; i++) {
        const mx = (((i + 0.5) / GW - MAP.u0) / (MAP.u1 - MAP.u0)) * size - 0.5;
        if (mx < -0.5 || mx > size - 0.5) continue;
        let d0 = 1e9; let d1 = 1e9; let best = 0;
        for (let k = 0; k < stores.length; k++) {
          const d = Math.max(Math.abs(mx - stores[k].x), Math.abs(my - stores[k].y));
          if (d < d0) { d1 = d0; d0 = d; best = k; } else if (d < d1) d1 = d;
        }
        let s = lasting ? 0 : 0.16 + 0.5 * Math.exp(-((d0 / (size * 0.13)) ** 2));
        for (const q of wells) {
          const dd = ((q.x - mx) ** 2 + (q.y - my) ** 2) / (2 * wide * wide);
          if (dd < 6) s += (lasting ? 0.5 : 0.75) * Math.exp(-dd);
        }
        const inner = Math.min(mx + 0.5, my + 0.5, size - 0.5 - mx, size - 0.5 - my);
        depth.store[j * GW + i] = best;
        depth.strength[j * GW + i] = Math.min(1.25, s) * smooth(0, size * 0.05, d1 - d0) * smooth(0, 1.2, inner + 0.3);
      }
    }
  }

  return {
    size, W: FW, H: FH, colour: new Uint8Array(colour.buffer), relief: new Uint8Array(relief.buffer), character, charW: W, charH: H, height, heightW: W, heightH: H, depth,
    small: smallPicture(colour, relief, FW, FH), rand, ms: performance.now() - began,
  };
}

function boxBlur(src, W, H, r) {
  const mid = new Float32Array(W * H); const out = new Float32Array(W * H); const n = 2 * r + 1;
  for (let j = 0; j < H; j++) {
    const o = j * W; let sum = 0;
    for (let q = -r; q <= r; q++) sum += src[o + ((q + W) % W)];
    for (let i = 0; i < W; i++) {
      mid[o + i] = sum / n;
      sum += src[o + ((i + r + 1) % W)] - src[o + ((i - r + W) % W)];
    }
  }
  for (let i = 0; i < W; i++) {
    let sum = 0;
    for (let q = -r; q <= r; q++) sum += mid[Math.max(0, Math.min(H - 1, q)) * W + i];
    for (let j = 0; j < H; j++) {
      out[j * W + i] = sum / n;
      sum += mid[Math.min(H - 1, j + r + 1) * W + i] - mid[Math.max(0, j - r) * W + i];
    }
  }
  return out;
}

// Soft grain of several sizes [radius, strength] in a tile, without the hard squares of plain chance.
function softGrain(rand, N, sizes) {
  const grain = new Float32Array(N * N);
  for (const [r, amp] of sizes) {
    const dots = new Float32Array(N * N); for (let i = 0; i < N * N; i++) dots[i] = rand() - 0.5;
    const soft = boxBlurTile(boxBlurTile(dots, N, r), N, r); let most = 0; for (let i = 0; i < N * N; i++) most = Math.max(most, Math.abs(soft[i]));
    for (let i = 0; i < N * N; i++) grain[i] += (soft[i] / most) * amp;
  }
  return grain;
}

// The blur above, for a tile that joins up with itself on all sides.
function boxBlurTile(src, N, r) {
  const mid = new Float32Array(N * N); const out = new Float32Array(N * N); const n = 2 * r + 1; const m = N - 1;
  for (let j = 0; j < N; j++) {
    let s = 0; for (let q = -r; q <= r; q++) s += src[j * N + (q & m)];
    for (let i = 0; i < N; i++) { mid[j * N + i] = s / n; s += src[j * N + ((i + r + 1) & m)] - src[j * N + ((i - r) & m)]; }
  }
  for (let i = 0; i < N; i++) {
    let s = 0; for (let q = -r; q <= r; q++) s += mid[(q & m) * N + i];
    for (let j = 0; j < N; j++) { out[j * N + i] = s / n; s += mid[((j + r + 1) & m) * N + i] - mid[((j - r) & m) * N + i]; }
  }
  return out;
}

// The map part of the globe's own colours, from pole to pole, lit from the upper left.
function smallPicture(colour, relief, W, H) {
  const c = document.createElement('canvas');
  c.width = 384; c.height = 318;
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(c.width, c.height);
  const wide = ((MAP.u1 - MAP.u0) * W) / c.width; const tall = H / c.height;
  for (let j = 0; j < c.height; j++) {
    for (let i = 0; i < c.width; i++) {
      const q = (j * c.width + i) * 4; let r = 0; let g = 0; let b = 0; let n = 0; let lit = 0;
      for (let J = Math.floor(j * tall); J < (j + 1) * tall && J < H; J++) {
        for (let I = Math.floor(MAP.u0 * W + i * wide); I < MAP.u0 * W + (i + 1) * wide; I++) {
          const o = (J * W + I) * 4; r += colour[o]; g += colour[o + 1]; b += colour[o + 2]; lit -= relief[o] + relief[o + 1] - 256; n++;
        }
      }
      const f = (1.22 + (lit / n) * 0.005) / n;
      img.data[q] = r * f; img.data[q + 1] = g * f; img.data[q + 2] = b * f; img.data[q + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  // the old picture was an <img>: code that asks whether it has loaded still gets an answer
  c.complete = true; c.naturalWidth = c.width; c.naturalHeight = c.height;
  return c;
}

/**
 * Close-up detail in one tile with four channels: fine grit, coarse rock, sand ripples, cracks.
 * A second tile holds the slopes of the grit and of the ripples. Both average out in the small mipmaps, and the slopes
 * to flat ground, so that nothing shimmers or makes a pattern from far away.
 */
export function makeDetailTile(pictures = {}) {
  const N = 512;
  const rand = makeRandom(4177);
  const data = new Uint8Array(N * N * 4);
  const lum = (img) => {
    if (!img) return null;
    const c = document.createElement('canvas'); c.width = N; c.height = N;
    const ctx = c.getContext('2d', { willReadFrequently: true }); ctx.drawImage(img, 0, 0, N, N);
    const px = ctx.getImageData(0, 0, N, N).data; const out = new Float32Array(N * N); let mean = 0;
    for (let i = 0; i < N * N; i++) { out[i] = (px[i * 4] * 0.3 + px[i * 4 + 1] * 0.59 + px[i * 4 + 2] * 0.11) / 255; mean += out[i]; }
    mean /= N * N;
    for (let i = 0; i < N * N; i++) out[i] = (out[i] - mean) / mean;
    return out;
  };
  const sand = lum(pictures.desert); const rock = lum(pictures.basalt);
  // cracks: the lines that are as near to one point as to the next
  const C = 9; const px = new Float32Array(C * C); const py = new Float32Array(C * C);
  for (let i = 0; i < C * C; i++) { px[i] = rand(); py[i] = rand(); }
  const grain = softGrain(rand, N, [[2, 0.13], [5, 0.15], [12, 0.15]]);
  const wave = (x, y, a, b, p) => Math.sin(((a * x + b * y) / N) * Math.PI * 2 + p);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const o = y * N + x;
      const bend = wave(x, y, 1, 2, 0.4) * 0.9 + wave(x, y, 3, -1, 2.1) * 0.5 + wave(x, y, -2, 5, 4.0) * 0.3;
      const ripple = Math.sin(((y * 26) / N) * Math.PI * 2 + bend * 2.6);
      const cxf = ((x + wave(x, y, 2, 5, 1) * 7 + wave(x, y, 9, 4, 3) * 3) / N) * C; const cyf = ((y + wave(x, y, 5, 3, 2) * 7 + wave(x, y, 3, 11, 5) * 3) / N) * C;
      const ci = Math.floor(cxf); const cj = Math.floor(cyf); let d1 = 9; let d2 = 9;
      for (let b = -1; b <= 1; b++) {
        for (let a = -1; a <= 1; a++) {
          const k = (((cj + b) % C) + C) % C * C + (((ci + a) % C) + C) % C;
          const dx = ci + a + px[k] - cxf; const dy = cj + b + py[k] - cyf; const d = dx * dx + dy * dy;
          if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
        }
      }
      const line = 1 - smooth(0.0, 0.16, Math.sqrt(d2) - Math.sqrt(d1));
      const grit = grain[o];
      data[o * 4] = 255 * clamp01(0.5 + (sand ? sand[o] * 0.85 : 0) + grit * 0.7);
      data[o * 4 + 1] = 255 * clamp01(0.5 + (rock ? rock[o] * 0.95 : 0) + grit);
      data[o * 4 + 2] = 255 * clamp01(0.5 + ripple * 0.33 + grit * 0.4);
      data[o * 4 + 3] = 255 * line;
    }
  }
  const slopes = new Uint8Array(N * N * 4); const m = N - 1;
  const rise = (x, y) => { const o = ((y & m) * N + (x & m)) * 4; return data[o] * 0.5 + data[o + 1] * 0.5 - data[o + 3] * 0.22; };
  const wavy = (x, y) => data[((y & m) * N + (x & m)) * 4 + 2];
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const o = (y * N + x) * 4;
      // over two pixels and more, for a slope taken from one pixel to the next would be all speckle
      slopes[o] = 128 + clamp(-(rise(x + 2, y) - rise(x - 2, y)) * 1.5, -127, 127); slopes[o + 1] = 128 + clamp(-(rise(x, y + 2) - rise(x, y - 2)) * 1.5, -127, 127);
      slopes[o + 2] = 128 + clamp(-(wavy(x + 2, y) - wavy(x - 2, y)) * 1.5, -127, 127); slopes[o + 3] = 128 + clamp(-(wavy(x, y + 2) - wavy(x, y - 2)) * 1.5, -127, 127);
    }
  }
  return [data, slopes].map((pixels) => {
    const tex = new THREE.DataTexture(pixels, N, N, THREE.RGBAFormat);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.magFilter = THREE.LinearFilter; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.generateMipmaps = true;
    tex.anisotropy = 4; tex.needsUpdate = true;
    return tex;
  });
}

// ---------------------------------------------------------------------------
// Shaders
// ---------------------------------------------------------------------------
// The same sun for the ground and for all that stands on it. uNight is what is left of the light on the dark side,
// and uDay is less at night, for the map reaches so far around the globe that the sun would always stand over some of it.
const SUN_GLSL = `
uniform vec3 uSun;
uniform float uNight, uDay;
float sunUp(vec3 N) { return smoothstep(-0.10, 0.24, dot(N, uSun)) * uDay; }
vec3 sunTint(vec3 N) { return mix(vec3(1.30, 0.56, 0.28), vec3(1.07, 0.99, 0.89), smoothstep(0.02, 0.42, dot(N, uSun))); }
vec3 skyLight(float up) { return mix(vec3(0.19, 0.205, 0.255) * uNight, vec3(0.35, 0.365, 0.39), up); }
`;

export const GROUND_VERT = `
varying vec3 vP;
varying vec2 vUv;
void main() {
  vP = position;
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

export const GROUND_FRAG = `
uniform sampler2D uColour, uRelief, uCharacter, uGlow, uDetail, uSlopes;
uniform float uNear, uTime, uSize, uGrid, uGlowOn;
uniform vec4 uMap;
varying vec3 vP;
varying vec2 vUv;
${SUN_GLSL}
// shifted from side to side, or the ground would be its own mirror image where two sides meet
const vec2 ON_TOP = vec2(0.31, 0.77), IN_FRONT = vec2(0.53, 0.19);
vec4 onThreeSides(vec3 p, vec3 w) {
  return texture2D(uDetail, p.zy) * w.x + texture2D(uDetail, p.xz + ON_TOP) * w.y + texture2D(uDetail, p.xy + IN_FRONT) * w.z;
}
// the slopes of the detail, turned into space on each of the three sides
vec3 smallSlopes(vec3 p, vec3 w, float ripples) {
  vec4 x = (texture2D(uSlopes, p.zy) - 0.50196) * w.x, y = (texture2D(uSlopes, p.xz + ON_TOP) - 0.50196) * w.y, z = (texture2D(uSlopes, p.xy + IN_FRONT) - 0.50196) * w.z;
  vec2 a = x.xy + x.zw * ripples, b = y.xy + y.zw * ripples, c = z.xy + z.zw * ripples;
  return vec3(b.x + c.x, a.y + c.y, a.x + b.y);
}
void main() {
  vec3 N = normalize(vP);
  vec3 E = normalize(vec3(N.z, 0.0, -N.x) + vec3(0.0, 0.0, 1e-5));
  vec3 S = cross(E, N);
  vec2 slope = (texture2D(uRelief, vUv).xy * 255.0 - 128.0) / 60.0;
  vec3 n = normalize(N + (E * slope.x + S * slope.y) * mix(2.3, 1.15, uNear));

  vec3 w = pow(abs(N), vec3(7.0));
  w /= w.x + w.y + w.z;
  vec4 close = onThreeSides(vP * 0.105, w);
  vec4 far = onThreeSides(vP * 0.029 + 0.37, w);

  // borders fray with the grit of the ground, or they would be a blur from close by
  vec2 fray = vUv + vec2(close.g - 0.5 + far.r - 0.5, close.r - 0.5 + far.g - 0.5) * vec2(0.0055, 0.0100);
  vec3 col = texture2D(uColour, fray).rgb;
  vec4 kind = texture2D(uCharacter, fray);

  // grit and rock up close, each kind of ground with its own (dry mineral geology, zero water)
  vec3 V = normalize(cameraPosition - vP);
  float grain = mix(close.r, close.g, kind.b) - 0.5;
  float broad = mix(far.r, far.g, kind.b) - 0.5;
  float crack = smoothstep(0.38, 0.94, close.a);
  float rimCrack = smoothstep(0.16, 0.42, close.a) * (1.0 - crack);
  float strata = sin(vP.y * 1.85 + far.r * 6.4) * 0.045 * uNear * (1.0 - kind.g * 0.7);
  float tone = 1.0 + grain * mix(0.95, 1.10, uNear) + broad * 0.72 + (close.b - 0.5) * mix(0.20, 0.34, uNear) * kind.r + strata;
  tone *= 1.0 - 0.30 * crack * kind.g + 0.14 * rimCrack * kind.g * uNear - 0.24 * crack * kind.b * smoothstep(0.34, 0.66, far.g);
  float tuft = smoothstep(0.46, 0.74, close.g + broad * 0.6) * kind.a;
  col *= tone;
  col = mix(col, col * vec3(0.50, 0.62, 0.34), tuft * 0.75);
  n = normalize(n + smallSlopes(vP * 0.105, w, kind.r * 1.75) * mix(0.35, 1.55, uNear));

  // energy deep below shows through focused geological seams; where lifted out the ground turns grey
  vec2 deep = texture2D(uGlow, vUv).rg * uGlowOn;
  float coreDeep = smoothstep(0.22, 0.78, deep.r);
  float patchy = 0.32 + 0.92 * smoothstep(0.42, 0.64, far.g);
  float seam = (pow(far.a, 9.5) * 1.05 + pow(far.a, 2.6) * 0.14) * patchy + pow(close.a, 9.5) * 0.30 * uNear * patchy * coreDeep;
  col = mix(col, vec3(dot(col, vec3(0.3, 0.5, 0.2))) * 0.72, deep.g * 0.62);
  col *= 1.0 - 0.42 * seam * max(deep.g, deep.r * 0.38);

  float up = sunUp(N);
  float lamb = max(0.0, dot(n, uSun));
  vec3 light = sunTint(N) * up * lamb * 1.78 + skyLight(up) * (0.62 + 0.38 * dot(n, N));
  // a faint light from behind, so that the dark side keeps its shape
  light += vec3(0.19, 0.215, 0.275) * uNight * (1.0 - up) * max(0.0, dot(n, normalize(N * 0.7 + E * 0.5 - S * 0.5)));
  vec3 lit = col * light;
  // subtle dry mineral glint on fractured basalt/ore slopes up close
  float glint = pow(max(0.0, dot(reflect(-uSun, n), V)), 20.0) * 0.11 * kind.b * up * uNear;
  lit += sunTint(N) * glint * (0.45 + 0.55 * col);

  float breath = 0.93 + 0.07 * sin(uTime * 0.7 + far.r * 9.0);
  vec3 ember = mix(vec3(1.0, 0.33, 0.05), vec3(1.0, 0.66, 0.20), deep.r);
  lit += ember * deep.r * (seam * mix(1.05, 0.34, uNear) + 0.03 * coreDeep) * breath * mix(0.95, 0.36, up);

  // squares of the map: thin lines up close, every fifth one from afar, and the edge of the map always
  vec2 g = (vUv - uMap.xy) / (uMap.zw - uMap.xy) * uSize;
  vec2 fw = max(fwidth(g), vec2(1e-5));
  float within = step(0.0, g.x) * step(g.x, uSize) * step(0.0, g.y) * step(g.y, uSize);
  vec2 a1 = 1.0 - smoothstep(0.0, 1.1, abs(fract(g - 0.5) - 0.5) / fw);
  vec2 a5 = 1.0 - smoothstep(0.0, 1.1, abs(fract(g / 5.0 - 0.5) - 0.5) * 5.0 / fw);
  float thin = max(a1.x * (1.0 - smoothstep(0.02, 0.07, fw.x)), a1.y * (1.0 - smoothstep(0.02, 0.07, fw.y)));
  float wide = max(a5.x * (1.0 - smoothstep(0.05, 0.30, fw.x)), a5.y * (1.0 - smoothstep(0.05, 0.30, fw.y)));
  vec2 off = min(abs(g), abs(g - uSize)) / fw;
  float side = max((1.0 - smoothstep(0.4, 1.6, off.x)) * step(-0.5, g.y) * step(g.y, uSize + 0.5), (1.0 - smoothstep(0.4, 1.6, off.y)) * step(-0.5, g.x) * step(g.x, uSize + 0.5));
  lit = mix(lit, vec3(0.42, 0.74, 0.82) * (0.45 + 0.45 * up), uGrid * max(max(thin * 0.10, wide * 0.12) * within, side * 0.38));

  // air between the eye and the limb
  float rim = pow(1.0 - max(0.0, dot(N, V)), 4.0);
  lit = mix(lit, vec3(0.34, 0.40, 0.45) * (0.08 + 0.95 * up), rim * mix(0.50, 0.42, uNear));

  gl_FragColor = vec4(lit, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

export const AIR_VERT = `
varying vec3 vPosW;
void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vPosW = wp.xyz;
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

// The air is thickest at the ground and thins out above it: brightness follows how near a line of sight passes.
export const AIR_FRAG = `
uniform float uLow, uHigh;
varying vec3 vPosW;
${SUN_GLSL}
void main() {
  vec3 dir = normalize(vPosW - cameraPosition);
  vec3 near = cameraPosition - dir * dot(cameraPosition, dir);
  float t = clamp((length(near) - uLow) / (uHigh - uLow), 0.0, 1.0);
  float glow = exp(-t * 4.2) * (1.0 - t);
  float up = smoothstep(-0.32, 0.55, dot(normalize(near), uSun)) * uDay;
  vec3 col = mix(vec3(0.05, 0.15, 0.34) * uNight, vec3(0.28, 0.74, 1.0), up);
  gl_FragColor = vec4(col * glow * (0.28 + 0.62 * up), 1.0);
  #include <colorspace_fragment>
}
`;

export const DUST_VERT = `
varying vec2 vUv;
varying vec3 vN;
varying vec3 vAt;
void main() {
  vUv = uv;
  vAt = (modelMatrix * vec4(position, 1.0)).xyz;
  vN = normalize(mat3(modelMatrix) * position);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

export const DUST_FRAG = `
uniform sampler2D uMask;
uniform float uThick;
varying vec2 vUv;
varying vec3 vN;
varying vec3 vAt;
${SUN_GLSL}
void main() {
  // thinner towards the limb, so that no veil hangs in empty space
  float a = texture2D(uMask, vUv).r * uThick * smoothstep(0.10, 0.55, dot(normalize(vN), normalize(cameraPosition - vAt)));
  float up = sunUp(normalize(vN));
  gl_FragColor = vec4(vec3(0.93, 0.84, 0.72) * (sunTint(vN) * up * 0.95 + skyLight(up) * 0.5), a * (0.25 + 0.75 * up));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

export const ROCK_VERT = `
varying vec3 vN;
varying vec3 vUp;
varying vec3 vC;
void main() {
  vec4 wp = instanceMatrix * vec4(position, 1.0);
  vN = normalize(mat3(instanceMatrix) * normal);
  vUp = normalize(wp.xyz);
  vC = instanceColor;
  gl_Position = projectionMatrix * modelViewMatrix * wp;
}
`;

export const ROCK_FRAG = `
varying vec3 vN;
varying vec3 vUp;
varying vec3 vC;
${SUN_GLSL}
void main() {
  float up = sunUp(vUp);
  vec3 n = normalize(vN);
  vec3 c = vC * (sunTint(vUp) * up * max(0.0, dot(n, uSun)) * 2.3 + skyLight(up) * (0.95 + 0.35 * dot(n, vUp)));
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

// ---------------------------------------------------------------------------
// Batches: everything of one sort is drawn in one go. Each frame they are emptied and filled again.
// ---------------------------------------------------------------------------
class Batch {
  constructor(material, fields, room = 128) {
    this.fields = fields; // {name: how many numbers}
    this.room = 0;
    this.count = 0;
    this.geo = new THREE.InstancedBufferGeometry();
    this.geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
    this.geo.setIndex([0, 1, 2, 0, 2, 3]);
    this.mesh = new THREE.Mesh(this.geo, material);
    this.mesh.frustumCulled = false;
    this.grow(room);
  }

  grow(room) {
    for (const [name, n] of Object.entries(this.fields)) {
      const old = this.geo.getAttribute(name);
      const arr = new Float32Array(room * n);
      if (old) arr.set(old.array);
      const attr = new THREE.InstancedBufferAttribute(arr, n);
      attr.setUsage(THREE.DynamicDrawUsage);
      this.geo.setAttribute(name, attr);
      this[name] = arr;
    }
    // buffers of the old size are let go; three makes new ones at the next draw
    if (this.room) this.geo.dispose();
    this.room = room;
  }

  clear() { this.count = 0; }

  next() {
    if (this.count >= this.room) this.grow(this.room * 2);
    return this.count++;
  }

  flush() {
    this.geo.instanceCount = this.count;
    this.mesh.visible = this.count > 0;
    for (const [name, n] of Object.entries(this.fields)) {
      const attr = this.geo.getAttribute(name);
      attr.clearUpdateRanges();
      attr.addUpdateRange(0, this.count * n);
      attr.needsUpdate = true;
    }
  }

  dispose() { this.geo.dispose(); this.mesh.material.dispose(); }
}

const FIGURE_VERT = `
attribute vec3 iPos;
attribute vec2 iSize;
attribute vec4 iTint;
attribute vec4 iState;
uniform float uCells;
uniform vec2 uAnchor;
varying vec2 vUv;
varying vec4 vTint;
varying vec4 vState;
varying vec3 vN;
void main() {
  vec2 c = position.xy * 0.5 + 0.5;
  float cell = iState.w;
  vec2 q = vec2(iSize.x < 0.0 ? 1.0 - c.x : c.x, c.y);
  vUv = (vec2(mod(cell, uCells), uCells - 1.0 - floor(cell / uCells)) + q) / uCells;
  vTint = iTint;
  vState = iState;
  vN = normalize(iPos);
  vec2 off = (c - uAnchor) * vec2(abs(iSize.x), iSize.y);
  float sn = sin(iState.x), cs = cos(iState.x);
  vec4 mv = viewMatrix * vec4(iPos, 1.0);
  mv.xy += vec2(cs * off.x - sn * off.y, sn * off.x + cs * off.y);
  gl_Position = projectionMatrix * mv;
  // as if it stood a little nearer, so that a rise in the ground does not cut off its feet
  vec4 nearer = projectionMatrix * vec4(mv.xy, mv.z + 0.55 * iSize.y, 1.0);
  gl_Position.z = nearer.z / nearer.w * gl_Position.w;
}
`;

const FIGURE_FRAG = `
uniform sampler2D uMap;
uniform float uFlat;
varying vec2 vUv;
varying vec4 vTint;
varying vec4 vState;
varying vec3 vN;
${SUN_GLSL}
float speck(vec2 p) { return fract(sin(dot(floor(p), vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec4 t = texture2D(uMap, vUv);
  float a = t.a;
  #ifdef SOLID
    a = clamp((a - 0.42) / max(fwidth(a), 0.0001) + 0.5, 0.0, 1.0);
    if (vState.y > 0.0) a *= step(vState.y, speck(vUv * 170.0) * 0.999 + 0.0005);
    if (a < 0.02) discard;
  #else
    a *= 1.0 - vState.y;
    if (a < 0.01) discard;
  #endif
  vec3 c = t.rgb;
  float lum = dot(c, vec3(0.3, 0.59, 0.11));
  float stain = vTint.a * mix(1.0, smoothstep(0.10, 0.42, lum), uFlat);
  c = mix(c, vTint.rgb * (0.30 + 1.25 * lum), stain);
  float up = sunUp(vN);
  float hot = max(c.r, max(c.g, c.b)), cold = min(c.r, min(c.g, c.b));
  float lamp = smoothstep(0.30, 0.75, hot) * smoothstep(0.30, 0.65, (hot - cold) / max(hot, 0.001));
  #ifdef SOLID
    vec3 light = sunTint(vN) * up * 0.92 + skyLight(up) * 1.35;
    c = c * mix(light, vec3(1.0), lamp * 0.6 * (1.0 - up)) + c * lamp * (1.0 - up) * 0.5;
  #endif
  c *= 1.0 + vState.z;
  gl_FragColor = vec4(c, a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

/** Figures that always face the eye and stand on the ground with their feet. */
export class FigureBatch extends Batch {
  constructor(texture, shared, { cells = 1, anchor = [0.5, 0.07], solid = true, stainLightOnly = false, room = 64 } = {}) {
    const mat = new THREE.ShaderMaterial({
      vertexShader: FIGURE_VERT,
      fragmentShader: FIGURE_FRAG,
      defines: solid ? { SOLID: '' } : {},
      uniforms: {
        uMap: { value: texture }, uCells: { value: cells }, uAnchor: { value: new THREE.Vector2(...anchor) },
        uFlat: { value: stainLightOnly ? 1 : 0 }, uSun: shared.uSun, uNight: shared.uNight, uDay: shared.uDay,
      },
      transparent: true,
      blending: solid ? THREE.NoBlending : THREE.NormalBlending,
      depthWrite: solid,
      toneMapped: solid,
    });
    mat.alphaToCoverage = solid;
    super(mat, { iPos: 3, iSize: 2, iTint: 4, iState: 4 }, room);
    this.mesh.renderOrder = solid ? 3 : 7;
  }

  add(pos, width, height, { roll = 0, gone = 0, bright = 0, cell = 0, tint = null, stain = 0 } = {}) {
    const i = this.next();
    this.iPos[i * 3] = pos.x; this.iPos[i * 3 + 1] = pos.y; this.iPos[i * 3 + 2] = pos.z;
    this.iSize[i * 2] = width; this.iSize[i * 2 + 1] = height;
    this.iTint[i * 4] = tint ? tint.r : 1; this.iTint[i * 4 + 1] = tint ? tint.g : 1; this.iTint[i * 4 + 2] = tint ? tint.b : 1; this.iTint[i * 4 + 3] = tint ? stain : 0;
    this.iState[i * 4] = roll; this.iState[i * 4 + 1] = gone; this.iState[i * 4 + 2] = bright; this.iState[i * 4 + 3] = cell;
  }
}

const SOFT_VERT = `
attribute vec3 iPos;
attribute vec3 iFlat;
attribute vec4 iForm;
attribute vec4 iTint;
attribute float iCover;
varying vec2 vQ;
varying vec4 vForm;
varying vec4 vTint;
varying float vCover;
void main() {
  vQ = position.xy;
  vForm = iForm;
  vTint = iTint;
  vCover = iCover;
  vec4 mv;
  float pull = 0.35;
  if (dot(iFlat, iFlat) > 0.5) {
    vec3 e = normalize(vec3(iFlat.z, 0.0, -iFlat.x) + vec3(0.0, 0.0, 1e-5));
    vec3 s = cross(e, iFlat);
    mv = viewMatrix * vec4(iPos + (e * position.x - s * position.y) * iForm.x, 1.0);
    pull = 0.5 + 0.45 * iForm.x;
  } else {
    mv = viewMatrix * vec4(iPos, 1.0);
    mv.xy += position.xy * iForm.x;
  }
  gl_Position = projectionMatrix * mv;
  vec4 nearer = projectionMatrix * vec4(mv.xy, mv.z + pull, 1.0);
  gl_Position.z = nearer.z / nearer.w * gl_Position.w;
}
`;

// iForm: size, sort (0 soft spot, 1 ring, 2 ring in four parts, 3 spark), radius of the ring, thickness
const SOFT_FRAG = `
varying vec2 vQ;
varying vec4 vForm;
varying vec4 vTint;
varying float vCover;
void main() {
  float r = length(vQ);
  if (r > 1.0) discard;
  float a;
  if (vForm.y < 0.5) { a = 1.0 - r; a *= a * (3.0 - 2.0 * a); }
  else if (vForm.y < 2.5) {
    float aa = fwidth(r);
    a = 1.0 - smoothstep(vForm.w, vForm.w + max(aa * 1.5, vForm.w * 0.6), abs(r - vForm.z));
    if (vForm.y > 1.5) a *= 1.0 - smoothstep(0.36, 0.40, abs(fract(atan(vQ.y, vQ.x) / 1.5707963) - 0.5));
  } else { a = pow(1.0 - r, 2.2) * 0.55 + smoothstep(0.34, 0.10, r); }
  a *= vTint.a;
  gl_FragColor = vec4(vTint.rgb, 1.0);
  #include <colorspace_fragment>
  gl_FragColor = vec4(gl_FragColor.rgb * a, a * vCover);
}
`;

const PREMULTIPLIED = {
  transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
  blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, toneMapped: false,
};

/** Soft spots, rings and sparks, lying on the ground or facing the eye. Cover 0 adds light, cover 1 hides what is behind. */
export class SoftBatch extends Batch {
  constructor(order, room = 256) {
    super(new THREE.ShaderMaterial({ vertexShader: SOFT_VERT, fragmentShader: SOFT_FRAG, ...PREMULTIPLIED }), { iPos: 3, iFlat: 3, iForm: 4, iTint: 4, iCover: 1 }, room);
    this.mesh.renderOrder = order;
  }

  add(pos, flat, size, color, alpha, cover = 0, sort = 0, ring = 0, thick = 0) {
    if (alpha <= 0.004) return;
    const i = this.next();
    this.iPos[i * 3] = pos.x; this.iPos[i * 3 + 1] = pos.y; this.iPos[i * 3 + 2] = pos.z;
    this.iFlat[i * 3] = flat ? flat.x : 0; this.iFlat[i * 3 + 1] = flat ? flat.y : 0; this.iFlat[i * 3 + 2] = flat ? flat.z : 0;
    this.iForm[i * 4] = size; this.iForm[i * 4 + 1] = sort; this.iForm[i * 4 + 2] = ring; this.iForm[i * 4 + 3] = thick;
    this.iTint[i * 4] = color.r; this.iTint[i * 4 + 1] = color.g; this.iTint[i * 4 + 2] = color.b; this.iTint[i * 4 + 3] = alpha;
    this.iCover[i] = cover;
  }
}

const RIBBON_VERT = `
attribute vec3 iA;
attribute vec3 iB;
attribute vec4 iTint;
attribute vec3 iWide;
uniform vec2 uView;
varying float vAcross;
varying vec4 vTint;
void main() {
  float t = position.x * 0.5 + 0.5;
  vec4 a = projectionMatrix * viewMatrix * vec4(iA, 1.0);
  vec4 b = projectionMatrix * viewMatrix * vec4(iB, 1.0);
  vec2 d = (b.xy / b.w - a.xy / a.w) * uView;
  d = length(d) > 0.001 ? normalize(d) : vec2(1.0, 0.0);
  vec4 p = mix(a, b, t);
  p.xy += vec2(-d.y, d.x) * position.y * iWide.x / uView * p.w;
  gl_Position = p;
  vAcross = position.y;
  vTint = vec4(iTint.rgb, iTint.a * mix(iWide.y, iWide.z, t));
}
`;

const RIBBON_FRAG = `
varying float vAcross;
varying vec4 vTint;
void main() {
  float a = 1.0 - abs(vAcross);
  a = a * a * (3.0 - 2.0 * a) * vTint.a;
  gl_FragColor = vec4(vTint.rgb, 1.0);
  #include <colorspace_fragment>
  gl_FragColor = vec4(gl_FragColor.rgb * a, 0.0);
}
`;

/** Lines of light with a width in pixels; each piece can fade from one end to the other. */
export class RibbonBatch extends Batch {
  constructor(room = 512) {
    const view = { value: new THREE.Vector2(1, 1) };
    super(new THREE.ShaderMaterial({ vertexShader: RIBBON_VERT, fragmentShader: RIBBON_FRAG, uniforms: { uView: view }, ...PREMULTIPLIED }), { iA: 3, iB: 3, iTint: 4, iWide: 3 }, room);
    this.view = view.value;
    this.mesh.renderOrder = 5;
  }

  add(a, b, color, alphaA, alphaB, px) {
    if (alphaA <= 0.004 && alphaB <= 0.004) return;
    const i = this.next();
    this.iA[i * 3] = a.x; this.iA[i * 3 + 1] = a.y; this.iA[i * 3 + 2] = a.z;
    this.iB[i * 3] = b.x; this.iB[i * 3 + 1] = b.y; this.iB[i * 3 + 2] = b.z;
    this.iTint[i * 4] = color.r; this.iTint[i * 4 + 1] = color.g; this.iTint[i * 4 + 2] = color.b; this.iTint[i * 4 + 3] = 1;
    this.iWide[i * 3] = px; this.iWide[i * 3 + 1] = alphaA; this.iWide[i * 3 + 2] = alphaB;
  }
}

// ---------------------------------------------------------------------------
// Small signs for what a being does: drawn once, sixteen to a sheet
// ---------------------------------------------------------------------------
export const SIGNS = { book: 0, page: 1, eye: 2, lock: 3, shield: 4, no: 5, sleep: 6, wake: 7, pick: 8, tool: 9, dead: 10, search: 11 };

export function makeSignSheet() {
  const S = 128; const c = document.createElement('canvas');
  c.width = c.height = S * 4;
  const g = c.getContext('2d');
  const draw = (cell, color, fn) => {
    g.save();
    g.translate((cell % 4) * S + S / 2, Math.floor(cell / 4) * S + S / 2);
    g.lineJoin = g.lineCap = 'round';
    for (const pass of [0, 1]) {
      g.strokeStyle = pass ? color : 'rgba(8,10,14,0.92)';
      g.fillStyle = pass ? color : 'rgba(8,10,14,0.92)';
      g.lineWidth = pass ? 8 : 20;
      fn(pass);
    }
    g.restore();
  };
  const line = (...p) => { g.beginPath(); g.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) g.lineTo(p[i], p[i + 1]); g.stroke(); };
  const shut = (...p) => { g.beginPath(); g.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) g.lineTo(p[i], p[i + 1]); g.closePath(); g.stroke(); };
  draw(SIGNS.book, '#ffe9b8', () => { shut(0, -24, 40, -32, 40, 24, 0, 34, -40, 24, -40, -32); line(0, -24, 0, 34); });
  draw(SIGNS.page, '#fff6dc', () => { shut(-28, -40, 14, -40, 30, -24, 30, 40, -28, 40); line(-12, -12, 14, -12); line(-12, 6, 14, 6); line(-12, 24, 6, 24); });
  draw(SIGNS.eye, '#cfe8ff', () => { g.beginPath(); g.moveTo(-42, 0); g.quadraticCurveTo(0, -42, 42, 0); g.quadraticCurveTo(0, 42, -42, 0); g.stroke(); g.beginPath(); g.arc(0, 0, 10, 0, 7); g.fill(); g.stroke(); });
  draw(SIGNS.lock, '#ffd88a', () => { g.beginPath(); g.rect(-28, -4, 56, 42); g.stroke(); g.beginPath(); g.arc(0, -6, 20, Math.PI, 0); g.stroke(); });
  draw(SIGNS.shield, '#ffd88a', () => { g.beginPath(); g.moveTo(0, -40); g.lineTo(34, -26); g.quadraticCurveTo(34, 22, 0, 42); g.quadraticCurveTo(-34, 22, -34, -26); g.closePath(); g.stroke(); });
  draw(SIGNS.no, '#ff8f7d', () => { line(-24, -24, 24, 24); line(24, -24, -24, 24); });
  draw(SIGNS.sleep, '#ffc46b', () => { line(-34, -4, -4, -4, -34, 34, -4, 34); line(8, -40, 34, -40, 8, -8, 34, -8); });
  draw(SIGNS.wake, '#fff0a8', () => { g.beginPath(); g.arc(0, 0, 15, 0, 7); g.stroke(); for (let i = 0; i < 8; i++) { const a = (i * Math.PI) / 4; line(Math.cos(a) * 30, Math.sin(a) * 30, Math.cos(a) * 42, Math.sin(a) * 42); } });
  // the pick hangs from its handle's end at the middle of the lower edge, so that it can swing
  draw(SIGNS.pick, '#e6e1d6', () => { line(0, 52, 0, -30); g.beginPath(); g.moveTo(-40, -14); g.quadraticCurveTo(0, -52, 40, -14); g.stroke(); });
  draw(SIGNS.tool, '#d8e6ee', () => { g.beginPath(); g.arc(0, 0, 20, 0, 7); g.stroke(); for (let i = 0; i < 6; i++) { const a = (i * Math.PI) / 3; line(Math.cos(a) * 26, Math.sin(a) * 26, Math.cos(a) * 40, Math.sin(a) * 40); } });
  draw(SIGNS.dead, '#d9dde2', () => { g.beginPath(); g.moveTo(-26, 40); g.lineTo(-26, -14); g.arc(0, -14, 26, Math.PI, 0); g.lineTo(26, 40); g.closePath(); g.stroke(); line(0, -22, 0, 12); line(-12, -10, 12, -10); });
  draw(SIGNS.search, '#cfe8ff', () => { g.beginPath(); g.arc(-8, -8, 24, 0, 7); g.stroke(); line(10, 10, 36, 36); });
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}
