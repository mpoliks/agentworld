// WORLD LAB · Inscribed 3D Geoscape Sphere & 2D StarCraft Surface Renderer
// Pre-bakes a 1024x512 Mar Sara / Chiron 90s SVGA planetary crust texture from
// live world (seed, sites, stores), projects it at 60fps onto an inscribed 3D
// rotating sphere with directional relief + ocean glint + atmospheric Fresnel rim,
// and anchors real pre-rendered PNG sprites with shadows and VFX.

import { getFactionSkin } from './sprites.js';
import { drawTargetLock, drawTradeArcs } from './fx.js';
import { PlanetWebGLRenderer } from './planet_gl.js';

const TEX_W = 1024;
const TEX_H = 512;
const SPHERE_RES = 340; // Fast typed-array pixel blitter (~85k pixels inside disk => <1.8ms/frame!)

const BAYER4 = [
  0, 8, 2, 10,
  12, 4, 14, 6,
  3, 11, 1, 9,
  15, 7, 13, 5,
];

function hash2(x, y, seed) {
  let n = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(seed, 1442695041);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}

function smoothNoise(u, v, freqX, freqY, seed) {
  const gx = ((u % 1) + 1) % 1 * freqX;
  const gy = Math.max(0, Math.min(0.9999, v)) * freqY;
  const x0 = Math.floor(gx);
  const y0 = Math.floor(gy);
  const x1 = (x0 + 1) % freqX;
  const y1 = Math.min(freqY, y0 + 1);
  const fx = gx - x0;
  const fy = gy - y0;
  const sx = fx * fx * (3 - 2 * fx);
  const sy = fy * fy * (3 - 2 * fy);
  const n00 = hash2(x0, y0, seed);
  const n10 = hash2(x1, y0, seed);
  const n01 = hash2(x0, y1, seed);
  const n11 = hash2(x1, y1, seed);
  const nx0 = n00 + (n10 - n00) * sx;
  const nx1 = n01 + (n11 - n01) * sx;
  return nx0 + (nx1 - nx0) * sy;
}

function fbm(u, v, seed) {
  return (
    smoothNoise(u, v, 8, 4, seed + 11) * 0.48
    + smoothNoise(u, v, 16, 8, seed + 29) * 0.28
    + smoothNoise(u, v, 32, 16, seed + 53) * 0.15
    + smoothNoise(u, v, 64, 32, seed + 97) * 0.09
  );
}

// Fast lookup table for pixels inside the SPHERE_RES x SPHERE_RES unit disk
function buildSphereLUT(size) {
  const half = size * 0.5;
  const rMax = half - 1.5;
  const invR = 1 / rMax;
  const pixels = [];
  for (let py = 0; py < size; py++) {
    const ny = (py + 0.5 - half) * invR;
    const ny2 = ny * ny;
    for (let px = 0; px < size; px++) {
      const nx = (px + 0.5 - half) * invR;
      const d2 = nx * nx + ny2;
      if (d2 >= 1.0) continue;
      const nz = Math.sqrt(1.0 - d2);
      // Directional top-left key sunlight + subtle cyan fill on bottom-right
      const sunDot = nx * -0.52 + ny * -0.44 + nz * 0.73;
      const shade = Math.max(0.24, Math.min(1.18, 0.34 + Math.max(0, sunDot) * 0.88));
      // Specular reflection for oceans
      const spec = Math.pow(Math.max(0, sunDot), 18) * 0.36;
      // Atmospheric limb Fresnel glow
      const fresnel = Math.pow(1.0 - nz, 2.75);
      pixels.push(py * size + px, nx, ny, nz, shade, spec, fresnel);
    }
  }
  return new Float32Array(pixels);
}

const SPHERE_LUT = buildSphereLUT(SPHERE_RES);

export class WorldGlobeRenderer {
  constructor(canvas, sprites, fx, glCanvas = null) {
    this.canvas = canvas;
    this.glPlanet = glCanvas ? new PlanetWebGLRenderer(glCanvas) : null;
    this.useGL = Boolean(this.glPlanet && this.glPlanet.ready);
    this.ctx = canvas.getContext('2d', { alpha: this.useGL });
    this.sprites = sprites;
    this.fx = fx;

    // Satellite albedo preview image for the X-COM radar minimap
    this.minimapAlbedo = new Image();
    this.minimapAlbedo.decoding = 'async';
    this.minimapAlbedo.src = '/world_lab/assets/planet/albedo.jpg';

    // Camera state
    this.viewMode = 'globe'; // 'globe' | 'flat'
    this.rotLon = -0.55;
    this.rotLat = 0.24;
    this.targetLon = null;
    this.targetLat = null;
    this.velLon = 0;
    this.velLat = 0;
    this.autoSpin = true;
    this.zoom = 1.05;
    this.flatPanX = 0;
    this.flatPanY = 0;

    // Layers
    this.layers = {
      arcs: true,
      resources: true,
      grid: true,
      labels: true,
      aquifers: true,
      clouds: true,
    };

    // Cached planetary crust texture
    this._texKey = '';
    this._texCanvas = document.createElement('canvas');
    this._texCanvas.width = TEX_W;
    this._texCanvas.height = TEX_H;
    this._texCtx = this._texCanvas.getContext('2d');
    this._texU32 = new Uint32Array(TEX_W * TEX_H);
    this._texIsWater = new Uint8Array(TEX_W * TEX_H);

    // Offscreen sphere projection buffer
    this._sphereCanvas = document.createElement('canvas');
    this._sphereCanvas.width = SPHERE_RES;
    this._sphereCanvas.height = SPHERE_RES;
    this._sphereCtx = this._sphereCanvas.getContext('2d');
    this._sphereImg = this._sphereCtx.createImageData(SPHERE_RES, SPHERE_RES);
    this._sphereU32 = new Uint32Array(this._sphereImg.data.buffer);
    this._lastSphereLon = 999;
    this._lastSphereLat = 999;
    this._sphereDirty = true;

    // Starfield
    this._stars = [];
    for (let i = 0; i < 220; i++) {
      this._stars.push({
        x: Math.random(),
        y: Math.random(),
        r: Math.random() < 0.8 ? 1 : 1.7,
        a: 0.22 + Math.random() * 0.65,
        twinkle: Math.random() * Math.PI * 2,
        tint: Math.random() < 0.16 ? '#9ee8ff' : Math.random() < 0.12 ? '#ffd9a8' : '#d8e8f5',
      });
    }

    // Current frame hit-test registry
    this.hitTargets = [];
    this._globeCenter = { x: 0, y: 0 };
    this._globeRadius = 240;
    this._flatBounds = { x: 0, y: 0, w: 600, h: 400 };
    this._worldSize = { w: 12, h: 12 };
  }

  resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = this.canvas.getBoundingClientRect();
    const w = Math.max(320, Math.floor(rect.width));
    const h = Math.max(240, Math.floor(rect.height));
    if (this.canvas.width !== Math.floor(w * dpr) || this.canvas.height !== Math.floor(h * dpr)) {
      this.canvas.width = Math.floor(w * dpr);
      this.canvas.height = Math.floor(h * dpr);
    }
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { w, h };
  }

  setViewMode(mode) {
    this.viewMode = mode === 'flat' ? 'flat' : 'globe';
  }

  gridToLonLat(gx, gy) {
    const w = Math.max(1, this._worldSize.w);
    const h = Math.max(1, this._worldSize.h);
    const u = (gx + 0.5) / w;
    const v = (gy + 0.5) / h;
    const lon = (u - 0.5) * Math.PI * 2;
    const lat = (0.5 - v) * (Math.PI * 0.78);
    return { lon, lat };
  }

  gridToUnitVec(gx, gy) {
    const { lon, lat } = this.gridToLonLat(gx, gy);
    const cosL = Math.cos(lat);
    return {
      x: cosL * Math.sin(lon),
      y: -Math.sin(lat),
      z: cosL * Math.cos(lon),
    };
  }

  unitVecToScreen(ux, uy, uz) {
    // Rotate by rotLon around Y, then rotLat around X
    const cosL = Math.cos(this.rotLon);
    const sinL = Math.sin(this.rotLon);
    const x1 = ux * cosL + uz * sinL;
    const z1 = -ux * sinL + uz * cosL;
    const y1 = uy;

    const cosP = Math.cos(this.rotLat);
    const sinP = Math.sin(this.rotLat);
    const x = x1;
    const y = y1 * cosP - z1 * sinP;
    const z = y1 * sinP + z1 * cosP;

    const R = this._globeRadius;
    return {
      sx: this._globeCenter.x + x * R,
      sy: this._globeCenter.y + y * R,
      z,
    };
  }

  diveTo(gx, gy, groundZoom = 6.5) {
    this.viewMode = 'flat';
    this.autoSpin = false;
    this.zoom = Math.max(3.2, Math.min(18.0, groundZoom));
    this.slewTo(gx, gy);
  }

  returnToOrbit() {
    this.viewMode = 'globe';
    this.zoom = 1.05;
    this.flatPanX = 0;
    this.flatPanY = 0;
  }

  slewTo(gx, gy) {
    if (this.viewMode === 'globe') {
      const { lon, lat } = this.gridToLonLat(gx, gy);
      this.targetLon = -lon;
      this.targetLat = Math.max(-1.05, Math.min(1.05, lat));
      this.autoSpin = false;
      this.velLon = 0;
      this.velLat = 0;
    } else {
      const w = Math.max(1, this._worldSize.w);
      const h = Math.max(1, this._worldSize.h);
      const nx = (gx + 0.5) / w - 0.5;
      const ny = (gy + 0.5) / h - 0.5;
      // Recompute base flat bounds at current zoom so slew centers pixel-exact even at 16x ground zoom!
      const rect = this.canvas.getBoundingClientRect();
      const cw = Math.max(320, rect.width);
      const ch = Math.max(240, rect.height);
      const availW = Math.max(260, cw - (cw > 900 ? 174 : 0));
      const availH = Math.max(220, ch - 132 - 50);
      const base = Math.min(availW, availH) * 0.88 * this.zoom;
      this.flatPanX = -nx * base;
      this.flatPanY = -ny * base;
    }
  }

  getAltitudeLabel() {
    if (this.viewMode === 'globe') {
      const km = Math.round(2800 / Math.max(0.7, this.zoom));
      return `${km.toLocaleString()} KM`;
    }
    const km = 520 / Math.max(1.0, Math.pow(this.zoom, 1.35));
    if (km >= 10) return `${Math.round(km)} KM`;
    if (km >= 1) return `${km.toFixed(1)} KM`;
    return `${Math.round(km * 1000)} M`;
  }

  bakePlanetTexture(snapshot) {
    const terrain = snapshot?.terrain;
    if (!terrain) return;
    const size = Math.max(4, Number(terrain.size || 20));
    const w = size;
    const h = size;
    const sites = terrain.sites || [];
    const stores = snapshot.stores || terrain.stores || [];
    // Compute a deterministic terrain fingerprint from size + first few site coordinates & types
    let fp = size * 131 + sites.length * 17 + stores.length * 37;
    for (let i = 0; i < Math.min(sites.length, 12); i++) {
      fp = (fp * 31 + sites[i].x * 7 + sites[i].y * 13) & 0x7fffffff;
    }
    const seed = Number(snapshot.seed || fp || 1701);
    const key = `${seed}:${w}x${h}:${sites.length}:${stores.length}`;
    if (this._texKey === key) return;
    this._texKey = key;
    this._worldSize = { w, h };

    // Build quick smooth numeric site grids so bilinear interpolation creates organic coastlines (zero boxy steps!)
    const biasGrid = new Float32Array(w * h);
    const moistGrid = new Float32Array(w * h);
    const deepGrid = new Float32Array(w * h);
    biasGrid.fill(0.04);
    moistGrid.fill(0.36);

    for (let i = 0; i < sites.length; i++) {
      const s = sites[i];
      if (s.x < 0 || s.x >= w || s.y < 0 || s.y >= h) continue;
      const gi = s.y * w + s.x;
      const what = String(s.what || '').toLowerCase();
      let lb = 0.08;
      let ms = 0.36;
      if (what === 'ore' || what === 'iron' || what === 'stone' || what === 'copper') {
        lb = 0.16; ms = 0.26;
      } else if (what === 'salt' || what === 'sand') {
        lb = 0.11; ms = 0.18;
      } else if (what === 'wood' || what === 'clay' || what === 'water') {
        lb = 0.07; ms = 0.60;
      }
      biasGrid[gi] = lb;
      moistGrid[gi] = ms;
      if ((s.deep || 0) > 0) deepGrid[gi] = Math.min(1.0, (s.deep || 0) / 180);
    }
    for (let i = 0; i < stores.length; i++) {
      const st = stores[i];
      if (st.x < 0 || st.x >= w || st.y < 0 || st.y >= h) continue;
      const gi = st.y * w + st.x;
      deepGrid[gi] = Math.max(deepGrid[gi], Math.min(1.0, (st.pct || 80) / 100));
      biasGrid[gi] += 0.06;
    }

    const sampleBilinear = (grid, u, vPlay) => {
      const fx = ((u % 1) + 1) % 1 * w - 0.5;
      const fy = Math.max(0, Math.min(1, vPlay)) * h - 0.5;
      const x0 = ((Math.floor(fx) % w) + w) % w;
      const x1 = (x0 + 1) % w;
      const y0 = Math.max(0, Math.min(h - 1, Math.floor(fy)));
      const y1 = Math.max(0, Math.min(h - 1, y0 + 1));
      const tx = fx - Math.floor(fx);
      const ty = Math.max(0, Math.min(1, fy - Math.floor(fy)));
      const sx = tx * tx * (3 - 2 * tx);
      const sy = ty * ty * (3 - 2 * ty);
      const v00 = grid[y0 * w + x0];
      const v10 = grid[y0 * w + x1];
      const v01 = grid[y1 * w + x0];
      const v11 = grid[y1 * w + x1];
      return (v00 + (v10 - v00) * sx) * (1 - sy) + (v01 + (v11 - v01) * sx) * sy;
    };

    const heightMap = new Float32Array(TEX_W * TEX_H);
    const moistureMap = new Float32Array(TEX_W * TEX_H);
    const deepMap = new Float32Array(TEX_W * TEX_H);

    // 1. Sample smoothly interpolated site geography + multi-octave noise into height/moisture/aquifer buffers
    for (let y = 0; y < TEX_H; y++) {
      const v = y / TEX_H;
      const polar = Math.abs(v - 0.5) * 2.0; // 0 equator -> 1 poles
      const vPlay = (v - 0.11) / 0.78;

      for (let x = 0; x < TEX_W; x++) {
        const u = x / TEX_W;
        const n = fbm(u, v, seed);
        const ridge = 1.0 - Math.abs(smoothNoise(u, v, 14, 7, seed + 173) * 2.0 - 1.0);

        const landBias = sampleBilinear(biasGrid, u, vPlay);
        const moist = sampleBilinear(moistGrid, u, vPlay);
        const deep = sampleBilinear(deepGrid, u, vPlay);

        // Polar ice/ocean belt outside playable latitude band
        const polarDrop = polar > 0.78 ? (polar - 0.78) * 1.45 : 0.0;
        const elev = n * 0.70 + ridge * 0.22 + landBias - polarDrop;
        const idx = y * TEX_W + x;
        heightMap[idx] = elev;
        moistureMap[idx] = Math.max(0, Math.min(1, moist + (smoothNoise(u, v, 10, 5, seed + 311) - 0.5) * 0.45));
        deepMap[idx] = deep;
      }
    }

    // 2. Shade pixels into 90s Mar Sara / Chiron palette with top-left hillshading + Bayer 4x4 dithering
    const img = this._texCtx.createImageData(TEX_W, TEX_H);
    const data = img.data;
    const seaLevel = 0.465;

    for (let y = 0; y < TEX_H; y++) {
      const yUp = Math.max(0, y - 1);
      const yDn = Math.min(TEX_H - 1, y + 1);
      const polar = Math.abs(y / TEX_H - 0.5) * 2.0;

      for (let x = 0; x < TEX_W; x++) {
        const idx = y * TEX_W + x;
        const xLt = (x - 1 + TEX_W) % TEX_W;
        const xRt = (x + 1) % TEX_W;
        const e = heightMap[idx];
        const m = moistureMap[idx];
        const dp = deepMap[idx];

        const dx = (heightMap[y * TEX_W + xRt] - heightMap[y * TEX_W + xLt]) * 9.5;
        const dy = (heightMap[yDn * TEX_W + x] - heightMap[yUp * TEX_W + x]) * 9.5;
        const hill = Math.max(0.62, Math.min(1.36, 1.0 - dx * 0.9 - dy * 0.85));

        const dither = (BAYER4[(y & 3) * 4 + (x & 3)] / 16 - 0.5) * 10;

        let r, g, b;
        let isWater = 0;
        if (e < seaLevel) {
          isWater = 1;
          const depth = Math.min(1, (seaLevel - e) / 0.24);
          if (depth < 0.14) {
            // Shallow coastal cyan shelf
            r = 22; g = 74; b = 88;
          } else {
            // Deep X-COM midnight sea
            r = 9 + (1 - depth) * 10;
            g = 26 + (1 - depth) * 26;
            b = 39 + (1 - depth) * 32;
          }
          // Subtle underwater bathymetry lines
          if (Math.abs(((e * 48) % 1)) < 0.06) {
            r += 5; g += 11; b += 14;
          }
        } else {
          const alt = (e - seaLevel) / 0.42;
          if (polar > 0.85 && alt > 0.08) {
            // Polar slate/frost cap
            r = 128; g = 148; b = 156;
          } else if (alt < 0.07) {
            // Coastal ochre sand / olive shoreline
            r = 104; g = 92; b = 62;
          } else if (alt < 0.34) {
            // Olive basin vs dry Terran Mar Sara rust plain
            r = 68 * m + 128 * (1 - m);
            g = 96 * m + 82 * (1 - m);
            b = 60 * m + 52 * (1 - m);
          } else if (alt < 0.68) {
            // Ochre sandstone mesas & badlands
            r = 154; g = 96; b = 56;
          } else if (alt < 0.92) {
            // Sunlit highland ridges
            r = 186; g = 128; b = 78;
          } else {
            // Basalt/rust mountain peaks
            r = 208; g = 158; b = 108;
          }
          r *= hill;
          g *= hill;
          b *= hill;

          // Glowing cyan Vespene aquifer fissure veins on deep-energy tiles
          if (dp > 0.15) {
            const vein = smoothNoise(x / TEX_W, y / TEX_H, 48, 24, seed + 509);
            if (vein > 0.66) {
              const glow = Math.min(1, (vein - 0.66) * 4.5) * dp;
              r = r * (1 - glow * 0.6) + 34 * glow;
              g = g * (1 - glow * 0.2) + 224 * glow;
              b = b * (1 - glow * 0.1) + 240 * glow;
            }
          }
        }

        // Subtle coastline dark ink outline (1990s tactical map crispness)
        const nearCoast = !isWater && (
          heightMap[y * TEX_W + xLt] < seaLevel
          || heightMap[y * TEX_W + xRt] < seaLevel
          || heightMap[yUp * TEX_W + x] < seaLevel
          || heightMap[yDn * TEX_W + x] < seaLevel
        );
        if (nearCoast) {
          r = r * 0.52 + 12;
          g = g * 0.52 + 28;
          b = b * 0.52 + 34;
        }

        // Quantize slightly + Bayer dither for authentic 1998 SVGA feel
        const R = Math.max(0, Math.min(255, Math.round(r + dither)));
        const G = Math.max(0, Math.min(255, Math.round(g + dither)));
        const B = Math.max(0, Math.min(255, Math.round(b + dither)));
        const o = idx * 4;
        data[o] = R;
        data[o + 1] = G;
        data[o + 2] = B;
        data[o + 3] = 255;
        // Little-endian ABGR packed for ultra-fast sphere blitter
        this._texU32[idx] = (255 << 24) | (B << 16) | (G << 8) | R;
        this._texIsWater[idx] = isWater;
      }
    }

    this._texCtx.putImageData(img, 0, 0);
    this._sphereDirty = true;
  }

  _updateSphereBuffer() {
    if (
      !this._sphereDirty
      && Math.abs(this._lastSphereLon - this.rotLon) < 0.0004
      && Math.abs(this._lastSphereLat - this.rotLat) < 0.0004
    ) {
      return;
    }
    this._lastSphereLon = this.rotLon;
    this._lastSphereLat = this.rotLat;
    this._sphereDirty = false;

    const out = this._sphereU32;
    const tex = this._texU32;
    const isWater = this._texIsWater;
    const cosLat = Math.cos(-this.rotLat);
    const sinLat = Math.sin(-this.rotLat);
    const rotLon = this.rotLon;
    const invTwoPi = 1 / (Math.PI * 2);
    const invPi = 1 / Math.PI;
    const lut = SPHERE_LUT;
    const len = lut.length;

    for (let i = 0; i < len; i += 7) {
      const idx = lut[i] | 0;
      const nx = lut[i + 1];
      const ny = lut[i + 2];
      const nz = lut[i + 3];
      const shade = lut[i + 4];
      const spec = lut[i + 5];
      const fresnel = lut[i + 6];

      // Inverse camera pitch around X axis so planet tilts smoothly
      const ry = ny * cosLat - nz * sinLat;
      const rz = ny * sinLat + nz * cosLat;
      const rx = nx;

      // Spherical UV lookup
      let u = (Math.atan2(rx, rz) - rotLon) * invTwoPi + 0.5;
      u = u - Math.floor(u);
      const lat = Math.asin(Math.max(-1, Math.min(1, -ry)));
      const v = 0.5 - lat * invPi;

      const tx = (u * TEX_W) & (TEX_W - 1);
      const ty = Math.max(0, Math.min(TEX_H - 1, (v * TEX_H) | 0));
      const tIdx = ty * TEX_W + tx;
      const col = tex[tIdx];

      let r = (col & 255) * shade;
      let g = ((col >>> 8) & 255) * shade;
      let b = ((col >>> 16) & 255) * shade;

      if (isWater[tIdx] && spec > 0.005) {
        const sp = spec * 175;
        r += sp * 0.55;
        g += sp * 0.85;
        b += sp;
      }

      // Atmospheric Fresnel cyan rim on sphere limb
      if (fresnel > 0.02) {
        const f = fresnel * 0.72;
        r = r * (1 - f) + 52 * f;
        g = g * (1 - f) + 216 * f;
        b = b * (1 - f) + 245 * f;
      }

      const R = r > 255 ? 255 : (r < 0 ? 0 : r | 0);
      const G = g > 255 ? 255 : (g < 0 ? 0 : g | 0);
      const B = b > 255 ? 255 : (b < 0 ? 0 : b | 0);
      out[idx] = (255 << 24) | (B << 16) | (G << 8) | R;
    }

    this._sphereCtx.putImageData(this._sphereImg, 0, 0);
  }

  projectGrid(gx, gy) {
    if (this.viewMode === 'flat') {
      const b = this._flatBounds;
      const w = Math.max(1, this._worldSize.w);
      const h = Math.max(1, this._worldSize.h);
      const sx = b.x + ((gx + 0.5) / w) * b.w;
      const sy = b.y + ((gy + 0.5) / h) * b.h;
      // Scale sprites dramatically as user zooms down to true StarCraft ground level (up to 2.8x = 135px HD buildings!)
      const tilePx = b.w / w;
      const scale = Math.max(0.65, Math.min(2.85, Math.pow(tilePx / 18, 0.55) * 1.15));
      const pad = 160;
      const visible = sx >= -pad && sx <= (this._viewW + pad) && sy >= -pad && sy <= (this._viewH + pad);
      return { sx, sy, visible, z: 1, scale };
    }

    const { lon, lat } = this.gridToLonLat(gx, gy);
    const l = lon + this.rotLon;
    const cosL = Math.cos(lat);
    const x0 = cosL * Math.sin(l);
    const y0 = -Math.sin(lat);
    const z0 = cosL * Math.cos(l);

    const cosP = Math.cos(this.rotLat);
    const sinP = Math.sin(this.rotLat);
    const x = x0;
    const y = y0 * cosP - z0 * sinP;
    const z = y0 * sinP + z0 * cosP;

    const R = this._globeRadius;
    const sx = this._globeCenter.x + x * R;
    const sy = this._globeCenter.y + y * R;
    const visible = z > -0.02;
    // Scale planetary orbital LOD cleanly: vast 200x200 planets keep sprites sleek & continental at 1x orbit!
    const worldScaleFactor = this._worldSize.w >= 160 ? 0.72 : this._worldSize.w >= 64 ? 0.86 : 1.0;
    const depthScale = (0.56 + Math.max(0, z) * 0.52) * Math.min(1.85, Math.max(0.68, this.zoom)) * worldScaleFactor;
    return { sx, sy, visible, z, scale: depthScale };
  }

  screenToGrid(mx, my) {
    const w = Math.max(1, this._worldSize.w);
    const h = Math.max(1, this._worldSize.h);
    if (this.viewMode === 'flat') {
      const b = this._flatBounds;
      if (mx < b.x || mx > b.x + b.w || my < b.y || my > b.y + b.h) return null;
      const gx = Math.max(0, Math.min(w - 1, Math.floor(((mx - b.x) / b.w) * w)));
      const gy = Math.max(0, Math.min(h - 1, Math.floor(((my - b.y) / b.h) * h)));
      return { x: gx, y: gy };
    }

    const R = this._globeRadius;
    const nx = (mx - this._globeCenter.x) / R;
    const ny = (my - this._globeCenter.y) / R;
    const d2 = nx * nx + ny * ny;
    if (d2 >= 1.0) return null;
    const nz = Math.sqrt(1.0 - d2);

    const cosP = Math.cos(-this.rotLat);
    const sinP = Math.sin(-this.rotLat);
    const ry = ny * cosP - nz * sinP;
    const rz = ny * sinP + nz * cosP;
    const rx = nx;

    let lon = Math.atan2(rx, rz) - this.rotLon;
    while (lon > Math.PI) lon -= Math.PI * 2;
    while (lon < -Math.PI) lon += Math.PI * 2;
    const lat = Math.asin(Math.max(-1, Math.min(1, -ry)));

    const u = lon / (Math.PI * 2) + 0.5;
    const v = 0.5 - lat / (Math.PI * 0.78);
    const gx = Math.max(0, Math.min(w - 1, Math.floor(u * w)));
    const gy = Math.max(0, Math.min(h - 1, Math.floor(v * h)));
    return { x: gx, y: gy };
  }

  hitTest(mx, my) {
    // Check in reverse draw order (front-most first)
    for (let i = this.hitTargets.length - 1; i >= 0; i--) {
      const t = this.hitTargets[i];
      const dx = mx - t.sx;
      const dy = my - t.sy;
      if (dx * dx + dy * dy <= t.r * t.r) return t;
    }
    const tile = this.screenToGrid(mx, my);
    return tile ? { type: 'site', x: tile.x, y: tile.y } : null;
  }

  stepCamera(dt, isDragging) {
    const step = Math.min(dt, 0.05);
    if (this.viewMode === 'globe' && !isDragging) {
      if (this.targetLon !== null && this.targetLat !== null) {
        let dLon = this.targetLon - this.rotLon;
        while (dLon > Math.PI) dLon -= Math.PI * 2;
        while (dLon < -Math.PI) dLon += Math.PI * 2;
        const dLat = this.targetLat - this.rotLat;
        const ease = 1 - Math.exp(-step * 7.5);
        this.rotLon += dLon * ease;
        this.rotLat += dLat * ease;
        if (Math.abs(dLon) < 0.004 && Math.abs(dLat) < 0.004) {
          this.targetLon = null;
          this.targetLat = null;
        }
      } else {
        if (Math.abs(this.velLon) > 0.0001 || Math.abs(this.velLat) > 0.0001) {
          this.rotLon += this.velLon * step;
          this.rotLat = Math.max(-1.12, Math.min(1.12, this.rotLat + this.velLat * step));
          const damp = Math.exp(-step * 5.2);
          this.velLon *= damp;
          this.velLat *= damp;
        } else if (this.autoSpin) {
          this.rotLon += step * 0.075;
        }
      }
    }
  }

  render(snapshot, selection, nowSec) {
    const { w, h } = this.resize();
    this._viewW = w;
    this._viewH = h;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const ctx = this.ctx;
    this.hitTargets.length = 0;

    if (snapshot?.terrain) {
      const sz = Math.max(4, Number(snapshot.terrain.size || 64));
      this._worldSize = { w: sz, h: sz };
      if (!this.useGL) this.bakePlanetTexture(snapshot);
    }

    // Reserve clean visual center factoring in X-COM right rail (174px) & StarCraft bottom bridge (132px)
    const rightRail = w > 900 ? 174 : 0;
    const bottomDock = 132;
    const topStrip = 42;
    const availW = Math.max(260, w - rightRail);
    const availH = Math.max(220, h - bottomDock - topStrip - 8);
    const cx = availW * 0.5;
    const cy = topStrip + availH * 0.5 + 4;

    const baseR = Math.min(availW, availH) * 0.455;
    this._globeCenter = { x: cx, y: cy };
    this._globeRadius = Math.max(120, baseR * this.zoom);

    const aspect = Math.max(0.8, Math.min(1.6, this._worldSize.w / Math.max(1, this._worldSize.h)));
    let fw = availW * 0.88 * this.zoom;
    let fh = fw / aspect;
    if (fh > availH * 0.88 * this.zoom) {
      fh = availH * 0.88 * this.zoom;
      fw = fh * aspect;
    }
    this._flatBounds = {
      x: cx - fw * 0.5 + this.flatPanX,
      y: cy - fh * 0.5 + this.flatPanY,
      w: fw,
      h: fh,
    };

    if (this.useGL && this.glPlanet) {
      ctx.clearRect(0, 0, w, h);
      this.glPlanet.updateOverlay(snapshot, this._worldSize.w, this.layers.aquifers);
      this.glPlanet.render({
        width: w,
        height: h,
        dpr,
        center: this._globeCenter,
        radius: this._globeRadius,
        rotLon: this.rotLon,
        rotLat: this.rotLat,
        nowSec,
        seed: snapshot?.seed || 1701,
        viewMode: this.viewMode,
        flatBounds: this._flatBounds,
        layers: this.layers,
        worldSize: this._worldSize.w,
        zoom: this.zoom,
      });
      if (this.viewMode === 'globe') {
        this._drawOrbitalBezel(ctx);
      } else {
        const b = this._flatBounds;
        ctx.strokeStyle = 'rgba(104, 232, 255, 0.55)';
        ctx.lineWidth = 1.5;
        ctx.strokeRect(b.x, b.y, b.w, b.h);
      }
    } else {
      // Canvas2D fallback backdrop + surface
      ctx.fillStyle = '#03080d';
      ctx.fillRect(0, 0, w, h);
      const bgGrad = ctx.createRadialGradient(w * 0.44, h * 0.46, 40, w * 0.44, h * 0.46, Math.max(w, h) * 0.72);
      bgGrad.addColorStop(0, '#0a1c26');
      bgGrad.addColorStop(0.55, '#050d14');
      bgGrad.addColorStop(1, '#020508');
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < this._stars.length; i++) {
        const s = this._stars[i];
        const tw = 0.65 + 0.35 * Math.sin(nowSec * 1.4 + s.twinkle);
        ctx.globalAlpha = s.a * tw;
        ctx.fillStyle = s.tint;
        ctx.fillRect(s.x * w, s.y * h, s.r, s.r);
      }
      ctx.globalAlpha = 1;
      if (this.viewMode === 'globe') this._drawGlobeSurface(ctx, nowSec);
      else this._drawFlatSurface(ctx);
    }

    if (!snapshot) return;

    const proj = (gx, gy) => this.projectGrid(gx, gy);

    // 2. True 3D Spherical Geodesic Trade & Comms Orbital Arcs
    if (this.layers.arcs && snapshot.arcs && snapshot.arcs.length) {
      drawTradeArcs(
        ctx,
        snapshot.arcs,
        proj,
        this.viewMode === 'globe',
        this._globeCenter,
        this._globeRadius,
        nowSec,
        this.viewMode === 'globe' ? {
          gridToUnitVec: (x, y) => this.gridToUnitVec(x, y),
          unitVecToScreen: (x, y, z) => this.unitVecToScreen(x, y, z),
        } : null,
      );
    }

    // 3. Collect and depth-sort all world entities (resources, aquifers, machines, people)
    const drawList = [];
    const people = snapshot.people || [];
    const machines = snapshot.machines || [];
    const sites = snapshot.terrain?.sites || [];
    const stores = snapshot.stores || snapshot.terrain?.stores || [];
    const denseMode = people.length > 85;

    // Resource crystals & deep aquifer vents on unoccupied tiles
    if (this.layers.resources) {
      const occupied = new Set();
      for (const m of machines) occupied.add(`${m.x},${m.y}`);
      const storeCoords = new Set();
      if (this.layers.aquifers) {
        for (let i = 0; i < stores.length; i++) {
          const st = stores[i];
          storeCoords.add(`${st.x},${st.y}`);
          if (occupied.has(`${st.x},${st.y}`)) continue;
          const pt = proj(st.x, st.y);
          if (!pt.visible) continue;
          drawList.push({
            sortZ: pt.z - 0.025,
            sortY: pt.sy,
            kind: 'resource',
            resKind: 'deep',
            store: st,
            pt,
          });
        }
      }
      for (let i = 0; i < sites.length; i++) {
        const s = sites[i];
        if ((s.left || 0) <= 0.1) continue;
        const key = `${s.x},${s.y}`;
        if (occupied.has(key) || storeCoords.has(key)) continue;
        const what = String(s.what || '').toLowerCase();
        let resKind = 'mineral';
        if (what.includes('copper') || what.includes('clay') || what.includes('iron')) resKind = 'copper';
        else if (what.includes('salt') || what.includes('quartz')) resKind = 'salt';
        else if ((s.deep || 0) > 20 && this.layers.aquifers) resKind = 'deep';
        const pt = proj(s.x, s.y);
        if (!pt.visible) continue;
        drawList.push({
          sortZ: pt.z - 0.03,
          sortY: pt.sy,
          kind: 'resource',
          resKind,
          site: s,
          pt,
        });
      }
    }

    // Buildings / Machines
    for (let i = 0; i < machines.length; i++) {
      const m = machines[i];
      const pt = proj(m.x, m.y);
      if (!pt.visible) continue;
      drawList.push({
        sortZ: pt.z + 0.01,
        sortY: pt.sy,
        kind: 'machine',
        machine: m,
        pt,
      });
    }

    // Units / People (fan neatly around tile center, and step slightly forward if standing on a building pad!)
    const machineCoords = new Set(machines.map((m) => `${m.x},${m.y}`));
    const tileCounts = new Map();
    for (let i = 0; i < people.length; i++) {
      const b = people[i];
      if (!b.alive) continue;
      const key = `${b.x},${b.y}`;
      const idxOnTile = tileCounts.get(key) || 0;
      tileCounts.set(key, idxOnTile + 1);
      const onBuilding = machineCoords.has(key);
      const ang = onBuilding ? (0.85 + idxOnTile * 1.15) : (idxOnTile * 2.39996);
      const rad = onBuilding
        ? Math.min(0.62, 0.36 + idxOnTile * 0.10)
        : (idxOnTile === 0 ? 0 : Math.min(0.36, 0.14 + idxOnTile * 0.055));
      const gx = b.x + Math.cos(ang) * rad;
      const gy = b.y + Math.sin(ang) * rad;
      const pt = proj(gx, gy);
      if (!pt.visible) continue;
      drawList.push({
        sortZ: pt.z + 0.025,
        sortY: pt.sy,
        kind: 'being',
        being: b,
        pt,
      });
    }

    // Sort back-to-front (in globe mode by z, in flat mode by screen y)
    if (this.viewMode === 'globe') {
      drawList.sort((a, b) => a.sortZ - b.sortZ);
    } else {
      drawList.sort((a, b) => a.sortY - b.sortY);
    }

    // 4. Draw depth-sorted sprites & collect deferred de-cluttered labels
    this._labelQueue = [];
    for (let i = 0; i < drawList.length; i++) {
      const item = drawList[i];
      if (item.kind === 'resource') {
        this._drawResource(ctx, item, denseMode);
      } else if (item.kind === 'machine') {
        this._drawMachine(ctx, item, selection, nowSec);
      } else if (item.kind === 'being') {
        this._drawBeing(ctx, item, selection, denseMode, nowSec);
      }
    }
    this._flushLabels(ctx);

    // 5. VFX overlays: move destination pings, steam/sparks, floating callouts
    this.fx.drawMovePings(ctx, proj);
    this.fx.drawParticles(ctx, proj);
    this.fx.drawCallouts(ctx, proj);

    // 6. Selected tile highlight if user clicked bare terrain
    if (selection && selection.type === 'site') {
      const pt = proj(selection.x, selection.y);
      if (pt.visible) {
        drawTargetLock(ctx, pt.sx, pt.sy, 16 * pt.scale, '#5ceeff', nowSec);
      }
    }
  }

  _drawOrbitalBezel(ctx) {
    const { x: cx, y: cy } = this._globeCenter;
    const R = this._globeRadius;
    ctx.save();
    // Subtle X-COM orbital degree reticle ticks around inscribed sphere
    ctx.strokeStyle = 'rgba(104, 224, 248, 0.24)';
    ctx.lineWidth = 1;
    for (let i = 0; i < 72; i++) {
      const a = (i / 72) * Math.PI * 2;
      const major = i % 6 === 0;
      const len = major ? 9 : 4;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a) * (R + 5), cy + Math.sin(a) * (R + 5));
      ctx.lineTo(cx + Math.cos(a) * (R + 5 + len), cy + Math.sin(a) * (R + 5 + len));
      ctx.stroke();
    }
    ctx.restore();
  }

  _drawGlobeSurface(ctx, nowSec) {
    const { x: cx, y: cy } = this._globeCenter;
    const R = this._globeRadius;

    // Outer atmospheric X-COM halo
    const halo = ctx.createRadialGradient(cx, cy, R * 0.92, cx, cy, R * 1.16);
    halo.addColorStop(0, 'rgba(66, 226, 255, 0.34)');
    halo.addColorStop(0.42, 'rgba(34, 152, 206, 0.14)');
    halo.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(cx, cy, R * 1.16, 0, Math.PI * 2);
    ctx.fill();

    // Update & blit the crisp 3D pixel-shaded sphere buffer
    this._updateSphereBuffer();
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, R, 0, Math.PI * 2);
    ctx.clip();
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(this._sphereCanvas, cx - R, cy - R, R * 2, R * 2);

    // X-COM Geoscape lat/lon wireframe graticule
    if (this.layers.grid) {
      ctx.strokeStyle = 'rgba(84, 232, 255, 0.14)';
      ctx.lineWidth = 1;
      for (let latDeg = -60; latDeg <= 60; latDeg += 30) {
        const lat = (latDeg * Math.PI) / 180;
        ctx.beginPath();
        let started = false;
        for (let step = 0; step <= 64; step++) {
          const lon = (step / 64) * Math.PI * 2;
          const x0 = Math.cos(lat) * Math.sin(lon + this.rotLon);
          const y0 = -Math.sin(lat);
          const z0 = Math.cos(lat) * Math.cos(lon + this.rotLon);
          const cosP = Math.cos(this.rotLat);
          const sinP = Math.sin(this.rotLat);
          const y = y0 * cosP - z0 * sinP;
          const z = y0 * sinP + z0 * cosP;
          if (z > 0) {
            const sx = cx + x0 * R;
            const sy = cy + y * R;
            if (!started) { ctx.moveTo(sx, sy); started = true; } else ctx.lineTo(sx, sy);
          } else {
            started = false;
          }
        }
        ctx.stroke();
      }
      for (let lonDeg = 0; lonDeg < 360; lonDeg += 30) {
        const lon = (lonDeg * Math.PI) / 180;
        ctx.beginPath();
        let started = false;
        for (let step = -18; step <= 18; step++) {
          const lat = (step / 18) * (Math.PI * 0.48);
          const x0 = Math.cos(lat) * Math.sin(lon + this.rotLon);
          const y0 = -Math.sin(lat);
          const z0 = Math.cos(lat) * Math.cos(lon + this.rotLon);
          const cosP = Math.cos(this.rotLat);
          const sinP = Math.sin(this.rotLat);
          const y = y0 * cosP - z0 * sinP;
          const z = y0 * sinP + z0 * cosP;
          if (z > 0) {
            const sx = cx + x0 * R;
            const sy = cy + y * R;
            if (!started) { ctx.moveTo(sx, sy); started = true; } else ctx.lineTo(sx, sy);
          } else {
            started = false;
          }
        }
        ctx.stroke();
      }
    }

    // Subtle sweeping orbital radar scanline across globe
    const scanY = cy - R + (((nowSec * 0.12) % 1) * R * 2);
    const scanGrad = ctx.createLinearGradient(0, scanY - 14, 0, scanY + 2);
    scanGrad.addColorStop(0, 'rgba(72, 240, 255, 0)');
    scanGrad.addColorStop(1, 'rgba(72, 240, 255, 0.08)');
    ctx.fillStyle = scanGrad;
    ctx.fillRect(cx - R, scanY - 14, R * 2, 16);
    ctx.restore();

    // Outer tactical inscribed ring bezel
    ctx.strokeStyle = 'rgba(104, 232, 255, 0.48)';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(cx, cy, R, 0, Math.PI * 2);
    ctx.stroke();

    // Subtle degree ticks outside the inscribed sphere (X-COM instrument ring)
    ctx.save();
    ctx.strokeStyle = 'rgba(92, 200, 224, 0.25)';
    ctx.lineWidth = 1;
    for (let i = 0; i < 36; i++) {
      const a = (i / 36) * Math.PI * 2;
      const len = i % 3 === 0 ? 8 : 4;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a) * (R + 4), cy + Math.sin(a) * (R + 4));
      ctx.lineTo(cx + Math.cos(a) * (R + 4 + len), cy + Math.sin(a) * (R + 4 + len));
      ctx.stroke();
    }
    ctx.restore();
  }

  _drawFlatSurface(ctx) {
    const b = this._flatBounds;
    ctx.save();
    // Recessed tactical viewport frame
    ctx.fillStyle = '#07141b';
    ctx.fillRect(b.x - 4, b.y - 4, b.w + 8, b.h + 8);
    ctx.drawImage(this._texCanvas, 0, TEX_H * 0.11, TEX_W, TEX_H * 0.78, b.x, b.y, b.w, b.h);

    if (this.layers.grid) {
      const w = Math.max(1, this._worldSize.w);
      const h = Math.max(1, this._worldSize.h);
      ctx.strokeStyle = 'rgba(84, 232, 255, 0.16)';
      ctx.lineWidth = 1;
      for (let x = 0; x <= w; x++) {
        const px = b.x + (x / w) * b.w;
        ctx.beginPath(); ctx.moveTo(px, b.y); ctx.lineTo(px, b.y + b.h); ctx.stroke();
      }
      for (let y = 0; y <= h; y++) {
        const py = b.y + (y / h) * b.h;
        ctx.beginPath(); ctx.moveTo(b.x, py); ctx.lineTo(b.x + b.w, py); ctx.stroke();
      }
    }

    ctx.strokeStyle = 'rgba(104, 232, 255, 0.55)';
    ctx.lineWidth = 1.6;
    ctx.strokeRect(b.x, b.y, b.w, b.h);
    ctx.restore();
  }

  _drawResource(ctx, item, denseMode) {
    const { pt, resKind } = item;
    const sz = (denseMode ? 22 : 28) * pt.scale;
    const img = this.sprites.getResource(resKind);
    ctx.save();
    // Grounded directional shadow beneath mineral cluster
    ctx.fillStyle = 'rgba(2, 6, 10, 0.50)';
    ctx.beginPath();
    ctx.ellipse(pt.sx + 3 * pt.scale, pt.sy + 2.5 * pt.scale, sz * 0.42, sz * 0.17, 0.15, 0, Math.PI * 2);
    ctx.fill();
    if (img) {
      ctx.globalAlpha = 0.96;
      ctx.drawImage(img, pt.sx - sz * 0.5, pt.sy - sz * 0.78, sz, sz);
    } else {
      ctx.fillStyle = resKind === 'deep' ? '#38f2c8' : resKind === 'copper' ? '#f09446' : '#52c8ff';
      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy, 3.5 * pt.scale, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  _drawMachine(ctx, item, selection, nowSec) {
    const { machine: m, pt } = item;
    const isSel = selection && selection.type === 'machine' && Number(selection.id) === Number(m.id);
    const sz = 54 * pt.scale;
    const running = (m.strength || 0) >= 0.4 || (m.deep_energy || 0) > 0 || (m.energy || 0) > 0;

    // Volumetric ground light pool + grounded StarCraft construction apron & directional raking cast shadow!
    ctx.save();
    if (this.viewMode === 'flat' && sz >= 52) {
      // Subtle grounded dirt disturbance & concrete foundation skirt at StarCraft ground scale
      const padGrad = ctx.createRadialGradient(pt.sx, pt.sy + 2, sz * 0.25, pt.sx, pt.sy + 2, sz * 0.62);
      padGrad.addColorStop(0, 'rgba(18, 22, 26, 0.52)');
      padGrad.addColorStop(0.68, 'rgba(32, 26, 20, 0.28)');
      padGrad.addColorStop(1, 'rgba(0, 0, 0, 0)');
      ctx.fillStyle = padGrad;
      ctx.beginPath();
      ctx.ellipse(pt.sx, pt.sy + 2, sz * 0.62, sz * 0.30, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    if (running) {
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const pulse = 0.8 + 0.2 * Math.sin(nowSec * 3.6 + m.id);
      const glowR = sz * (m.kind === 'deep' ? 0.84 : 0.68);
      const lg = ctx.createRadialGradient(pt.sx, pt.sy, 0, pt.sx, pt.sy, glowR);
      if (m.kind === 'deep') {
        lg.addColorStop(0, `rgba(48, 240, 255, ${(0.34 * pulse).toFixed(3)})`);
        lg.addColorStop(1, 'rgba(0, 0, 0, 0)');
      } else if (m.kind === 'fire') {
        lg.addColorStop(0, `rgba(255, 138, 42, ${(0.38 * pulse).toFixed(3)})`);
        lg.addColorStop(1, 'rgba(0, 0, 0, 0)');
      } else if (m.kind === 'mind') {
        const swAng = nowSec * 1.6 + m.id;
        ctx.fillStyle = 'rgba(72, 236, 255, 0.14)';
        ctx.beginPath();
        ctx.moveTo(pt.sx, pt.sy - sz * 0.35);
        ctx.arc(pt.sx, pt.sy - sz * 0.35, sz * 0.98, swAng, swAng + 0.72);
        ctx.closePath();
        ctx.fill();
        lg.addColorStop(0, 'rgba(72, 236, 255, 0.22)');
        lg.addColorStop(1, 'rgba(0, 0, 0, 0)');
      } else {
        lg.addColorStop(0, 'rgba(130, 224, 255, 0.16)');
        lg.addColorStop(1, 'rgba(0, 0, 0, 0)');
      }
      ctx.fillStyle = lg;
      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy, glowR, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Directional 45-deg raking cast shadow (lower-right, matching upper-left key sun) + tight AO contact shadow
    ctx.fillStyle = 'rgba(2, 5, 9, 0.44)';
    ctx.beginPath();
    ctx.ellipse(pt.sx + sz * 0.16, pt.sy + sz * 0.08, sz * 0.46, sz * 0.21, 0.18, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = 'rgba(0, 0, 0, 0.68)';
    ctx.beginPath();
    ctx.ellipse(pt.sx + 2 * pt.scale, pt.sy + 2.5 * pt.scale, sz * 0.38, sz * 0.17, 0, 0, Math.PI * 2);
    ctx.fill();

    // StarCraft green/amber operational ring beneath structure
    ctx.strokeStyle = isSel ? '#6eff9a' : running ? 'rgba(92, 240, 255, 0.55)' : 'rgba(255, 196, 76, 0.65)';
    ctx.lineWidth = isSel ? 2.1 : 1.25;
    ctx.beginPath();
    ctx.ellipse(pt.sx, pt.sy + 1 * pt.scale, sz * 0.42, sz * 0.19, 0, 0, Math.PI * 2);
    ctx.stroke();

    const img = this.sprites.getBuilding(m.kind);
    if (img) {
      if (!running) ctx.globalAlpha = 0.84;
      ctx.drawImage(img, pt.sx - sz * 0.5, pt.sy - sz * 0.82, sz, sz);
      ctx.globalAlpha = 1;
    } else {
      ctx.fillStyle = '#a8b8c2';
      ctx.fillRect(pt.sx - sz * 0.25, pt.sy - sz * 0.5, sz * 0.5, sz * 0.5);
    }

    // Strength / integrity bar above structure
    if (isSel || (m.strength || 0) > 0) {
      const pct = Math.max(0.08, Math.min(1, (m.strength || 0) / 3.0));
      const bw = 28 * pt.scale;
      const bx = pt.sx - bw * 0.5;
      const by = pt.sy - sz * 0.88;
      ctx.fillStyle = '#071016';
      ctx.fillRect(bx - 1, by - 1, bw + 2, 5);
      ctx.fillStyle = m.kind === 'deep' ? '#4ef2ff' : running ? '#5bf58c' : '#ffbe44';
      ctx.fillRect(bx, by, bw * pct, 3);
    }

    // Queue compact building badge for collision-free rendering
    if (this.layers.labels && (isSel || this.zoom >= 1.0 || m.kind === 'deep')) {
      this._labelQueue.push({
        priority: isSel ? 100 : m.kind === 'deep' ? 80 : 60,
        text: `${(m.kind || 'BLDG').toUpperCase()} #${m.id}`,
        x: pt.sx,
        y: pt.sy + 14 * pt.scale,
        color: running ? '#9ef3ff' : '#ffd26a',
        bg: true,
        bold: true,
      });
    }

    if (isSel) {
      drawTargetLock(ctx, pt.sx, pt.sy - sz * 0.34, sz * 0.54, '#6eff9a', nowSec);
    }
    ctx.restore();

    this.hitTargets.push({
      type: 'machine',
      id: m.id,
      sx: pt.sx,
      sy: pt.sy - sz * 0.32,
      r: Math.max(16, sz * 0.48),
    });
  }

  _drawBeing(ctx, item, selection, denseMode, nowSec) {
    const { being: b, pt } = item;
    const asleep = !b.awake;
    const isSel = selection && selection.type === 'agent' && selection.id === b.name;
    const isHuman = Boolean(b.possessed);
    const skin = getFactionSkin(b.model);
    const baseSize = this.viewMode === 'flat' ? 24 : (denseMode ? 22 : 30);
    const sz = (isSel || isHuman ? baseSize * 1.14 : baseSize) * pt.scale;

    ctx.save();
    // Grounded directional cast shadow + tight AO contact shadow under Exo-Suit boots
    ctx.fillStyle = 'rgba(2, 5, 9, 0.42)';
    ctx.beginPath();
    ctx.ellipse(pt.sx + sz * 0.14, pt.sy + sz * 0.06, sz * 0.36, sz * 0.15, 0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = 'rgba(0, 0, 0, 0.68)';
    ctx.beginPath();
    ctx.ellipse(pt.sx + 1.5 * pt.scale, pt.sy + 2.5 * pt.scale, sz * 0.28, sz * 0.12, 0, 0, Math.PI * 2);
    ctx.fill();

    // StarCraft faction / selection ellipse under feet
    if (isSel || isHuman || asleep) {
      ctx.strokeStyle = isSel ? '#4ef57b' : isHuman ? '#ffd95e' : '#ff9f43';
      ctx.lineWidth = isSel ? 2 : 1.4;
      ctx.beginPath();
      ctx.ellipse(pt.sx, pt.sy + 1 * pt.scale, sz * 0.38, sz * 0.17, 0, 0, Math.PI * 2);
      ctx.stroke();
    } else if (!denseMode) {
      ctx.strokeStyle = skin.color;
      ctx.globalAlpha = 0.55;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.ellipse(pt.sx, pt.sy + 1 * pt.scale, sz * 0.3, sz * 0.13, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.globalAlpha = 1;
    }

    // Real pre-rendered StarCraft Exo-Suit (or Cryo-Stasis Pod if asleep!)
    const img = this.sprites.getUnit(b.model, asleep);
    if (img) {
      ctx.drawImage(img, pt.sx - sz * 0.5, pt.sy - sz * 0.85, sz, sz);
    } else {
      ctx.fillStyle = skin.color;
      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy - sz * 0.3, sz * 0.25, 0, Math.PI * 2);
      ctx.fill();
    }

    // Overhead mini energy bar (always shown if selected, human, low energy, or non-dense)
    const ePct = Math.max(0, Math.min(1, (b.energy || 0) / 50));
    if (isSel || isHuman || !denseMode || ePct < 0.32 || this.zoom >= 1.35) {
      const bw = Math.max(16, sz * 0.62);
      const bx = pt.sx - bw * 0.5;
      const by = pt.sy - sz * 0.94;
      ctx.fillStyle = '#050b0f';
      ctx.fillRect(bx - 1, by - 1, bw + 2, 4.5);
      ctx.fillStyle = ePct > 0.5 ? '#4ef57b' : ePct > 0.25 ? '#ffca44' : '#ff4d4d';
      ctx.fillRect(bx, by, bw * ePct, 2.5);
    }

    // Queue crisp nameplate for collision-free rendering (kept clean in 200-agent mode!)
    const showName = this.layers.labels && (
      isSel || isHuman || asleep || (!denseMode && this.zoom >= 1.0) || this.zoom >= 1.6
    );
    if (showName) {
      const label = isHuman ? `★ ${b.name}` : asleep ? `⚠ ${b.name}` : b.name;
      this._labelQueue.push({
        priority: isSel ? 110 : isHuman ? 95 : asleep ? 45 : 30,
        text: label,
        x: pt.sx,
        y: pt.sy + 12 * pt.scale,
        color: isHuman ? '#ffe066' : asleep ? '#ffb347' : '#e6f6ff',
        bg: isSel || isHuman,
        bold: isSel || isHuman,
      });
    }

    if (isSel) {
      drawTargetLock(ctx, pt.sx, pt.sy - sz * 0.38, sz * 0.54, '#4ef57b', nowSec);
    }
    ctx.restore();

    this.hitTargets.push({
      type: 'agent',
      id: b.name,
      sx: pt.sx,
      sy: pt.sy - sz * 0.38,
      r: Math.max(13, sz * 0.44),
    });
  }

  _flushLabels(ctx) {
    const q = this._labelQueue;
    if (!q || !q.length) return;
    q.sort((a, b) => b.priority - a.priority);
    const placed = [];
    ctx.save();
    ctx.textAlign = 'center';
    for (let i = 0; i < q.length; i++) {
      const l = q[i];
      ctx.font = `${l.bold ? 'bold ' : ''}9px "JetBrains Mono", Menlo, monospace`;
      const tw = ctx.measureText(l.text).width + 8;
      const box = { x0: l.x - tw * 0.5, x1: l.x + tw * 0.5, y0: l.y - 9, y1: l.y + 3 };
      let hit = false;
      for (let j = 0; j < placed.length; j++) {
        const p = placed[j];
        if (box.x0 < p.x1 && box.x1 > p.x0 && box.y0 < p.y1 && box.y1 > p.y0) {
          hit = true;
          break;
        }
      }
      if (hit && l.priority < 95) continue;
      placed.push(box);
      if (l.bg) {
        ctx.fillStyle = 'rgba(4, 10, 14, 0.86)';
        ctx.fillRect(box.x0, box.y0, tw, 12);
      } else {
        ctx.fillStyle = '#03080d';
        ctx.fillText(l.text, l.x + 1, l.y + 1);
      }
      ctx.fillStyle = l.color;
      ctx.fillText(l.text, l.x, l.y);
    }
    ctx.restore();
  }
}
