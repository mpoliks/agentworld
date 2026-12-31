// WORLD LAB · StarCraft II Real-Time 3D PBR Battlefield Engine (Three.js)
// Sculpted 3D heightmapped terrain with terraced mesas & canyons, reflective water,
// 2048x2048 PCFSoftShadowMap sun shadows, animated 3D Terran buildings/units/crystals,
// 3D parabolic orbital trade arcs, GPU particle plumes, and WASD + Q/E tactical camera.

import * as THREE from './vendor/three.module.min.js';
import { SC2AssetFactory } from './sc2_models.js';
import { getFactionSkin } from './sprites.js';

const WORLD_SPAN = 220; // Physical 3D scene span in world units
const TERRAIN_SEG = 160;

function makeGroundDetailNormal() {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(256, 256);
  const d = img.data;
  const h = new Float32Array(256 * 256);
  for (let y = 0; y < 256; y++) {
    for (let x = 0; x < 256; x++) {
      const s1 = Math.sin(x * 0.147) * Math.cos(y * 0.147) * 0.5;
      const s2 = Math.sin((x + y) * 0.31) * 0.25;
      const grit = (((Math.imul(x * 73856093 ^ y * 19349663, 2654435761) >>> 0) % 1000) / 1000 - 0.5) * 0.55;
      h[y * 256 + x] = s1 + s2 + grit;
    }
  }
  for (let y = 0; y < 256; y++) {
    const yu = (y + 255) & 255;
    const yd = (y + 1) & 255;
    for (let x = 0; x < 256; x++) {
      const xl = (x + 255) & 255;
      const xr = (x + 1) & 255;
      const dx = (h[y * 256 + xr] - h[y * 256 + xl]) * 2.2;
      const dy = (h[yd * 256 + x] - h[yu * 256 + x]) * 2.2;
      const nx = -dx;
      const ny = -dy;
      const nz = 1.0;
      const inv = 1 / Math.hypot(nx, ny, nz);
      const o = (y * 256 + x) * 4;
      d[o] = Math.round((nx * inv * 0.5 + 0.5) * 255);
      d[o + 1] = Math.round((ny * inv * 0.5 + 0.5) * 255);
      d[o + 2] = Math.round((nz * inv * 0.5 + 0.5) * 255);
      d[o + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(36, 36);
  return tex;
}

export class SC2SceneEngine {
  constructor(canvas, overlayCanvas) {
    this.canvas = canvas;
    this.overlayCanvas = overlayCanvas;
    this.overlayCtx = overlayCanvas ? overlayCanvas.getContext('2d') : null;
    this.ready = false;
    this.active = false;
    this.worldSize = 200;

    // Tactical SC2 perspective camera state
    this.focus = new THREE.Vector3(0, 1.5, 0);
    this.camDist = 34;      // Ground close-up (10) -> Continental theatre (115)
    this.camPitch = 0.86;   // Classic StarCraft II ~49-deg tactical angle
    this.camYaw = 0.42;     // Smooth Q/E or right-drag orbit rotation
    this.keys = new Set();

    // Synced scene registries
    this.machineMeshes = new Map();
    this.unitMeshes = new Map();
    this.resourceMeshes = new Map();
    this.arcLines = [];
    this.moveBeacons = [];
    this.particles = [];
    this._syncKey = '';
    this._terrainReady = false;
    this._heightSampler = null;

    this._initThree();
  }

  _initThree() {
    if (!this.canvas) return;
    try {
      this.renderer = new THREE.WebGLRenderer({
        canvas: this.canvas,
        antialias: true,
        powerPreference: 'high-performance',
      });
    } catch (err) {
      console.error('WORLD LAB SC2 3D WebGL init failed:', err);
      return;
    }

    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.16;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0b1622);
    this.scene.fog = new THREE.FogExp2(0x162432, 0.0044);

    this.camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.5, 650);
    this.raycaster = new THREE.Raycaster();
    this.factory = new SC2AssetFactory();

    // Build bright sunlit studio PMREM environment reflection map for StarCraft II PBR metals!
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const envScene = new THREE.Scene();
    envScene.background = new THREE.Color(0x6ea6d8);
    const skyLight = new THREE.Mesh(
      new THREE.SphereGeometry(40, 16, 12),
      new THREE.MeshBasicMaterial({ color: 0x9ad0ff, side: THREE.BackSide }),
    );
    envScene.add(skyLight);
    const sunDisc = new THREE.Mesh(
      new THREE.SphereGeometry(10, 12, 12),
      new THREE.MeshBasicMaterial({ color: 0xfff8e6 }),
    );
    sunDisc.position.set(-18, 22, 14);
    envScene.add(sunDisc);
    const groundBounce = new THREE.Mesh(
      new THREE.PlaneGeometry(90, 90),
      new THREE.MeshBasicMaterial({ color: 0xc4946e }),
    );
    groundBounce.rotation.x = -Math.PI / 2;
    groundBounce.position.y = -12;
    envScene.add(groundBounce);
    this.scene.environment = pmrem.fromScene(envScene, 0.04).texture;
    pmrem.dispose();

    // StarCraft II directional key sun + sky/desert hemisphere fill + camera-side metallic fill
    this.hemi = new THREE.HemisphereLight(0xbce0ff, 0x9e7454, 1.35);
    this.scene.add(this.hemi);

    this.sun = new THREE.DirectionalLight(0xfff4de, 2.55);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.width = 2048;
    this.sun.shadow.mapSize.height = 2048;
    this.sun.shadow.camera.near = 4;
    this.sun.shadow.camera.far = 180;
    const d = 56;
    this.sun.shadow.camera.left = -d;
    this.sun.shadow.camera.right = d;
    this.sun.shadow.camera.top = d;
    this.sun.shadow.camera.bottom = -d;
    this.sun.shadow.bias = -0.0005;
    this.scene.add(this.sun);
    this.scene.add(this.sun.target);

    // Camera-front cool-sky fill light so Terran steel bunkers & Marines pop crisply!
    this.rim = new THREE.DirectionalLight(0x88ccff, 1.15);
    this.rim.position.set(36, 32, 48);
    this.scene.add(this.rim);

    // Root scene groups
    this.terrainGroup = new THREE.Group();
    this.entityGroup = new THREE.Group();
    this.fxGroup = new THREE.Group();
    this.scene.add(this.terrainGroup, this.entityGroup, this.fxGroup);

    // Glowing SC2 Segmented Tactical Ground Selection Ring
    this.selRing = new THREE.Group();
    const selMat = new THREE.MeshBasicMaterial({
      color: 0x4ef57b, side: THREE.DoubleSide, transparent: true, opacity: 0.92, depthWrite: false,
    });
    for (let i = 0; i < 4; i++) {
      const arc = new THREE.Mesh(new THREE.RingGeometry(1.45, 1.72, 16, 1, i * Math.PI / 2 + 0.16, Math.PI / 2 - 0.32), selMat);
      arc.rotation.x = -Math.PI / 2;
      this.selRing.add(arc);
    }
    const innerDisc = new THREE.Mesh(
      new THREE.CircleGeometry(1.45, 24),
      new THREE.MeshBasicMaterial({ color: 0x4ef57b, transparent: true, opacity: 0.14, depthWrite: false }),
    );
    innerDisc.rotation.x = -Math.PI / 2;
    this.selRing.add(innerDisc);
    this.selRing.visible = false;
    this.fxGroup.add(this.selRing);

    // Build sculpted 3D terrain mesh from the 2K satellite albedo & ocean mask!
    this._buildTerrainFromSatellite();

    // Shared 3D particle geometry/materials (steam & molten embers)
    this._partGeo = new THREE.SphereGeometry(0.18, 6, 5);
    this._steamMat = new THREE.MeshBasicMaterial({ color: 0x7ff2ff, transparent: true, opacity: 0.55, depthWrite: false });
    this._sparkMat = new THREE.MeshBasicMaterial({ color: 0xff9a38, transparent: true, opacity: 0.92, depthWrite: false });

    this.ready = true;
    if (typeof document !== 'undefined' && document.body) {
      document.body.dataset.sc2 = 'ready';
    }
  }

  _buildTerrainFromSatellite() {
    const geo = new THREE.PlaneGeometry(WORLD_SPAN, WORLD_SPAN, TERRAIN_SEG, TERRAIN_SEG);
    geo.rotateX(-Math.PI / 2);

    const detailNormal = makeGroundDetailNormal();
    const loader = new THREE.TextureLoader();
    const albedoTex = loader.load('/world_lab/assets/planet/albedo.jpg', (tex) => {
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.wrapS = THREE.RepeatWrapping;
      tex.wrapT = THREE.ClampToEdgeWrapping;
      tex.anisotropy = 8;
      this._sculptHeightFromImage(geo, tex.image);
    });

    const mat = new THREE.MeshStandardMaterial({
      map: albedoTex,
      normalMap: detailNormal,
      normalScale: new THREE.Vector2(0.85, 0.85),
      roughness: 0.86,
      metalness: 0.08,
    });
    this.terrainMesh = new THREE.Mesh(geo, mat);
    this.terrainMesh.receiveShadow = true;
    this.terrainMesh.castShadow = false;
    this.terrainGroup.add(this.terrainMesh);

    // Animated reflective sapphire ocean plane at sea level y = 0.0
    const waterGeo = new THREE.PlaneGeometry(WORLD_SPAN * 1.05, WORLD_SPAN * 1.05, 1, 1);
    waterGeo.rotateX(-Math.PI / 2);
    const waterMat = new THREE.MeshPhysicalMaterial({
      color: 0x0d3c56,
      emissive: 0x041a28,
      metalness: 0.25,
      roughness: 0.14,
      transparent: true,
      opacity: 0.84,
      normalMap: detailNormal,
      normalScale: new THREE.Vector2(0.22, 0.22),
    });
    this.waterMesh = new THREE.Mesh(waterGeo, waterMat);
    this.waterMesh.position.y = 0.02;
    this.waterMesh.receiveShadow = true;
    this.terrainGroup.add(this.waterMesh);

    // Subtle StarCraft tactical ground sector grid overlay
    this.gridHelper = new THREE.GridHelper(WORLD_SPAN, 40, 0x38d8ff, 0x1c6a82);
    this.gridHelper.position.y = 0.12;
    this.gridHelper.material.transparent = true;
    this.gridHelper.material.opacity = 0.14;
    this.terrainGroup.add(this.gridHelper);
  }

  _sculptHeightFromImage(geo, img) {
    // Sample albedo brightness + ocean hue into a terraced StarCraft II mesa heightmap!
    const W = 256;
    const H = 256;
    const c = document.createElement('canvas');
    c.width = W;
    c.height = H;
    const ctx = c.getContext('2d');
    // Sample the playable latitude band [0.11..0.89] cleanly
    ctx.drawImage(img, 0, img.height * 0.11, img.width, img.height * 0.78, 0, 0, W, H);
    const pix = ctx.getImageData(0, 0, W, H).data;

    const heights = new Float32Array(W * H);
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const o = (y * W + x) * 4;
        const r = pix[o] / 255;
        const g = pix[o + 1] / 255;
        const b = pix[o + 2] / 255;
        const lum = 0.299 * r + 0.587 * g + 0.114 * b;
        const isWater = (b - r > 0.04) && (lum < 0.62);
        let elev;
        if (isWater) {
          elev = -1.35 - (0.35 - Math.min(0.35, lum)) * 2.2;
        } else {
          // Terraced StarCraft II plateau cliff feel + smooth canyon slopes!
          const raw = 0.55 + lum * 4.2 + Math.sin(x * 0.18) * Math.cos(y * 0.18) * 0.45;
          const terraced = Math.floor(raw * 1.4) / 1.4 * 0.35 + raw * 0.65;
          elev = Math.max(0.38, terraced);
        }
        heights[y * W + x] = elev;
      }
    }

    this._heightGrid = { data: heights, w: W, h: H };
    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const wx = pos.getX(i);
      const wz = pos.getZ(i);
      const y = this.sampleHeightWorld(wx, wz);
      pos.setY(i, y);
    }
    pos.needsUpdate = true;
    geo.computeVertexNormals();
    this._terrainReady = true;

    // Re-seat any already spawned entities onto the sculpted terrain height
    this._syncKey = '';
  }

  sampleHeightWorld(wx, wz) {
    if (!this._heightGrid) return 0.5;
    const { data, w, h } = this._heightGrid;
    const u = Math.max(0, Math.min(0.999, wx / WORLD_SPAN + 0.5));
    const v = Math.max(0, Math.min(0.999, wz / WORLD_SPAN + 0.5));
    const fx = u * (w - 1);
    const fy = v * (h - 1);
    const x0 = Math.floor(fx);
    const y0 = Math.floor(fy);
    const x1 = Math.min(w - 1, x0 + 1);
    const y1 = Math.min(h - 1, y0 + 1);
    const tx = fx - x0;
    const ty = fy - y0;
    const h00 = data[y0 * w + x0];
    const h10 = data[y0 * w + x1];
    const h01 = data[y1 * w + x0];
    const h11 = data[y1 * w + x1];
    return (h00 + (h10 - h00) * tx) * (1 - ty) + (h01 + (h11 - h01) * tx) * ty;
  }

  gridToWorld(gx, gy) {
    const sz = Math.max(1, this.worldSize);
    const wx = ((gx + 0.5) / sz - 0.5) * WORLD_SPAN;
    const wz = ((gy + 0.5) / sz - 0.5) * WORLD_SPAN;
    const wy = Math.max(0.08, this.sampleHeightWorld(wx, wz));
    return new THREE.Vector3(wx, wy, wz);
  }

  worldToGrid(wx, wz) {
    const sz = Math.max(1, this.worldSize);
    const gx = Math.max(0, Math.min(sz - 1, Math.floor((wx / WORLD_SPAN + 0.5) * sz)));
    const gy = Math.max(0, Math.min(sz - 1, Math.floor((wz / WORLD_SPAN + 0.5) * sz)));
    return { x: gx, y: gy };
  }

  focusOnGrid(gx, gy, dist = null) {
    const p = this.gridToWorld(gx, gy);
    this.focus.set(p.x, p.y, p.z);
    if (dist !== null) this.camDist = Math.max(10, Math.min(125, dist));
  }

  getAltitudeLabel() {
    const km = Math.pow(this.camDist / 10, 1.8) * 0.45;
    if (km >= 10) return `${Math.round(km)} KM`;
    if (km >= 1) return `${km.toFixed(1)} KM`;
    return `${Math.round(km * 1000)} M`;
  }

  addMoveBeacon(gx, gy) {
    if (!this.ready) return;
    const pos = this.gridToWorld(gx, gy);
    const grp = new THREE.Group();
    grp.position.set(pos.x, pos.y + 0.15, pos.z);
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(0.9, 1.25, 24),
      new THREE.MeshBasicMaterial({ color: 0x4ef57b, side: THREE.DoubleSide, transparent: true, opacity: 0.95 }),
    );
    ring.rotation.x = -Math.PI / 2;
    grp.add(ring);
    const arrow = new THREE.Mesh(
      new THREE.ConeGeometry(0.45, 1.1, 4),
      new THREE.MeshBasicMaterial({ color: 0x6eff9a, transparent: true, opacity: 0.9 }),
    );
    arrow.rotation.x = Math.PI;
    arrow.position.y = 2.4;
    grp.add(arrow);
    this.fxGroup.add(grp);
    this.moveBeacons.push({ grp, ring, arrow, age: 0, life: 1.25 });
  }

  syncSnapshot(snapshot, layers) {
    if (!this.ready || !snapshot) return;
    const sz = Math.max(4, Number(snapshot.terrain?.size || 200));
    this.worldSize = sz;
    if (this.gridHelper) this.gridHelper.visible = Boolean(layers?.grid);

    const machines = snapshot.machines || [];
    const people = snapshot.people || [];
    const sites = snapshot.terrain?.sites || [];
    const stores = snapshot.stores || snapshot.terrain?.stores || [];
    const arcs = snapshot.arcs || [];

    const key = `${snapshot.mode}:${snapshot.day}:${sz}:${machines.length}:${people.length}:${arcs.length}:${layers?.resources ? 1 : 0}:${layers?.arcs ? 1 : 0}`;
    if (this._syncKey === key) return;
    this._syncKey = key;

    // Adaptive entity scale so buildings look massive & StarCraft II proportional
    const bScale = sz >= 160 ? 1.15 : sz >= 64 ? 1.25 : 1.38;
    const uScale = bScale * 0.95;

    // 1. Sync 3D Buildings
    const seenM = new Set();
    let lightBudget = 0;
    for (const m of machines) {
      seenM.add(m.id);
      let entry = this.machineMeshes.get(m.id);
      if (!entry || entry.kind !== m.kind) {
        if (entry) this.entityGroup.remove(entry.mesh);
        const allowLight = (m.kind === 'deep' || m.kind === 'fire') && lightBudget < 10;
        if (allowLight) lightBudget++;
        const mesh = this.factory.createBuilding(m.kind, allowLight);
        mesh.scale.setScalar(bScale);
        mesh.userData.pick = { type: 'machine', id: m.id };
        this.entityGroup.add(mesh);
        entry = { kind: m.kind, mesh };
        this.machineMeshes.set(m.id, entry);
      }
      const pos = this.gridToWorld(m.x, m.y);
      entry.mesh.position.copy(pos);
      entry.data = m;
    }
    for (const [id, entry] of this.machineMeshes) {
      if (!seenM.has(id)) {
        this.entityGroup.remove(entry.mesh);
        this.machineMeshes.delete(id);
      }
    }

    // 2. Sync 3D Terran Marine/SCV Units & Cryo-Stasis Pods
    const machineCoords = new Set(machines.map((m) => `${m.x},${m.y}`));
    const tileCounts = new Map();
    const seenU = new Set();
    for (const p of people) {
      if (!p.alive) continue;
      seenU.add(p.name);
      const asleep = !p.awake;
      let entry = this.unitMeshes.get(p.name);
      if (!entry || entry.asleep !== asleep || entry.model !== p.model) {
        if (entry) this.entityGroup.remove(entry.mesh);
        const mesh = this.factory.createUnit(p.model, asleep);
        mesh.scale.setScalar(uScale);
        mesh.userData.pick = { type: 'agent', id: p.name };
        this.entityGroup.add(mesh);
        entry = { asleep, model: p.model, mesh };
        this.unitMeshes.set(p.name, entry);
      }
      const ck = `${p.x},${p.y}`;
      const idx = tileCounts.get(ck) || 0;
      tileCounts.set(ck, idx + 1);
      const onBldg = machineCoords.has(ck);
      const pos = this.gridToWorld(p.x, p.y);
      const ang = onBldg ? (0.85 + idx * 1.1) : (idx * 2.39996);
      const offset = onBldg ? (2.8 + idx * 0.75) : (idx === 0 ? 0 : (1.1 + idx * 0.55));
      const wx = pos.x + Math.cos(ang) * offset;
      const wz = pos.z + Math.sin(ang) * offset;
      const wy = Math.max(0.08, this.sampleHeightWorld(wx, wz));
      entry.mesh.position.set(wx, wy, wz);
      entry.mesh.rotation.y = (idx * 1.7 + p.x * 0.5) % (Math.PI * 2);
      entry.data = p;
    }
    for (const [name, entry] of this.unitMeshes) {
      if (!seenU.has(name)) {
        this.entityGroup.remove(entry.mesh);
        this.unitMeshes.delete(name);
      }
    }

    // 3. Sync 3D Refractive Mineral Crystal Fields
    const seenR = new Set();
    if (layers?.resources !== false) {
      const storeCoords = new Set();
      for (const st of stores) {
        const rk = `store:${st.id}`;
        storeCoords.add(`${st.x},${st.y}`);
        if (machineCoords.has(`${st.x},${st.y}`)) continue;
        seenR.add(rk);
        if (!this.resourceMeshes.has(rk)) {
          const mesh = this.factory.createMineralCluster('deep');
          mesh.scale.setScalar(bScale * 1.08);
          mesh.userData.pick = { type: 'site', x: st.x, y: st.y };
          this.entityGroup.add(mesh);
          this.resourceMeshes.set(rk, mesh);
        }
        this.resourceMeshes.get(rk).position.copy(this.gridToWorld(st.x, st.y));
      }
      const maxSites = Math.min(sites.length, 220);
      for (let i = 0; i < maxSites; i++) {
        const s = sites[i];
        if ((s.left || 0) <= 0.1) continue;
        const ck = `${s.x},${s.y}`;
        if (machineCoords.has(ck) || storeCoords.has(ck)) continue;
        const rk = `site:${ck}`;
        seenR.add(rk);
        if (!this.resourceMeshes.has(rk)) {
          const what = String(s.what || '').toLowerCase();
          const kind = what.includes('copper') || what.includes('clay') || what.includes('iron') ? 'copper'
            : what.includes('salt') ? 'salt'
              : (s.deep || 0) > 20 ? 'deep' : 'mineral';
          const mesh = this.factory.createMineralCluster(kind);
          mesh.scale.setScalar(bScale * 0.92);
          mesh.rotation.y = (s.x * 1.3 + s.y * 2.1) % (Math.PI * 2);
          mesh.userData.pick = { type: 'site', x: s.x, y: s.y };
          this.entityGroup.add(mesh);
          this.resourceMeshes.set(rk, mesh);
        }
        this.resourceMeshes.get(rk).position.copy(this.gridToWorld(s.x, s.y));
      }
    }
    for (const [rk, mesh] of this.resourceMeshes) {
      if (!seenR.has(rk)) {
        this.entityGroup.remove(mesh);
        this.resourceMeshes.delete(rk);
      }
    }

    // 4. Sync True 3D Parabolic Trade & Comms Arcs
    for (const item of this.arcLines) {
      this.fxGroup.remove(item.line);
      this.fxGroup.remove(item.orb);
      item.line.geometry.dispose();
    }
    this.arcLines.length = 0;

    if (layers?.arcs !== false) {
      const limit = Math.min(arcs.length, 64);
      for (let i = 0; i < limit; i++) {
        const a = arcs[i];
        const p1 = this.gridToWorld(a.x1, a.y1);
        const p2 = this.gridToWorld(a.x2, a.y2);
        p1.y += 1.6;
        p2.y += 1.6;
        const dist = p1.distanceTo(p2);
        if (dist < 0.2) continue;
        const mid = p1.clone().add(p2).multiplyScalar(0.5);
        mid.y += Math.min(18, 2.5 + dist * 0.22);
        const curve = new THREE.QuadraticBezierCurve3(p1, mid, p2);
        const pts = curve.getPoints(20);
        const isE = a.kind === 'give' && a.what === 'energy';
        const isM = a.kind === 'give' && a.what !== 'energy';
        const col = isE ? 0xffd24a : isM ? 0x48e8ff : 0x72f5a8;
        const line = new THREE.Line(
          new THREE.BufferGeometry().setFromPoints(pts),
          new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.62 }),
        );
        const orb = new THREE.Mesh(
          new THREE.SphereGeometry(isE ? 0.34 : 0.26, 8, 6),
          new THREE.MeshBasicMaterial({ color: isE ? 0xfff0a0 : isM ? 0x9cf8ff : 0xa8ffc8 }),
        );
        this.fxGroup.add(line, orb);
        this.arcLines.push({ line, orb, curve, phase: i * 0.19 });
      }
    }
  }

  panScreenDelta(dx, dy) {
    const scale = this.camDist * 0.0022;
    const cosY = Math.cos(this.camYaw);
    const sinY = Math.sin(this.camYaw);
    // Screen right = (cosY, -sinY), Screen forward = (-sinY, -cosY)
    this.focus.x -= (dx * cosY + dy * sinY) * scale;
    this.focus.z -= (-dx * sinY + dy * cosY) * scale;
    const lim = WORLD_SPAN * 0.49;
    this.focus.x = Math.max(-lim, Math.min(lim, this.focus.x));
    this.focus.z = Math.max(-lim, Math.min(lim, this.focus.z));
    this.focus.y = Math.max(0.2, this.sampleHeightWorld(this.focus.x, this.focus.z));
  }

  orbitDelta(dx, dy) {
    this.camYaw -= dx * 0.0065;
    this.camPitch = Math.max(0.42, Math.min(1.32, this.camPitch + dy * 0.0045));
  }

  raycastScreen(clientX, clientY) {
    if (!this.ready) return null;
    const rect = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(ndc, this.camera);

    // 1. Check 3D entities first (units & buildings)
    const hits = this.raycaster.intersectObjects(this.entityGroup.children, true);
    for (const h of hits) {
      let cur = h.object;
      while (cur && !cur.userData?.pick) cur = cur.parent;
      if (cur?.userData?.pick) return cur.userData.pick;
    }

    // 2. Fallback to sculpted 3D terrain mesh
    if (this.terrainMesh) {
      const tHits = this.raycaster.intersectObject(this.terrainMesh, false);
      if (tHits.length) {
        const pt = tHits[0].point;
        const g = this.worldToGrid(pt.x, pt.z);
        return { type: 'site', x: g.x, y: g.y };
      }
    }
    return null;
  }

  screenToGrid(clientX, clientY) {
    if (!this.ready || !this.terrainMesh) return null;
    const rect = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(ndc, this.camera);
    const tHits = this.raycaster.intersectObject(this.terrainMesh, false);
    if (!tHits.length) return null;
    return this.worldToGrid(tHits[0].point.x, tHits[0].point.z);
  }

  render(dt, nowSec, snapshot, selection, layers) {
    if (!this.ready || !this.active) return;

    const rect = this.canvas.getBoundingClientRect();
    const w = Math.max(320, Math.floor(rect.width));
    const h = Math.max(240, Math.floor(rect.height));
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (this.canvas.width !== Math.floor(w * dpr) || this.canvas.height !== Math.floor(h * dpr)) {
      this.renderer.setSize(w, h, false);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
    }

    // Smooth WASD / Q-E RTS keyboard camera pan & rotation
    const panSpd = this.camDist * 1.15 * dt;
    let kx = 0;
    let ky = 0;
    if (this.keys.has('w') || this.keys.has('arrowup')) ky += 1;
    if (this.keys.has('s') || this.keys.has('arrowdown')) ky -= 1;
    if (this.keys.has('a') || this.keys.has('arrowleft')) kx += 1;
    if (this.keys.has('d') || this.keys.has('arrowright')) kx -= 1;
    if (kx || ky) this.panScreenDelta(kx * panSpd * 18, ky * panSpd * 18);
    if (this.keys.has('q')) this.camYaw += 1.45 * dt;
    if (this.keys.has('e')) this.camYaw -= 1.45 * dt;

    // Position perspective camera in classic SC2 angled orbital rig
    const horiz = Math.cos(this.camPitch) * this.camDist;
    const vert = Math.sin(this.camPitch) * this.camDist;
    this.camera.position.set(
      this.focus.x + Math.sin(this.camYaw) * horiz,
      this.focus.y + vert,
      this.focus.z + Math.cos(this.camYaw) * horiz,
    );
    this.camera.lookAt(this.focus.x, this.focus.y + 0.6, this.focus.z);

    // Keep shadow frustum tightly centered on the active battlefield!
    this.sun.position.set(this.focus.x - 42, this.focus.y + 62, this.focus.z - 28);
    this.sun.target.position.copy(this.focus);
    this.sun.target.updateMatrixWorld();

    // Animate reflective coastal ocean waves gently
    if (this.waterMesh?.material?.normalMap) {
      this.waterMesh.material.normalMap.offset.set(nowSec * 0.015, nowSec * 0.01);
    }

    // Sync simulation state to 3D scene
    this.syncSnapshot(snapshot, layers);

    // Animate buildings (rotating radar dishes, spinning wind turbines, rising plasma rings, flickering furnaces!)
    for (const [, entry] of this.machineMeshes) {
      const a = entry.mesh.userData.anim;
      if (!a) continue;
      if (a.rotor) a.rotor.rotation.z -= dt * 2.6;
      if (a.turret) a.turret.rotation.y += dt * 0.85;
      if (a.drill) a.drill.rotation.x += dt * 4.5;
      if (a.rings) {
        for (let i = 0; i < a.rings.length; i++) {
          const t = ((nowSec * 0.55) + i / 3) % 1;
          a.rings[i].position.y = 0.7 + t * 3.3;
          a.rings[i].scale.setScalar(1.0 - t * 0.3);
        }
      }
      if (a.light && a.kind === 'fire') {
        a.light.intensity = 5.4 + Math.sin(nowSec * 14 + entry.data.id) * 1.1;
      }
      // Emit 3D Vespene steam & foundry ember particles
      if (this.particles.length < 110 && Math.random() < dt * 4.5) {
        if (a.kind === 'deep' || a.kind === 'fire') {
          const pm = new THREE.Mesh(this._partGeo, a.kind === 'deep' ? this._steamMat : this._sparkMat);
          pm.position.set(
            entry.mesh.position.x + (Math.random() - 0.5) * 1.2,
            entry.mesh.position.y + (a.kind === 'deep' ? 3.8 : 3.2),
            entry.mesh.position.z + (Math.random() - 0.5) * 1.2,
          );
          this.fxGroup.add(pm);
          this.particles.push({
            mesh: pm,
            vy: a.kind === 'deep' ? 2.4 : 3.2,
            vx: (Math.random() - 0.5) * 0.9,
            vz: (Math.random() - 0.5) * 0.9,
            age: 0,
            life: a.kind === 'deep' ? 1.8 : 1.0,
            isSteam: a.kind === 'deep',
          });
        }
      }
    }

    // Subtle breathing idle animation on live Terran Marines/SCVs + blinking stasis beacons
    for (const [, entry] of this.unitMeshes) {
      const ua = entry.mesh.userData.unitAnim;
      if (!ua) continue;
      if (ua.body) {
        ua.body.position.y = Math.sin(nowSec * 2.8 + ua.phase) * 0.04;
      } else if (ua.strobe) {
        ua.strobe.visible = Math.sin(nowSec * 5.0) > 0;
      }
    }

    // Animate 3D orbital trade orbs along parabolic arcs
    for (const item of this.arcLines) {
      const t = ((nowSec * 0.35) + item.phase) % 1;
      item.orb.position.copy(item.curve.getPoint(t));
    }

    // Update 3D particles & move beacons
    for (let i = this.particles.length - 1; i >= 0; i--) {
      const p = this.particles[i];
      p.age += dt;
      if (p.age >= p.life) {
        this.fxGroup.remove(p.mesh);
        this.particles.splice(i, 1);
        continue;
      }
      p.mesh.position.x += p.vx * dt;
      p.mesh.position.y += p.vy * dt;
      p.mesh.position.z += p.vz * dt;
      const sc = p.isSteam ? (1 + p.age * 1.4) : Math.max(0.1, 1 - p.age / p.life);
      p.mesh.scale.setScalar(sc);
    }

    for (let i = this.moveBeacons.length - 1; i >= 0; i--) {
      const mb = this.moveBeacons[i];
      mb.age += dt;
      if (mb.age >= mb.life) {
        this.fxGroup.remove(mb.grp);
        this.moveBeacons.splice(i, 1);
        continue;
      }
      const t = mb.age / mb.life;
      mb.ring.scale.setScalar(1.3 - t * 0.65);
      mb.arrow.position.y = 2.6 * (1 - t) + 0.4;
      mb.arrow.rotation.y += dt * 4;
    }

    // Position glowing SC2 ground selection ring beneath selected 3D target
    this.selRing.visible = false;
    if (selection) {
      if (selection.type === 'agent' && this.unitMeshes.has(selection.id)) {
        const m = this.unitMeshes.get(selection.id).mesh;
        this.selRing.position.set(m.position.x, m.position.y + 0.14, m.position.z);
        this.selRing.scale.setScalar(0.85);
        this.selRing.rotation.y = nowSec * 0.9;
        this.selRing.visible = true;
      } else if (selection.type === 'machine' && this.machineMeshes.has(Number(selection.id))) {
        const m = this.machineMeshes.get(Number(selection.id)).mesh;
        this.selRing.position.set(m.position.x, m.position.y + 0.16, m.position.z);
        this.selRing.scale.setScalar(1.75);
        this.selRing.rotation.y = -nowSec * 0.6;
        this.selRing.visible = true;
      } else if (selection.type === 'site') {
        const p = this.gridToWorld(selection.x, selection.y);
        this.selRing.position.set(p.x, p.y + 0.16, p.z);
        this.selRing.scale.setScalar(1.1);
        this.selRing.visible = true;
      }
    }

    // Render real-time 3D PBR StarCraft II scene!
    this.renderer.render(this.scene, this.camera);

    // Project crisp StarCraft II segmented health bars & de-cluttered nameplates onto 2D HUD overlay
    this._renderOverlayHUD(w, h, dpr, selection, layers);
  }

  _renderOverlayHUD(w, h, dpr, selection, layers) {
    const ctx = this.overlayCtx;
    if (!ctx || !this.overlayCanvas) return;
    if (this.overlayCanvas.width !== Math.floor(w * dpr) || this.overlayCanvas.height !== Math.floor(h * dpr)) {
      this.overlayCanvas.width = Math.floor(w * dpr);
      this.overlayCanvas.height = Math.floor(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const v = new THREE.Vector3();
    const project = (worldPos, yOff) => {
      v.set(worldPos.x, worldPos.y + yOff, worldPos.z).project(this.camera);
      if (v.z > 1) return null;
      const sx = (v.x * 0.5 + 0.5) * w;
      const sy = (-v.y * 0.5 + 0.5) * h;
      if (sx < -60 || sx > w + 60 || sy < -40 || sy > h + 40) return null;
      return { sx, sy };
    };

    const placed = [];
    const drawLabel = (sx, sy, text, color, bold, priority) => {
      if (layers?.labels === false && priority < 90) return;
      ctx.font = `${bold ? 'bold ' : ''}10px "JetBrains Mono", Menlo, monospace`;
      ctx.textAlign = 'center';
      const tw = ctx.measureText(text).width + 8;
      const box = { x0: sx - tw * 0.5, x1: sx + tw * 0.5, y0: sy - 10, y1: sy + 3 };
      for (const p of placed) {
        if (box.x0 < p.x1 && box.x1 > p.x0 && box.y0 < p.y1 && box.y1 > p.y0) {
          if (priority < 95) return;
        }
      }
      placed.push(box);
      ctx.fillStyle = 'rgba(4, 10, 15, 0.82)';
      ctx.fillRect(box.x0, box.y0, tw, 13);
      ctx.fillStyle = color;
      ctx.fillText(text, sx, sy);
    };

    // Segmented SC2 Building Health Bars & Tags
    for (const [id, entry] of this.machineMeshes) {
      const m = entry.data;
      if (!m) continue;
      const isSel = selection?.type === 'machine' && Number(selection.id) === Number(id);
      const pt = project(entry.mesh.position, m.kind === 'deep' || m.kind === 'wind' ? 5.6 : 4.2);
      if (!pt) continue;
      const bw = 46;
      const bx = pt.sx - bw * 0.5;
      const by = pt.sy - 14;
      const pct = Math.max(0.1, Math.min(1, (m.strength || 1) / 3.0));
      ctx.fillStyle = '#040a0f';
      ctx.fillRect(bx - 1, by - 1, bw + 2, 7);
      ctx.fillStyle = m.kind === 'deep' ? '#4ef2ff' : '#52f588';
      ctx.fillRect(bx, by, bw * pct, 5);
      // SC2 bar tick segments
      ctx.fillStyle = 'rgba(4, 10, 15, 0.65)';
      for (let s = 1; s < 6; s++) ctx.fillRect(bx + (bw * s) / 6, by, 1, 5);
      drawLabel(pt.sx, pt.sy + 4, `${(m.kind || 'SITE').toUpperCase()} #${m.id}`, isSel ? '#6eff9a' : '#9ef3ff', true, isSel ? 110 : 75);
    }

    // Segmented SC2 Unit Energy Bars & Nameplates
    for (const [name, entry] of this.unitMeshes) {
      const p = entry.data;
      if (!p) continue;
      const isSel = selection?.type === 'agent' && selection.id === name;
      const pt = project(entry.mesh.position, p.awake ? 2.45 : 1.55);
      if (!pt) continue;
      const ePct = Math.max(0, Math.min(1, (p.energy || 0) / 50));
      if (isSel || p.possessed || this.camDist < 62 || ePct < 0.35) {
        const bw = 30;
        const bx = pt.sx - bw * 0.5;
        const by = pt.sy - 12;
        ctx.fillStyle = '#040a0f';
        ctx.fillRect(bx - 1, by - 1, bw + 2, 5.5);
        ctx.fillStyle = ePct > 0.5 ? '#4ef57b' : ePct > 0.25 ? '#ffca44' : '#ff4d4d';
        ctx.fillRect(bx, by, bw * ePct, 3.5);
      }
      if (isSel || p.possessed || !p.awake || this.camDist < 54) {
        const label = p.possessed ? `★ ${name}` : !p.awake ? `⚠ ${name}` : name;
        const col = p.possessed ? '#ffe066' : !p.awake ? '#ffb347' : getFactionSkin(p.model).color;
        drawLabel(pt.sx, pt.sy + 4, label, col, isSel || p.possessed, isSel ? 115 : p.possessed ? 95 : 40);
      }
    }
  }
}
