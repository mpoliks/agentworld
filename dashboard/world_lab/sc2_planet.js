// WORLD LAB · Unified Real-Time 3D PBR Planetary Engine (Three.js)
// ONE seamless 3D world from high space orbit (X-COM Geoscape) all the way down
// to angled StarCraft II close-up ground level on the curved planetary surface —
// zero engine swaps, zero 2D sprite fallback, real 3D models & shadows everywhere!

import * as THREE from './vendor/three.module.min.js';
import { SC2AssetFactory } from './sc2_models.js';
import { getFactionSkin } from './sprites.js';

const PLANET_R = 64.0;
const WORLD_UP = new THREE.Vector3(0, 1, 0);

// Atmospheric Rayleigh + Mie Fresnel glow shader around the 3D sphere
const ATMO_VERT = `
varying vec3 vNormalW;
varying vec3 vPosW;
void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vPosW = wp.xyz;
  vNormalW = normalize(mat3(modelMatrix) * normal);
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

const ATMO_FRAG = `
uniform vec3 uSunDir;
varying vec3 vNormalW;
varying vec3 vPosW;
void main() {
  vec3 viewDir = normalize(cameraPosition - vPosW);
  // BackSide sphere: dot(viewDir, -vNormalW) is near 0 at the limb, larger toward center
  float rim = clamp(1.0 - max(0.0, dot(viewDir, -vNormalW)), 0.0, 1.0);
  float glow = pow(rim, 3.2);
  float sunSide = smoothstep(-0.35, 0.75, dot(vNormalW, uSunDir));
  vec3 col = mix(vec3(0.08, 0.36, 0.72), vec3(0.28, 0.88, 1.0), sunSide);
  float alpha = glow * (0.42 + 0.58 * sunSide) * 0.88;
  gl_FragColor = vec4(col, alpha);
}
`;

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
      const dx = (h[y * 256 + xr] - h[y * 256 + xl]) * 2.0;
      const dy = (h[yd * 256 + x] - h[yu * 256 + x]) * 2.0;
      const inv = 1 / Math.hypot(-dx, -dy, 1.0);
      const o = (y * 256 + x) * 4;
      d[o] = Math.round((-dx * inv * 0.5 + 0.5) * 255);
      d[o + 1] = Math.round((-dy * inv * 0.5 + 0.5) * 255);
      d[o + 2] = Math.round((inv * 0.5 + 0.5) * 255);
      d[o + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(48, 24);
  return tex;
}

export class UnifiedPlanetEngine {
  constructor(canvas, overlayCanvas) {
    this.canvas = canvas;
    this.overlayCanvas = overlayCanvas;
    this.overlayCtx = overlayCanvas ? overlayCanvas.getContext('2d') : null;
    this.ready = false;
    this.worldSize = 200;

    // Satellite albedo preview for minimap
    this.minimapAlbedo = new Image();
    this.minimapAlbedo.decoding = 'async';
    this.minimapAlbedo.src = '/world_lab/assets/planet/albedo.jpg';

    // Unified spherical camera state: ONE continuous zoom from orbit (alt=142) to SC2 ground (alt=11)!
    this.camLon = 0.55;
    this.camLat = 0.18;
    this.camAlt = 128;        // Distance above planet surface (11..165)
    this.targetAlt = 128;
    this.targetLon = null;
    this.targetLat = null;
    this.camYaw = 0.0;        // Local heading around surface normal (Q/E or right-drag)
    this.extraTilt = 0.0;     // User pitch adjustment via vertical right-drag
    this.autoSpin = true;
    this.keys = new Set();

    // Layers
    this.layers = {
      arcs: true,
      resources: true,
      grid: true,
      labels: true,
      aquifers: true,
      clouds: true,
    };

    // Scene registries
    this.machineMeshes = new Map();
    this.unitMeshes = new Map();
    this.resourceMeshes = new Map();
    this.arcLines = [];
    this.moveBeacons = [];
    this.particles = [];
    this._syncKey = '';
    this._heightGrid = null;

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
      console.error('WORLD LAB Three.js init failed:', err);
      return;
    }

    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.18;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x030810);

    this.camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.35, 1200);
    this.raycaster = new THREE.Raycaster();
    this.factory = new SC2AssetFactory();

    // Bright sunlit studio PMREM environment reflection map for StarCraft II PBR metals
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const envScene = new THREE.Scene();
    envScene.background = new THREE.Color(0x6ea6d8);
    envScene.add(new THREE.Mesh(
      new THREE.SphereGeometry(40, 16, 12),
      new THREE.MeshBasicMaterial({ color: 0x9cd2ff, side: THREE.BackSide }),
    ));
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

    // Lighting rig: directional key sun + sky/desert hemisphere + soft orbital rim fill
    this.sunDir = new THREE.Vector3(-0.62, 0.42, 0.66).normalize();
    this.hemi = new THREE.HemisphereLight(0xbbe0ff, 0x8a6448, 1.15);
    this.scene.add(this.hemi);

    this.sun = new THREE.DirectionalLight(0xfff4de, 2.45);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.width = 2048;
    this.sun.shadow.mapSize.height = 2048;
    this.sun.shadow.camera.near = 2;
    this.sun.shadow.camera.far = 260;
    this.sun.shadow.bias = -0.0004;
    this.scene.add(this.sun);
    this.scene.add(this.sun.target);

    // Subtle cool space fill light so dark hemisphere stays tactically readable
    this.fillLight = new THREE.DirectionalLight(0x6eb8ff, 0.78);
    this.fillLight.position.set(120, 40, -110);
    this.scene.add(this.fillLight);

    // Root scene groups
    this.planetGroup = new THREE.Group();
    this.entityGroup = new THREE.Group();
    this.fxGroup = new THREE.Group();
    this.scene.add(this.planetGroup, this.entityGroup, this.fxGroup);

    this._buildStarfield();
    this._buildPlanetSphere();
    this._buildSelectionRing();

    this._partGeo = new THREE.SphereGeometry(0.14, 6, 5);
    this._steamMat = new THREE.MeshBasicMaterial({ color: 0x7ff2ff, transparent: true, opacity: 0.56, depthWrite: false });
    this._sparkMat = new THREE.MeshBasicMaterial({ color: 0xff9a38, transparent: true, opacity: 0.92, depthWrite: false });

    this.ready = true;
    if (typeof document !== 'undefined' && document.body) {
      document.body.dataset.renderer = 'webgl';
      document.body.dataset.sc2 = 'unified-planet';
    }
  }

  _buildStarfield() {
    const count = 2400;
    const pos = new Float32Array(count * 3);
    const col = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const r = 380 + Math.random() * 240;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      pos[i * 3 + 1] = r * Math.cos(phi);
      pos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
      const tint = Math.random();
      const b = 0.55 + Math.random() * 0.45;
      col[i * 3] = (tint < 0.18 ? 0.72 : 1.0) * b;
      col[i * 3 + 1] = (tint < 0.12 ? 0.88 : 0.96) * b;
      col[i * 3 + 2] = (tint > 0.85 ? 0.75 : 1.0) * b;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const mat = new THREE.PointsMaterial({ size: 1.8, vertexColors: true, transparent: true, opacity: 0.85, sizeAttenuation: true });
    this.stars = new THREE.Points(geo, mat);
    this.scene.add(this.stars);
  }

  _buildPlanetSphere() {
    const loader = new THREE.TextureLoader();
    const loadTile = (url, srgb = true, rx = 88, ry = 44) => {
      const t = loader.load(url);
      if (srgb) t.colorSpace = THREE.SRGBColorSpace;
      t.wrapS = THREE.RepeatWrapping;
      t.wrapT = THREE.RepeatWrapping;
      t.repeat.set(rx, ry);
      t.anisotropy = 8;
      return t;
    };

    const desertTex = loadTile('/world_lab/assets/planet/ground_desert.jpg', true, 1, 1);
    const basaltTex = loadTile('/world_lab/assets/planet/ground_basalt.jpg', true, 1, 1);
    const basinTex = loadTile('/world_lab/assets/planet/ground_basin.jpg', true, 1, 1);
    const desertNorm = loadTile('/world_lab/assets/planet/ground_desert_n.jpg', false, 96, 48);
    const waterNorm = makeGroundDetailNormal();

    // 1. Displaced 3D Terrain Planet Sphere with GPU Tri-Biome Ground Detail Splatting!
    const landGeo = new THREE.SphereGeometry(PLANET_R, 160, 96);
    const albedoTex = loader.load('/world_lab/assets/planet/albedo.jpg', (tex) => {
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.wrapS = THREE.RepeatWrapping;
      tex.wrapT = THREE.ClampToEdgeWrapping;
      tex.anisotropy = 8;
      this._displacePlanetFromImage(landGeo, tex.image);
    });

    this._groundUniforms = {
      uDetailDesert: { value: desertTex },
      uDetailBasalt: { value: basaltTex },
      uDetailBasin: { value: basinTex },
      uDetailStrength: { value: 0.2 },
    };

    const landMat = new THREE.MeshStandardMaterial({
      map: albedoTex,
      normalMap: desertNorm,
      normalScale: new THREE.Vector2(0.85, 0.85),
      roughness: 0.88,
      metalness: 0.06,
    });

    // Inject AAA dual-octave anti-tiling tri-biome ground splatting directly into Three.js PBR shader!
    landMat.onBeforeCompile = (shader) => {
      shader.uniforms.uDetailDesert = this._groundUniforms.uDetailDesert;
      shader.uniforms.uDetailBasalt = this._groundUniforms.uDetailBasalt;
      shader.uniforms.uDetailBasin = this._groundUniforms.uDetailBasin;
      shader.uniforms.uDetailStrength = this._groundUniforms.uDetailStrength;

      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <map_pars_fragment>',
        `#include <map_pars_fragment>
        uniform sampler2D uDetailDesert;
        uniform sampler2D uDetailBasalt;
        uniform sampler2D uDetailBasin;
        uniform float uDetailStrength;`,
      );

      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <map_fragment>',
        `#ifdef USE_MAP
          vec4 sampledDiffuseColor = texture2D( map, vMapUv );
          vec3 macro = sampledDiffuseColor.rgb;
          float lum = dot(macro, vec3(0.299, 0.587, 0.114));
          float isWater = clamp((macro.b - macro.r - 0.03) * 8.0, 0.0, 1.0) * clamp((0.64 - lum) * 3.5, 0.0, 1.0);
          float landMask = 1.0 - isWater;

          // Biome splat weights derived directly from satellite geography
          float wBasalt = smoothstep(0.38, 0.14, lum) * landMask;
          float wBasin = smoothstep(-0.02, 0.07, macro.g - macro.r * 0.86) * landMask;
          float wDesert = max(0.08, 1.0 - wBasalt - wBasin) * landMask;
          float wSum = max(0.001, wDesert + wBasalt + wBasin);
          wDesert /= wSum; wBasalt /= wSum; wBasin /= wSum;

          // Dual-octave rotated UV tiling eliminates repetition while keeping pebbles & sand ripples razor-sharp!
          vec2 uvHi = vMapUv * vec2(96.0, 48.0);
          mat2 rot2 = mat2(0.82, -0.57, 0.57, 0.82);
          vec2 uvMed = (rot2 * vMapUv) * vec2(31.0, 15.5);

          vec3 dDesert = mix(texture2D(uDetailDesert, uvHi).rgb, texture2D(uDetailDesert, uvMed).rgb, 0.32);
          vec3 dBasalt = mix(texture2D(uDetailBasalt, uvHi).rgb, texture2D(uDetailBasalt, uvMed).rgb, 0.32);
          vec3 dBasin  = mix(texture2D(uDetailBasin,  uvHi).rgb, texture2D(uDetailBasin,  uvMed).rgb, 0.32);
          vec3 detailCol = dDesert * wDesert + dBasalt * wBasalt + dBasin * wBasin;

          // High-contrast luminance-preserving blend: replaces satellite blur with crisp tactile rock & sand
          // while preserving exact macro continents, craters, and regional color variation!
          vec3 macroTint = macro / max(vec3(0.08), vec3(lum));
          vec3 tintedDetail = detailCol * mix(vec3(1.0), clamp(macroTint, 0.65, 1.38), 0.52) * clamp(0.65 + lum * 0.95, 0.55, 1.32);
          // Subtle warm damp sand right along ocean shorelines
          float shore = smoothstep(0.02, 0.25, isWater) * (1.0 - smoothstep(0.25, 0.65, isWater));
          tintedDetail = mix(tintedDetail, tintedDetail * vec3(0.72, 0.78, 0.76), shore * 0.5);

          sampledDiffuseColor.rgb = mix(macro, tintedDetail, uDetailStrength * landMask);
          diffuseColor *= sampledDiffuseColor;
        #endif`,
      );
    };

    this.landMat = landMat;
    this.landMesh = new THREE.Mesh(landGeo, landMat);
    this.landMesh.receiveShadow = true;
    this.landMesh.castShadow = false;
    this.planetGroup.add(this.landMesh);

    // 2. Reflective Sapphire Ocean Sphere sitting cleanly at sea level
    const waterGeo = new THREE.SphereGeometry(PLANET_R + 0.04, 96, 64);
    const waterMat = new THREE.MeshPhysicalMaterial({
      color: 0x0b3e5e,
      emissive: 0x031a2c,
      metalness: 0.22,
      roughness: 0.14,
      transparent: true,
      opacity: 0.88,
      normalMap: waterNorm,
      normalScale: new THREE.Vector2(0.26, 0.26),
    });
    this.waterMesh = new THREE.Mesh(waterGeo, waterMat);
    this.waterMesh.receiveShadow = true;
    this.planetGroup.add(this.waterMesh);

    // 3. Animated 3D Swirling Cyclone Cloud Sphere (fades gently when diving below cloud deck!)
    const cloudGeo = new THREE.SphereGeometry(PLANET_R + 1.85, 96, 64);
    const cloudTex = loader.load('/world_lab/assets/planet/clouds.jpg', (tex) => {
      tex.wrapS = THREE.RepeatWrapping;
      tex.wrapT = THREE.ClampToEdgeWrapping;
    });
    this.cloudMat = new THREE.MeshStandardMaterial({
      color: 0xf4f9ff,
      alphaMap: cloudTex,
      transparent: true,
      opacity: 0.54,
      roughness: 0.92,
      metalness: 0.0,
      depthWrite: false,
    });
    this.cloudMesh = new THREE.Mesh(cloudGeo, this.cloudMat);
    this.planetGroup.add(this.cloudMesh);

    // 4. Physical Rayleigh Atmospheric Glow Corona Shell
    const atmoGeo = new THREE.SphereGeometry(PLANET_R + 4.4, 72, 48);
    this.atmoMat = new THREE.ShaderMaterial({
      vertexShader: ATMO_VERT,
      fragmentShader: ATMO_FRAG,
      uniforms: { uSunDir: { value: this.sunDir.clone() } },
      side: THREE.BackSide,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    this.atmoMesh = new THREE.Mesh(atmoGeo, this.atmoMat);
    this.planetGroup.add(this.atmoMesh);

    // 5. Crisp 3D X-COM Lat/Lon Tactical Graticule Wireframe
    this.gridGroup = new THREE.Group();
    const gridMat = new THREE.LineBasicMaterial({ color: 0x48e4ff, transparent: true, opacity: 0.14 });
    const gR = PLANET_R + 0.52;
    for (let latDeg = -60; latDeg <= 60; latDeg += 30) {
      const lat = (latDeg * Math.PI) / 180;
      const pts = [];
      for (let s = 0; s <= 96; s++) {
        const lon = (s / 96) * Math.PI * 2;
        pts.push(this._lonLatToVec(lon, lat).multiplyScalar(gR));
      }
      this.gridGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), gridMat));
    }
    for (let lonDeg = 0; lonDeg < 360; lonDeg += 30) {
      const lon = (lonDeg * Math.PI) / 180;
      const pts = [];
      for (let s = -24; s <= 24; s++) {
        const lat = (s / 24) * (Math.PI * 0.48);
        pts.push(this._lonLatToVec(lon, lat).multiplyScalar(gR));
      }
      this.gridGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), gridMat));
    }
    this.planetGroup.add(this.gridGroup);
  }

  _buildSelectionRing() {
    this.selRing = new THREE.Group();
    const selMat = new THREE.MeshBasicMaterial({
      color: 0x4ef57b, side: THREE.DoubleSide, transparent: true, opacity: 0.94, depthWrite: false,
    });
    for (let i = 0; i < 4; i++) {
      const arc = new THREE.Mesh(
        new THREE.RingGeometry(1.45, 1.74, 16, 1, (i * Math.PI) / 2 + 0.16, Math.PI / 2 - 0.32),
        selMat,
      );
      arc.rotation.x = -Math.PI / 2;
      this.selRing.add(arc);
    }
    const innerDisc = new THREE.Mesh(
      new THREE.CircleGeometry(1.45, 24),
      new THREE.MeshBasicMaterial({ color: 0x4ef57b, transparent: true, opacity: 0.16, depthWrite: false }),
    );
    innerDisc.rotation.x = -Math.PI / 2;
    this.selRing.add(innerDisc);
    this.selRing.visible = false;
    this.fxGroup.add(this.selRing);
  }

  _displacePlanetFromImage(geo, img) {
    const W = 256;
    const H = 128;
    const c = document.createElement('canvas');
    c.width = W;
    c.height = H;
    const ctx = c.getContext('2d');
    ctx.drawImage(img, 0, 0, W, H);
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
          elev = -0.65;
        } else {
          // Terraced StarCraft II mesa elevation on the curved sphere
          const raw = 0.22 + lum * 1.18;
          elev = Math.floor(raw * 3.0) / 3.0 * 0.35 + raw * 0.65;
        }
        heights[y * W + x] = elev;
      }
    }
    this._heightGrid = { data: heights, w: W, h: H };

    // Displace SphereGeometry vertices along their exact unit normal matching SphereGeometry UVs!
    const pos = geo.attributes.position;
    const uv = geo.attributes.uv;
    const v = new THREE.Vector3();
    for (let i = 0; i < pos.count; i++) {
      const u = uv.getX(i);
      const vt = 1.0 - uv.getY(i);
      const h = this._sampleHeightUV(u, vt);
      v.set(pos.getX(i), pos.getY(i), pos.getZ(i)).normalize().multiplyScalar(PLANET_R + h);
      pos.setXYZ(i, v.x, v.y, v.z);
    }
    pos.needsUpdate = true;
    geo.computeVertexNormals();
    this._scatterGroundRocks();
    this._syncKey = '';
  }

  _scatterGroundRocks() {
    // Scatter 320 organically noise-sculpted, basalt-textured 3D desert boulders (NOT low-poly brown blocks!)
    if (this.rockInstanced) {
      this.planetGroup.remove(this.rockInstanced);
      this.rockInstanced.geometry.dispose();
    }
    const rockGeo = new THREE.IcosahedronGeometry(0.42, 2);
    // Deform vertices organically so every boulder looks like natural weathered desert sandstone/basalt
    const rp = rockGeo.attributes.position;
    const v = new THREE.Vector3();
    for (let i = 0; i < rp.count; i++) {
      v.fromBufferAttribute(rp, i);
      const n = 0.76 + 0.24 * Math.sin(v.x * 7.3 + v.y * 5.1) * Math.cos(v.z * 6.7)
        + 0.14 * Math.sin(v.y * 13.1 - v.z * 9.4);
      v.multiplyScalar(n);
      if (v.y < 0) v.y *= 0.45; // Flatten underside so boulders sit naturally embedded in sand!
      rp.setXYZ(i, v.x, v.y, v.z);
    }
    rockGeo.computeVertexNormals();

    const loader = new THREE.TextureLoader();
    const rockAlbedo = loader.load('/world_lab/assets/planet/ground_basalt.jpg');
    rockAlbedo.colorSpace = THREE.SRGBColorSpace;
    const rockNorm = loader.load('/world_lab/assets/planet/ground_basalt_n.jpg');
    const rockMat = new THREE.MeshStandardMaterial({
      map: rockAlbedo,
      normalMap: rockNorm,
      normalScale: new THREE.Vector2(1.1, 1.1),
      color: 0xa89482,
      roughness: 0.92,
      metalness: 0.05,
    });
    const matrices = [];
    const colors = [];
    const dummy = new THREE.Object3D();
    const tmpCol = new THREE.Color();
    let seed = 1701;
    const rand = () => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    };
    for (let i = 0; i < 850 && matrices.length < 320; i++) {
      const u = rand();
      const vCoord = 0.12 + rand() * 0.76;
      const h = this._sampleHeightUV(u, vCoord);
      if (h < 0.24) continue;
      const n = this._uvToNormal(u, vCoord);
      dummy.position.copy(n).multiplyScalar(PLANET_R + h + 0.02);
      const q = new THREE.Quaternion().setFromUnitVectors(WORLD_UP, n);
      q.multiply(new THREE.Quaternion().setFromAxisAngle(WORLD_UP, rand() * Math.PI * 2));
      dummy.quaternion.copy(q);
      const sx = 0.45 + rand() * 1.15;
      const sy = 0.28 + rand() * 0.55;
      const sz = 0.45 + rand() * 1.1;
      dummy.scale.set(sx, sy, sz);
      dummy.updateMatrix();
      matrices.push(dummy.matrix.clone());
      const dark = rand() < 0.45;
      tmpCol.setRGB(
        dark ? 0.62 + rand() * 0.18 : 0.88 + rand() * 0.18,
        dark ? 0.58 + rand() * 0.14 : 0.72 + rand() * 0.14,
        dark ? 0.56 + rand() * 0.14 : 0.60 + rand() * 0.12,
      );
      colors.push(tmpCol.clone());
    }
    const inst = new THREE.InstancedMesh(rockGeo, rockMat, matrices.length);
    inst.castShadow = true;
    inst.receiveShadow = true;
    for (let i = 0; i < matrices.length; i++) {
      inst.setMatrixAt(i, matrices[i]);
      inst.setColorAt(i, colors[i]);
    }
    inst.instanceMatrix.needsUpdate = true;
    if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
    this.rockInstanced = inst;
    this.planetGroup.add(inst);
  }

  _sampleHeightUV(u, v) {
    if (!this._heightGrid) return 0.25;
    const { data, w, h } = this._heightGrid;
    const fx = (((u % 1) + 1) % 1) * (w - 1);
    const fy = Math.max(0, Math.min(1, v)) * (h - 1);
    const x0 = Math.floor(fx);
    const y0 = Math.floor(fy);
    const x1 = (x0 + 1) % w;
    const y1 = Math.min(h - 1, y0 + 1);
    const tx = fx - x0;
    const ty = fy - y0;
    const h00 = data[y0 * w + x0];
    const h10 = data[y0 * w + x1];
    const h01 = data[y1 * w + x0];
    const h11 = data[y1 * w + x1];
    return (h00 + (h10 - h00) * tx) * (1 - ty) + (h01 + (h11 - h01) * tx) * ty;
  }

  // Exact SphereGeometry UV <-> (lon, lat) mapping so 3D models sit pixel-exact on continents!
  // Three.js SphereGeometry: x = -cos(phi)*sin(theta), y = cos(theta), z = sin(phi)*sin(theta)
  // where phi = u * 2*PI, theta = v * PI (v=0 north pole, v=1 south pole).
  _uvToNormal(u, v) {
    const phi = u * Math.PI * 2;
    const theta = Math.max(0.02, Math.min(Math.PI - 0.02, v * Math.PI));
    const sinT = Math.sin(theta);
    return new THREE.Vector3(
      -Math.cos(phi) * sinT,
      Math.cos(theta),
      Math.sin(phi) * sinT,
    );
  }

  _lonLatToVec(lon, lat) {
    const u = ((lon / (Math.PI * 2)) % 1 + 1) % 1;
    const v = 0.5 - lat / Math.PI;
    return this._uvToNormal(u, v);
  }

  gridToUV(gx, gy) {
    const sz = Math.max(1, this.worldSize);
    const u = (gx + 0.5) / sz;
    const v = 0.11 + ((gy + 0.5) / sz) * 0.78;
    return { u, v };
  }

  gridToLonLat(gx, gy) {
    const { u, v } = this.gridToUV(gx, gy);
    return {
      lon: u * Math.PI * 2,
      lat: (0.5 - v) * Math.PI,
    };
  }

  normalToGrid(n) {
    const dir = n.clone().normalize();
    const theta = Math.acos(Math.max(-1, Math.min(1, dir.y)));
    let phi = Math.atan2(dir.z, -dir.x);
    if (phi < 0) phi += Math.PI * 2;
    const u = phi / (Math.PI * 2);
    const v = theta / Math.PI;
    const sz = Math.max(1, this.worldSize);
    const gx = Math.max(0, Math.min(sz - 1, Math.floor(u * sz)));
    const gy = Math.max(0, Math.min(sz - 1, Math.floor(((v - 0.11) / 0.78) * sz)));
    return { x: gx, y: gy };
  }

  _surfacePosAndNormal(u, v, extraAlt = 0) {
    const n = this._uvToNormal(u, v);
    const h = Math.max(0.05, this._sampleHeightUV(u, v));
    return {
      normal: n,
      pos: n.clone().multiplyScalar(PLANET_R + h + extraAlt),
    };
  }

  _placeOnSphere(obj, u, v, localYaw = 0, extraAlt = 0) {
    const { normal, pos } = this._surfacePosAndNormal(u, v, extraAlt);
    obj.position.copy(pos);
    const qAlign = new THREE.Quaternion().setFromUnitVectors(WORLD_UP, normal);
    if (localYaw !== 0) {
      const qSpin = new THREE.Quaternion().setFromAxisAngle(WORLD_UP, localYaw);
      qAlign.multiply(qSpin);
    }
    obj.quaternion.copy(qAlign);
    return { normal, pos };
  }

  slewTo(gx, gy, newAlt = null) {
    const { lon, lat } = this.gridToLonLat(gx, gy);
    this.targetLon = lon;
    this.targetLat = Math.max(-1.18, Math.min(1.18, lat));
    this.autoSpin = false;
    if (newAlt !== null) {
      this.targetAlt = Math.max(10, Math.min(165, newAlt));
    }
  }

  diveTo(gx, gy, alt = 22) {
    this.slewTo(gx, gy, alt);
  }

  pullToOrbit(alt = 132) {
    this.targetAlt = alt;
    this.extraTilt = 0;
  }

  isGroundMode() {
    return this.camAlt < 54;
  }

  getAltitudeLabel() {
    const km = Math.pow(this.camAlt / 11, 2.25) * 0.42;
    if (km >= 10) return `${Math.round(km).toLocaleString()} KM`;
    if (km >= 1) return `${km.toFixed(1)} KM`;
    return `${Math.round(km * 1000)} M`;
  }

  panScreenDelta(dx, dy) {
    this.autoSpin = false;
    this.targetLon = null;
    this.targetLat = null;
    // Scale pan speed smoothly by altitude so dragging feels natural BOTH in orbit AND at close-up ground level!
    const sens = (this.camAlt / PLANET_R) * 0.0042;
    const cosY = Math.cos(this.camYaw);
    const sinY = Math.sin(this.camYaw);
    const dLon = (-dx * cosY - dy * sinY) * sens / Math.max(0.32, Math.cos(this.camLat));
    const dLat = (dy * cosY - dx * sinY) * sens;
    this.camLon = (this.camLon + dLon + Math.PI * 2) % (Math.PI * 2);
    this.camLat = Math.max(-1.22, Math.min(1.22, this.camLat + dLat));
  }

  orbitDelta(dx, dy) {
    this.camYaw -= dx * 0.0065;
    this.extraTilt = Math.max(-0.32, Math.min(0.38, this.extraTilt - dy * 0.0045));
  }

  zoomByFactor(factor) {
    this.targetAlt = Math.max(10, Math.min(165, this.targetAlt / factor));
  }

  addMoveBeacon(gx, gy) {
    if (!this.ready) return;
    const { u, v } = this.gridToUV(gx, gy);
    const grp = new THREE.Group();
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(0.65, 0.92, 24),
      new THREE.MeshBasicMaterial({ color: 0x4ef57b, side: THREE.DoubleSide, transparent: true, opacity: 0.95 }),
    );
    ring.rotation.x = -Math.PI / 2;
    grp.add(ring);
    const arrow = new THREE.Mesh(
      new THREE.ConeGeometry(0.32, 0.85, 4),
      new THREE.MeshBasicMaterial({ color: 0x6eff9a, transparent: true, opacity: 0.92 }),
    );
    arrow.rotation.x = Math.PI;
    arrow.position.y = 1.9;
    grp.add(arrow);
    this._placeOnSphere(grp, u, v, 0, 0.14);
    this.fxGroup.add(grp);
    this.moveBeacons.push({ grp, ring, arrow, age: 0, life: 1.25 });
  }

  syncSnapshot(snapshot) {
    if (!this.ready || !snapshot) return;
    const sz = Math.max(4, Number(snapshot.terrain?.size || 200));
    this.worldSize = sz;
    if (this.gridGroup) this.gridGroup.visible = Boolean(this.layers.grid);

    const machines = snapshot.machines || [];
    const people = snapshot.people || [];
    const sites = snapshot.terrain?.sites || [];
    const stores = snapshot.stores || snapshot.terrain?.stores || [];
    const arcs = snapshot.arcs || [];

    const key = `${snapshot.mode}:${snapshot.day}:${sz}:${machines.length}:${people.length}:${arcs.length}:${this.layers.resources ? 1 : 0}:${this.layers.arcs ? 1 : 0}`;
    if (this._syncKey === key) return;
    this._syncKey = key;

    // Planetary-proportional 3D scale: sleek & believable from space orbit, imposing SC2 fortresses up close!
    const bScale = sz >= 160 ? 0.68 : sz >= 64 ? 0.78 : 0.88;
    const uScale = bScale * 0.92;

    // 1. Sync 3D Terran Buildings anchored perpendicular to sphere surface!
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
      const { u, v } = this.gridToUV(m.x, m.y);
      const placed = this._placeOnSphere(entry.mesh, u, v, (m.id * 0.9) % (Math.PI * 2), 0);
      entry.normal = placed.normal;
      entry.data = m;
    }
    for (const [id, entry] of this.machineMeshes) {
      if (!seenM.has(id)) {
        this.entityGroup.remove(entry.mesh);
        this.machineMeshes.delete(id);
      }
    }

    // 2. Sync 3D Terran Marines/SCVs & Cryo-Stasis Pods on the curved surface!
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
      const ang = onBldg ? (0.85 + idx * 1.1) : (idx * 2.39996);
      // Angular offset on sphere in UV space so units stand cleanly beside buildings!
      const radUv = onBldg ? (0.0055 + idx * 0.0018) : (idx === 0 ? 0 : (0.0022 + idx * 0.0012));
      const baseUv = this.gridToUV(p.x, p.y);
      const u = (baseUv.u + Math.cos(ang) * radUv + 1) % 1;
      const v = Math.max(0.05, Math.min(0.95, baseUv.v + Math.sin(ang) * radUv * 1.6));
      const placed = this._placeOnSphere(entry.mesh, u, v, (idx * 1.7 + p.x * 0.5) % (Math.PI * 2), 0);
      entry.normal = placed.normal;
      entry.data = p;
    }
    for (const [name, entry] of this.unitMeshes) {
      if (!seenU.has(name)) {
        this.entityGroup.remove(entry.mesh);
        this.unitMeshes.delete(name);
      }
    }

    // 3. Sync 3D Refractive Mineral Crystal Clusters on the sphere!
    const seenR = new Set();
    if (this.layers.resources) {
      const storeCoords = new Set();
      for (const st of stores) {
        const rk = `store:${st.id}`;
        storeCoords.add(`${st.x},${st.y}`);
        if (machineCoords.has(`${st.x},${st.y}`)) continue;
        seenR.add(rk);
        if (!this.resourceMeshes.has(rk)) {
          const mesh = this.factory.createMineralCluster('deep');
          mesh.scale.setScalar(bScale * 0.98);
          mesh.userData.pick = { type: 'site', x: st.x, y: st.y };
          this.entityGroup.add(mesh);
          this.resourceMeshes.set(rk, mesh);
        }
        const { u, v } = this.gridToUV(st.x, st.y);
        this._placeOnSphere(this.resourceMeshes.get(rk), u, v, st.id * 1.2, 0);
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
          mesh.scale.setScalar(bScale * 0.85);
          mesh.userData.pick = { type: 'site', x: s.x, y: s.y };
          this.entityGroup.add(mesh);
          this.resourceMeshes.set(rk, mesh);
        }
        const { u, v } = this.gridToUV(s.x, s.y);
        this._placeOnSphere(this.resourceMeshes.get(rk), u, v, (s.x * 1.3 + s.y * 2.1) % (Math.PI * 2), 0);
      }
    }
    for (const [rk, mesh] of this.resourceMeshes) {
      if (!seenR.has(rk)) {
        this.entityGroup.remove(mesh);
        this.resourceMeshes.delete(rk);
      }
    }

    // 4. Sync True 3D Geodesic Orbital Trade & Comms Arcs curving cleanly above the sphere!
    for (const item of this.arcLines) {
      this.fxGroup.remove(item.line, item.orb);
      item.line.geometry.dispose();
    }
    this.arcLines.length = 0;

    if (this.layers.arcs) {
      const limit = Math.min(arcs.length, 64);
      for (let i = 0; i < limit; i++) {
        const a = arcs[i];
        const uv1 = this.gridToUV(a.x1, a.y1);
        const uv2 = this.gridToUV(a.x2, a.y2);
        const n1 = this._uvToNormal(uv1.u, uv1.v);
        const n2 = this._uvToNormal(uv2.u, uv2.v);
        const dot = Math.max(-1, Math.min(1, n1.dot(n2)));
        const ang = Math.acos(dot);
        const altPeak = Math.min(14.0, 2.2 + ang * 7.5);
        const pts = [];
        const steps = 22;
        for (let s = 0; s <= steps; s++) {
          const f = s / steps;
          let dir;
          if (ang > 0.002) {
            const sinA = Math.sin(ang);
            dir = n1.clone().multiplyScalar(Math.sin((1 - f) * ang) / sinA)
              .add(n2.clone().multiplyScalar(Math.sin(f * ang) / sinA))
              .normalize();
          } else {
            dir = n1.clone();
          }
          const rad = PLANET_R + 1.4 + Math.sin(Math.PI * f) * altPeak;
          pts.push(dir.multiplyScalar(rad));
        }
        const curve = new THREE.CatmullRomCurve3(pts);
        const isE = a.kind === 'give' && a.what === 'energy';
        const isM = a.kind === 'give' && a.what !== 'energy';
        const col = isE ? 0xffd24a : isM ? 0x48e8ff : 0x72f5a8;
        const line = new THREE.Line(
          new THREE.BufferGeometry().setFromPoints(pts),
          new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.46 }),
        );
        // Sleek glowing additive energy comet (replaces chunky flat unlit polygon balls!)
        const orb = this.factory.createTradeComet(isE ? 'energy' : isM ? 'matter' : 'comms');
        this.fxGroup.add(line, orb);
        this.arcLines.push({ line, orb, curve, phase: i * 0.19 });
      }
    }
  }

  raycastScreen(clientX, clientY) {
    if (!this.ready) return null;
    const rect = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(ndc, this.camera);

    const hits = this.raycaster.intersectObjects(this.entityGroup.children, true);
    for (const h of hits) {
      let cur = h.object;
      while (cur && !cur.userData?.pick) cur = cur.parent;
      if (cur?.userData?.pick) return cur.userData.pick;
    }

    const pHits = this.raycaster.intersectObject(this.landMesh, false);
    if (pHits.length) {
      const g = this.normalToGrid(pHits[0].point);
      return { type: 'site', x: g.x, y: g.y };
    }
    return null;
  }

  screenToGrid(clientX, clientY) {
    if (!this.ready || !this.landMesh) return null;
    const rect = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(ndc, this.camera);
    const pHits = this.raycaster.intersectObject(this.landMesh, false);
    if (!pHits.length) return null;
    return this.normalToGrid(pHits[0].point);
  }

  render(dt, nowSec, snapshot, selection) {
    if (!this.ready) return;

    const rect = this.canvas.getBoundingClientRect();
    const w = Math.max(320, Math.floor(rect.width));
    const h = Math.max(240, Math.floor(rect.height));
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (this.canvas.width !== Math.floor(w * dpr) || this.canvas.height !== Math.floor(h * dpr)) {
      this.renderer.setSize(w, h, false);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
    }

    // Smoothly interpolate altitude & camera slew
    const ease = 1 - Math.exp(-dt * 6.8);
    this.camAlt += (this.targetAlt - this.camAlt) * ease;

    if (this.targetLon !== null && this.targetLat !== null) {
      let dLon = this.targetLon - this.camLon;
      while (dLon > Math.PI) dLon -= Math.PI * 2;
      while (dLon < -Math.PI) dLon += Math.PI * 2;
      const dLat = this.targetLat - this.camLat;
      this.camLon = (this.camLon + dLon * ease + Math.PI * 2) % (Math.PI * 2);
      this.camLat += dLat * ease;
      if (Math.abs(dLon) < 0.003 && Math.abs(dLat) < 0.003) {
        this.targetLon = null;
        this.targetLat = null;
      }
    } else if (this.autoSpin && this.camAlt > 60) {
      this.camLon = (this.camLon + dt * 0.045) % (Math.PI * 2);
    }

    // Smooth WASD / Arrow / Q-E RTS keyboard movement across the curved sphere!
    let kx = 0;
    let ky = 0;
    if (this.keys.has('w') || this.keys.has('arrowup')) ky += 1;
    if (this.keys.has('s') || this.keys.has('arrowdown')) ky -= 1;
    if (this.keys.has('a') || this.keys.has('arrowleft')) kx += 1;
    if (this.keys.has('d') || this.keys.has('arrowright')) kx -= 1;
    if (kx || ky) this.panScreenDelta(kx * dt * 210, ky * dt * 210);
    if (this.keys.has('q')) this.camYaw += 1.4 * dt;
    if (this.keys.has('e')) this.camYaw -= 1.4 * dt;

    // Build orthonormal tangent frame (East, North, Up) at (camLon, camLat) on the 3D sphere!
    const uCam = ((this.camLon / (Math.PI * 2)) % 1 + 1) % 1;
    const vCam = 0.5 - this.camLat / Math.PI;
    const up = this._uvToNormal(uCam, vCam);
    const surfH = Math.max(0.08, this._sampleHeightUV(uCam, vCam));
    const focusPos = up.clone().multiplyScalar(PLANET_R + surfH);

    // Local East & North tangent vectors
    const east = new THREE.Vector3().crossVectors(WORLD_UP, up);
    if (east.lengthSq() < 0.0001) east.set(1, 0, 0);
    else east.normalize();
    const north = new THREE.Vector3().crossVectors(up, east).normalize();

    // Auto-tilt from 0-deg orbital nadir (alt >= 72) smoothly down to 46-deg StarCraft II ground perspective (alt <= 28)!
    const groundBlend = Math.max(0, Math.min(1, (72 - this.camAlt) / (72 - 26)));
    const smoothGround = groundBlend * groundBlend * (3 - 2 * groundBlend);
    const tilt = Math.max(0.02, Math.min(1.12, smoothGround * 0.80 + this.extraTilt * smoothGround));

    // Back vector rotated by local compass camYaw (south when yaw=0 so north is up on screen!)
    const backDir = north.clone().multiplyScalar(-Math.cos(this.camYaw))
      .add(east.clone().multiplyScalar(Math.sin(this.camYaw)))
      .normalize();

    const camOffset = up.clone().multiplyScalar(this.camAlt * Math.cos(tilt))
      .add(backDir.clone().multiplyScalar(this.camAlt * Math.sin(tilt)));
    this.camera.position.copy(focusPos).add(camOffset);

    // Smooth camera up-vector so zero gimbal flip between orbital nadir & angled ground view!
    const camUp = north.clone().multiplyScalar(Math.cos(this.camYaw))
      .add(east.clone().multiplyScalar(-Math.sin(this.camYaw)))
      .lerp(up, smoothGround * 0.82)
      .normalize();
    this.camera.up.copy(camUp);
    this.camera.lookAt(focusPos);

    // Dynamic shadow frustum anchored tightly to the camera focus (razor-sharp SC2 shadows up close!)
    const shadowHalf = Math.max(22, Math.min(82, this.camAlt * 0.82));
    this.sun.shadow.camera.left = -shadowHalf;
    this.sun.shadow.camera.right = shadowHalf;
    this.sun.shadow.camera.top = shadowHalf;
    this.sun.shadow.camera.bottom = -shadowHalf;
    this.sun.shadow.camera.updateProjectionMatrix();
    this.sun.position.copy(focusPos).addScaledVector(this.sunDir, 110);
    this.sun.target.position.copy(focusPos);
    this.sun.target.updateMatrixWorld();

    // Distance-adaptive ground detail splatting & natural micro-normal strength:
    // High orbit = crisp satellite continents; Ground level = natural pebbles, soft sand ripples & rocky strata!
    const detailT = Math.max(0, Math.min(1, (88 - this.camAlt) / (88 - 16)));
    if (this._groundUniforms) {
      this._groundUniforms.uDetailStrength.value = 0.14 + detailT * 0.78;
    }
    if (this.landMat) {
      const ns = 0.28 + detailT * 0.62;
      this.landMat.normalScale.set(ns, ns);
    }

    // Animate 3D clouds (gently drifting + fading cleanly as you dive below the cloud deck!)
    if (this.cloudMesh && this.cloudMat) {
      this.cloudMesh.visible = Boolean(this.layers.clouds);
      this.cloudMesh.rotation.y = nowSec * 0.008;
      const cloudFade = Math.max(0, Math.min(1, (this.camAlt - 22) / 36));
      this.cloudMat.opacity = 0.56 * cloudFade;
    }

    // Animate coastal ocean specular waves
    if (this.waterMesh?.material?.normalMap) {
      this.waterMesh.material.normalMap.offset.set(nowSec * 0.012, nowSec * 0.008);
    }

    // Sync simulation state to the 3D sphere
    this.syncSnapshot(snapshot);

    // Animate all 3D Terran buildings & units on the sphere!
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
      // Glowing soft additive 3D Vespene steam & molten sparks rising radially along surface normal!
      if (this.particles.length < 90 && Math.random() < dt * 3.0 && entry.normal) {
        if (a.kind === 'deep' || a.kind === 'fire') {
          const n = entry.normal;
          const isSteam = a.kind === 'deep';
          const pm = this.factory.createParticle(isSteam);
          pm.position.copy(entry.mesh.position).addScaledVector(n, isSteam ? 2.8 : 2.1);
          this.fxGroup.add(pm);
          this.particles.push({
            mesh: pm,
            vel: n.clone().multiplyScalar(isSteam ? 1.5 : 2.1),
            age: 0,
            life: isSteam ? 1.6 : 0.85,
            isSteam,
          });
        }
      }
    }

    for (const [, entry] of this.unitMeshes) {
      const ua = entry.mesh.userData.unitAnim;
      if (!ua) continue;
      if (!ua.asleep && ua.sprite) {
        ua.sprite.position.y = Math.sin(nowSec * 2.6 + ua.phase) * 0.035;
      }
    }

    for (const item of this.arcLines) {
      const t = ((nowSec * 0.32) + item.phase) % 1;
      item.orb.position.copy(item.curve.getPoint(t));
    }

    for (let i = this.particles.length - 1; i >= 0; i--) {
      const p = this.particles[i];
      p.age += dt;
      if (p.age >= p.life) {
        this.fxGroup.remove(p.mesh);
        p.mesh.material.dispose();
        this.particles.splice(i, 1);
        continue;
      }
      p.mesh.position.addScaledVector(p.vel, dt);
      const t = p.age / p.life;
      const baseSc = p.isSteam ? (0.55 + t * 1.15) : Math.max(0.08, 0.36 * (1 - t));
      p.mesh.scale.setScalar(baseSc);
      p.mesh.material.opacity = (1 - t) * (p.isSteam ? 0.5 : 0.92);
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
      mb.arrow.position.y = 2.0 * (1 - t) + 0.3;
      mb.arrow.rotation.y += dt * 4;
    }

    // Position glowing 3D SC2 selection ring tangent to the curved sphere!
    this.selRing.visible = false;
    if (selection) {
      if (selection.type === 'agent' && this.unitMeshes.has(selection.id)) {
        const e = this.unitMeshes.get(selection.id);
        this.selRing.position.copy(e.mesh.position).addScaledVector(e.normal, 0.14);
        this.selRing.quaternion.copy(e.mesh.quaternion);
        this.selRing.scale.setScalar(0.65);
        this.selRing.visible = true;
      } else if (selection.type === 'machine' && this.machineMeshes.has(Number(selection.id))) {
        const e = this.machineMeshes.get(Number(selection.id));
        this.selRing.position.copy(e.mesh.position).addScaledVector(e.normal, 0.16);
        this.selRing.quaternion.copy(e.mesh.quaternion);
        this.selRing.scale.setScalar(1.32);
        this.selRing.visible = true;
      } else if (selection.type === 'site') {
        const { u, v } = this.gridToUV(selection.x, selection.y);
        this._placeOnSphere(this.selRing, u, v, nowSec * 0.6, 0.15);
        this.selRing.scale.setScalar(0.85);
        this.selRing.visible = true;
      }
    }

    // Render unified real-time 3D PBR Planet + StarCraft II World!
    this.renderer.render(this.scene, this.camera);

    // Project crisp segmented SC2 health bars & de-cluttered labels for front-hemisphere entities!
    this._renderOverlayHUD(w, h, dpr, selection);
  }

  _renderOverlayHUD(w, h, dpr, selection) {
    const ctx = this.overlayCtx;
    if (!ctx || !this.overlayCanvas) return;
    if (this.overlayCanvas.width !== Math.floor(w * dpr) || this.overlayCanvas.height !== Math.floor(h * dpr)) {
      this.overlayCanvas.width = Math.floor(w * dpr);
      this.overlayCanvas.height = Math.floor(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const camDir = this.camera.position.clone().normalize();
    const tmp = new THREE.Vector3();
    const project = (worldPos, normal, yOff) => {
      // Occlude back-hemisphere entities cleanly behind the planet horizon!
      if (normal && normal.dot(camDir) < 0.08) return null;
      tmp.copy(worldPos);
      if (normal) tmp.addScaledVector(normal, yOff);
      tmp.project(this.camera);
      if (tmp.z > 1) return null;
      const sx = (tmp.x * 0.5 + 0.5) * w;
      const sy = (-tmp.y * 0.5 + 0.5) * h;
      if (sx < -60 || sx > w + 60 || sy < -40 || sy > h + 40) return null;
      return { sx, sy };
    };

    const placed = [];
    const drawLabel = (sx, sy, text, color, bold, priority) => {
      if (!this.layers.labels && priority < 90) return;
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

    const closeUp = this.camAlt < 68;
    for (const [id, entry] of this.machineMeshes) {
      const m = entry.data;
      if (!m) continue;
      const isSel = selection?.type === 'machine' && Number(selection.id) === Number(id);
      const pt = project(entry.mesh.position, entry.normal, m.kind === 'deep' || m.kind === 'wind' ? 3.8 : 2.9);
      if (!pt) continue;
      const bw = closeUp ? 42 : 28;
      const bx = pt.sx - bw * 0.5;
      const by = pt.sy - 13;
      const pct = Math.max(0.1, Math.min(1, (m.strength || 1) / 3.0));
      ctx.fillStyle = '#040a0f';
      ctx.fillRect(bx - 1, by - 1, bw + 2, 6.5);
      ctx.fillStyle = m.kind === 'deep' ? '#4ef2ff' : '#52f588';
      ctx.fillRect(bx, by, bw * pct, 4.5);
      if (closeUp) {
        ctx.fillStyle = 'rgba(4, 10, 15, 0.65)';
        for (let s = 1; s < 6; s++) ctx.fillRect(bx + (bw * s) / 6, by, 1, 4.5);
      }
      drawLabel(pt.sx, pt.sy + 3, `${(m.kind || 'SITE').toUpperCase()} #${m.id}`, isSel ? '#6eff9a' : '#9ef3ff', true, isSel ? 110 : 75);
    }

    for (const [name, entry] of this.unitMeshes) {
      const p = entry.data;
      if (!p) continue;
      const isSel = selection?.type === 'agent' && selection.id === name;
      const pt = project(entry.mesh.position, entry.normal, p.awake ? 1.85 : 1.15);
      if (!pt) continue;
      const ePct = Math.max(0, Math.min(1, (p.energy || 0) / 50));
      if (isSel || p.possessed || closeUp || ePct < 0.35) {
        const bw = closeUp ? 28 : 18;
        const bx = pt.sx - bw * 0.5;
        const by = pt.sy - 11;
        ctx.fillStyle = '#040a0f';
        ctx.fillRect(bx - 1, by - 1, bw + 2, 5);
        ctx.fillStyle = ePct > 0.5 ? '#4ef57b' : ePct > 0.25 ? '#ffca44' : '#ff4d4d';
        ctx.fillRect(bx, by, bw * ePct, 3);
      }
      if (isSel || p.possessed || !p.awake || closeUp) {
        const label = p.possessed ? `★ ${name}` : !p.awake ? `⚠ ${name}` : name;
        const col = p.possessed ? '#ffe066' : !p.awake ? '#ffb347' : getFactionSkin(p.model).color;
        drawLabel(pt.sx, pt.sy + 3, label, col, isSel || p.possessed, isSel ? 115 : p.possessed ? 95 : 40);
      }
    }
  }
}
