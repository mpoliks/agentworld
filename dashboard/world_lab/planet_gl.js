// WORLD LAB · AAA WebGL GPU Planetary Engine
// Analytic ray-sphere fragment shader at full Retina resolution with:
//   - 2K seamless satellite albedo texture
//   - Tangent-space Sobel normal map + Blinn-Phong ocean specular glint
//   - Animated drifting cyclone cloud layer + cast cloud shadows
//   - Physical Rayleigh/Mie atmospheric corona + golden twilight terminator
//   - Dynamic live colony city-lights & glowing cyan Vespene aquifer fissures
//   - Deep-space volumetric cosmic nebula & multi-layer starfield
//   - Synced 2D Surface tactical projection mode

const VERT_SRC = `
attribute vec2 aPos;
varying vec2 vUv;
void main() {
  vUv = aPos * 0.5 + 0.5;
  gl_Position = vec4(aPos, 0.0, 1.0);
}
`;

const FRAG_SRC = `
precision highp float;

varying vec2 vUv;

uniform vec2 uRes;
uniform vec2 uCenter;
uniform float uRadius;
uniform float uRotLon;
uniform float uRotLat;
uniform float uTime;
uniform float uSeedOffset;
uniform int uMode;          // 0 = 3D Globe, 1 = 2D Surface
uniform vec4 uFlatRect;     // x, y, w, h in pixels (top-left origin)
uniform float uGridOn;
uniform float uCloudsOn;
uniform float uNightLights;
uniform float uWorldSize;
uniform float uZoom;

uniform sampler2D uAlbedo;
uniform sampler2D uNormalSpec;
uniform sampler2D uClouds;
uniform sampler2D uOverlay; // R=colony warm light, G=aquifer cyan glow, B=territory pulse

const float PI = 3.14159265359;
const float TWO_PI = 6.28318530718;

float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float vnoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
    mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
    u.y
  );
}

float fbm(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  for (int i = 0; i < 4; i++) {
    v += a * vnoise(p);
    p *= 2.03;
    a *= 0.5;
  }
  return v;
}

// Deep-space cosmic nebula + crisp multi-layer starfield
vec3 renderSpace(vec2 fragPx) {
  vec2 uv = fragPx / uRes;
  vec2 p = (fragPx - uCenter) / max(uRes.x, uRes.y);
  // Subtle deep cosmic dust nebula (cyan-teal & distant amber-violet)
  float n1 = fbm(p * 3.1 + vec2(1.7, 0.9) + vec2(uRotLon * 0.05, uRotLat * 0.05));
  float n2 = fbm(p * 6.4 + vec2(-2.3, 3.1) + vec2(uRotLon * 0.08, uRotLat * 0.08));
  vec3 col = vec3(0.008, 0.016, 0.028);
  col += vec3(0.015, 0.058, 0.082) * smoothstep(0.35, 0.85, n1) * 0.85;
  col += vec3(0.055, 0.032, 0.048) * smoothstep(0.48, 0.92, n2) * 0.55;

  // 2 crisp star layers with subtle parallax & twinkle
  vec2 s1 = floor(fragPx * 0.42 + vec2(uRotLon * 24.0, -uRotLat * 24.0));
  float r1 = hash21(s1);
  if (r1 > 0.9962) {
    float tw = 0.65 + 0.35 * sin(uTime * 1.9 + r1 * 180.0);
    float bright = smoothstep(0.9962, 0.9999, r1) * tw;
    vec3 tint = mix(vec3(0.76, 0.91, 1.0), vec3(1.0, 0.88, 0.72), fract(r1 * 73.1));
    col += tint * bright * 0.95;
  }
  vec2 s2 = floor(fragPx * 0.22 + vec2(uRotLon * 48.0, -uRotLat * 48.0));
  float r2 = hash21(s2 + 19.7);
  if (r2 > 0.9975) {
    float tw = 0.7 + 0.3 * sin(uTime * 1.2 + r2 * 90.0);
    col += vec3(0.62, 0.86, 1.0) * smoothstep(0.9975, 1.0, r2) * tw * 0.6;
  }
  return col;
}

void main() {
  // Convert to top-left pixel coordinates matching Canvas2D exactly
  vec2 fragPx = vec2(vUv.x * uRes.x, (1.0 - vUv.y) * uRes.y);
  vec3 spaceCol = renderSpace(fragPx);

  // ==================== 2D TACTICAL SURFACE MODE ====================
  if (uMode == 1) {
    vec2 rel = (fragPx - uFlatRect.xy) / uFlatRect.zw;
    if (rel.x < 0.0 || rel.x > 1.0 || rel.y < 0.0 || rel.y > 1.0) {
      // Subtle cyan frame glow outside tactical map bounds
      vec2 dEdge = max(max(-rel, rel - 1.0), 0.0) * uFlatRect.zw;
      float edgeDist = length(dEdge);
      float frameGlow = exp(-edgeDist * 0.09) * 0.26;
      gl_FragColor = vec4(spaceCol + vec3(0.15, 0.72, 0.88) * frameGlow, 1.0);
      return;
    }

    // Map playable band [0.11 .. 0.89] vertically matching globe gridToLonLat
    vec2 texUv = vec2(fract(rel.x + uSeedOffset), 0.11 + rel.y * 0.78);
    vec2 ovUv = vec2(rel.x, rel.y);

    vec3 albedo = texture2D(uAlbedo, texUv).rgb;
    vec4 ns = texture2D(uNormalSpec, texUv);
    float water = ns.a;
    vec3 tNorm = normalize(mix(ns.xyz * 2.0 - 1.0, vec3(0.0, 0.0, 1.0), smoothstep(0.15, 0.65, water)));

    // High-frequency procedural StarCraft Mar Sara rocky ground micro-detail at tactical ground zoom!
    float detailBlend = smoothstep(1.4, 5.5, uZoom) * (1.0 - water * 0.85);
    vec2 microP = rel * uWorldSize * 2.6;
    if (detailBlend > 0.01) {
      float g1 = fbm(microP);
      float g2 = fbm(microP * 3.7 + vec2(4.2, -1.9));
      float cracks = 1.0 - abs(vnoise(microP * 1.9 + vec2(g1 * 1.4)) * 2.0 - 1.0);
      float strata = smoothstep(0.42, 0.78, g1) * 0.16 - 0.08;
      float grit = (g2 - 0.5) * 0.18;
      float crackDark = smoothstep(0.84, 0.98, cracks) * 0.16;
      // Micro normal bump from procedural terrain height gradient
      float dx = fbm(microP + vec2(0.08, 0.0)) - g1;
      float dy = fbm(microP + vec2(0.0, 0.08)) - g1;
      tNorm = normalize(tNorm + vec3(-dx, -dy, 0.0) * (2.6 * detailBlend));
      albedo = albedo * (1.0 + (strata + grit - crackDark) * detailBlend);
    }

    // Rich sunlit Mar Sara / Badlands ground key light + micro-normal relief
    vec3 sunDir = normalize(vec3(-0.56, -0.44, 0.70));
    float ndl = max(0.0, dot(tNorm, sunDir));
    vec3 baseCol = mix(albedo * vec3(1.14, 1.06, 0.98), albedo * vec3(0.74, 0.90, 1.08), water);
    vec3 lit = baseCol * (0.44 + 0.88 * ndl);

    // Subtle ocean ripple sheen
    vec3 halfVec = normalize(sunDir + vec3(0.0, 0.0, 1.0));
    float spec = pow(max(0.0, dot(tNorm, halfVec)), 48.0) * water * 0.44;
    lit += vec3(0.55, 0.88, 1.0) * spec;

    // Dynamic Vespene aquifer glow & colony light pools
    vec3 ov = texture2D(uOverlay, ovUv).rgb;
    lit += vec3(0.08, 0.92, 0.98) * ov.g * (0.52 + 0.15 * sin(uTime * 2.4));
    lit += vec3(1.0, 0.74, 0.26) * ov.r * 0.42;
    lit += vec3(0.16, 0.82, 1.0) * ov.b * 0.20;

    // Drifting clouds fade out softly as you dive down below the cloud deck!
    float cloudDeckFade = 1.0 - smoothstep(3.0, 7.5, uZoom);
    if (uCloudsOn > 0.5 && cloudDeckFade > 0.01) {
      vec2 cUv = vec2(fract(texUv.x - uTime * 0.0022), texUv.y);
      vec2 shUv = vec2(fract(cUv.x + 0.0045), clamp(cUv.y + 0.0055, 0.0, 1.0));
      float sh = texture2D(uClouds, shUv).r;
      float cl = texture2D(uClouds, cUv).r;
      lit *= (1.0 - sh * 0.26 * cloudDeckFade);
      lit = mix(lit, vec3(0.92, 0.96, 1.0), cl * 0.30 * cloudDeckFade);
    }

    // Crisp adaptive tactical sector grid lines
    if (uGridOn > 0.5) {
      float stepCount = uZoom > 4.0 ? min(uWorldSize, 128.0) : min(uWorldSize, 40.0);
      vec2 pxStep = stepCount / max(uFlatRect.zw, vec2(1.0));
      vec2 g = abs(fract(rel * stepCount - 0.5) - 0.5) / max(pxStep, vec2(0.0001));
      float line = 1.0 - min(min(g.x, g.y), 1.0);
      lit = mix(lit, vec3(0.32, 0.90, 1.0), line * (uZoom > 4.0 ? 0.10 : 0.15));
    }

    gl_FragColor = vec4(lit, 1.0);
    return;
  }

  // ==================== 3D INSCRIBED GLOBE MODE ====================
  vec2 d = (fragPx - uCenter) / uRadius;
  float r2 = dot(d, d);
  float r = sqrt(r2);

  // Sun direction: dramatic 3/4 orbital key light from upper-left-front
  vec3 sunDir = normalize(vec3(-0.62, -0.34, 0.71));

  // Outer Rayleigh + Mie atmospheric corona outside sphere
  if (r2 >= 1.0) {
    float distOut = r - 1.0;
    float sunSide = smoothstep(-0.35, 0.85, dot(normalize(vec3(d, 0.18)), sunDir));
    float rayleigh = exp(-distOut * 11.5) * (0.48 + 0.52 * sunSide);
    float mie = exp(-distOut * 4.2) * (0.14 + 0.24 * sunSide);
    vec3 atmoCol = vec3(0.18, 0.78, 1.0) * rayleigh + vec3(0.10, 0.42, 0.78) * mie;
    // Warm subtle solar crescent bloom on sunlit outer horizon
    float sunCrescent = pow(max(0.0, dot(normalize(d), normalize(sunDir.xy))), 5.0);
    atmoCol += vec3(0.45, 0.86, 1.0) * exp(-distOut * 16.0) * sunCrescent * 0.35;
    gl_FragColor = vec4(spaceCol + atmoCol, 1.0);
    return;
  }

  // Analytic exact unit sphere normal in camera view space
  float nz = sqrt(max(0.0, 1.0 - r2));
  vec3 viewN = vec3(d.x, d.y, nz);
  vec3 viewDir = vec3(0.0, 0.0, 1.0);

  // Inverse pitch rotation around X axis matching globe.js projectGrid()
  float cosP = cos(-uRotLat);
  float sinP = sin(-uRotLat);
  vec3 worldN = vec3(
    viewN.x,
    viewN.y * cosP - viewN.z * sinP,
    viewN.y * sinP + viewN.z * cosP
  );

  // Spherical coordinates matching gridToLonLat exactly
  float lon = atan(worldN.x, worldN.z) - uRotLon;
  float lat = asin(clamp(-worldN.y, -1.0, 1.0));

  float uGrid = fract(lon / TWO_PI + 0.5);
  float vGrid = clamp(0.5 - lat / (PI * 0.78), 0.0, 1.0);

  float uTex = fract(uGrid + uSeedOffset);
  float vTex = clamp(0.5 - lat / PI, 0.001, 0.999);

  // Sample 2K PBR textures
  vec3 albedo = texture2D(uAlbedo, vec2(uTex, vTex)).rgb;
  vec4 ns = texture2D(uNormalSpec, vec2(uTex, vTex));
  float water = ns.a;
  // Keep ocean surface glass-smooth while preserving crisp mountain/canyon normal relief on land
  vec3 tNorm = normalize(mix(ns.xyz * 2.0 - 1.0, vec3(0.0, 0.0, 1.0), smoothstep(0.15, 0.65, water)));

  // Build world-to-camera tangent frame (T = East, B = South, N = viewN)
  vec3 northPoleView = vec3(0.0, -cosP, -sinP);
  vec3 T = normalize(cross(northPoleView, viewN));
  vec3 B = normalize(cross(viewN, T));
  vec3 bumpN = normalize(T * (tNorm.x * 0.82) + B * (tNorm.y * 0.82) + viewN * tNorm.z);

  // Macro terminator vs micro normal-mapped relief
  float macroDot = dot(viewN, sunDir);
  float microDot = dot(bumpN, sunDir);

  // Smooth sunlit-to-twilight curve: rich sunlit continents, atmospheric twilight, readable night hemisphere
  float dayMask = smoothstep(-0.24, 0.22, macroDot);
  float diffuse = max(0.0, microDot) * (0.28 + 0.72 * dayMask);

  // Golden-amber atmospheric twilight scattering along the terminator
  float twilight = exp(-pow((macroDot + 0.04) * 4.8, 2.0));
  vec3 twilightCol = vec3(1.0, 0.42, 0.14) * twilight * 0.26 * (1.0 - water * 0.55);

  // Rich terracotta & olive daylight exposure on land; deep velvety sapphire-midnight oceans
  vec3 baseAlbedo = mix(albedo * vec3(1.16, 1.08, 1.02), albedo * vec3(0.76, 0.90, 1.08), water);
  vec3 ambient = baseAlbedo * mix(vec3(0.10, 0.16, 0.24), vec3(0.24, 0.28, 0.32), dayMask);
  vec3 col = ambient + baseAlbedo * diffuse * 1.38 + twilightCol;

  // Focused Blinn-Phong solar ocean glint strictly on calm water (zero plastic shoreline wash!)
  vec3 halfVec = normalize(sunDir + viewDir);
  float specTight = pow(max(0.0, dot(viewN, halfVec)), 72.0) * water * dayMask;
  float specBroad = pow(max(0.0, dot(viewN, halfVec)), 16.0) * water * dayMask;
  col += vec3(0.86, 0.96, 1.0) * specTight * 0.62 + vec3(0.18, 0.56, 0.80) * specBroad * 0.10;

  // Dynamic live simulation overlay (Vespene cyan aquifers + powered colony city-lights!)
  if (abs(lat) < PI * 0.42) {
    vec3 ov = texture2D(uOverlay, vec2(uGrid, vGrid)).rgb;
    float nightBoost = mix(1.65, 0.52, dayMask) * uNightLights;
    // Glowing cyan Vespene aquifer beds
    float aqPulse = 0.82 + 0.18 * sin(uTime * 2.5 + uGrid * 18.0);
    col += vec3(0.06, 0.95, 1.0) * ov.g * aqPulse * mix(0.95, 0.55, dayMask);
    // Warm amber/gold colony outpost city lights (blazing on night hemisphere!)
    col += vec3(1.0, 0.74, 0.28) * ov.r * nightBoost;
    // Subtle cyan logistics territory halo around regional hubs
    col += vec3(0.18, 0.84, 1.0) * ov.b * 0.26;
  }

  // Animated swirling cyclone cloud layer + offset cast shadows on crust!
  if (uCloudsOn > 0.5) {
    vec2 cUv = vec2(fract(uTex - uTime * 0.0038), vTex);
    // Project slight shadow offset away from sun onto the planet surface
    vec2 shUv = vec2(fract(cUv.x + 0.0042), clamp(cUv.y + 0.0032, 0.001, 0.999));
    float shadow = texture2D(uClouds, shUv).r * dayMask;
    col *= (1.0 - shadow * 0.34);

    float cl = texture2D(uClouds, cUv).r;
    float clLit = smoothstep(-0.20, 0.35, macroDot);
    vec3 cloudCol = mix(vec3(0.10, 0.19, 0.30), vec3(0.94, 0.97, 1.0), clLit);
    cloudCol += vec3(1.0, 0.56, 0.28) * twilight * 0.35;
    col = mix(col, cloudCol, cl * 0.56);
  }

  // Physical inner atmospheric Fresnel airmass haze at the planetary limb
  float fresnel = pow(1.0 - nz, 3.1);
  float limbSun = 0.34 + 0.66 * smoothstep(-0.25, 0.65, macroDot);
  vec3 atmoRim = mix(vec3(0.08, 0.42, 0.72), vec3(0.32, 0.88, 1.0), limbSun);
  col = mix(col, atmoRim, fresnel * 0.68);
  col += vec3(0.38, 0.92, 1.0) * pow(1.0 - nz, 6.5) * limbSun * 0.55;

  // Anti-aliased X-COM tactical lat/lon graticule on globe
  if (uGridOn > 0.5) {
    float lonDeg = fract((lon / TWO_PI) * 12.0);
    float latDeg = fract((lat / PI) * 6.0 + 0.5);
    float gLon = smoothstep(0.012, 0.0, min(lonDeg, 1.0 - lonDeg));
    float gLat = smoothstep(0.015, 0.0, min(latDeg, 1.0 - latDeg));
    float gridMask = max(gLon * (1.0 - smoothstep(1.25, 1.48, abs(lat))), gLat);
    col = mix(col, vec3(0.36, 0.92, 1.0), gridMask * 0.15 * (0.4 + 0.6 * nz));
  }

  // Subtle holographic orbital scanline sweep
  float scanPos = fract(uTime * 0.09);
  float scanY = 0.5 + d.y * 0.5;
  float scanBand = smoothstep(0.04, 0.0, abs(scanY - scanPos)) * step(scanY, scanPos);
  col += vec3(0.24, 0.88, 1.0) * scanBand * 0.09;

  // Crisp anti-aliased sphere outer edge blend against outer corona
  float edgeAA = smoothstep(1.0, 0.992, r);
  vec3 outerGlow = spaceCol + vec3(0.22, 0.82, 1.0) * 0.52;
  col = mix(outerGlow, col, edgeAA);

  // Subtle cinematic filmic contrast curve (punchy highlights, rich darks)
  col = pow(max(col, 0.0), vec3(0.96));
  gl_FragColor = vec4(col, 1.0);
}
`;

function compileShader(gl, type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    console.error('WORLD LAB WebGL shader error:', gl.getShaderInfoLog(sh));
    gl.deleteShader(sh);
    return null;
  }
  return sh;
}

export class PlanetWebGLRenderer {
  constructor(canvas) {
    this.canvas = canvas;
    this.gl = null;
    this.ready = false;
    this.texturesLoaded = 0;

    // Offscreen 256x128 dynamic overlay canvas (R=colony lights, G=aquifer glow, B=territory)
    this._ovCanvas = document.createElement('canvas');
    this._ovCanvas.width = 256;
    this._ovCanvas.height = 128;
    this._ovCtx = this._ovCanvas.getContext('2d');
    this._ovKey = '';

    this._initGL();
  }

  _initGL() {
    if (!this.canvas) return;
    const gl = this.canvas.getContext('webgl', {
      alpha: false,
      antialias: true,
      powerPreference: 'high-performance',
      preserveDrawingBuffer: false,
    });
    if (!gl) return;
    this.gl = gl;

    // Enable fwidth derivative extension for crisp 2D grid lines
    gl.getExtension('OES_standard_derivatives');

    const vs = compileShader(gl, gl.VERTEX_SHADER, VERT_SRC);
    const fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAG_SRC);
    if (!vs || !fs) return;

    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      console.warn('WORLD LAB WebGL link error:', gl.getProgramInfoLog(prog));
      return;
    }
    this.prog = prog;

    // Full-screen quad
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'aPos');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    // Cache uniform locations
    this.u = {};
    for (const name of [
      'uRes', 'uCenter', 'uRadius', 'uRotLon', 'uRotLat', 'uTime', 'uSeedOffset',
      'uMode', 'uFlatRect', 'uGridOn', 'uCloudsOn', 'uNightLights', 'uWorldSize', 'uZoom',
      'uAlbedo', 'uNormalSpec', 'uClouds', 'uOverlay',
    ]) {
      this.u[name] = gl.getUniformLocation(prog, name);
    }

    // Create 4 GPU texture units
    this.texAlbedo = this._makeTex(0, [68, 86, 98, 255]);
    this.texNormal = this._makeTex(1, [128, 128, 255, 0]);
    this.texClouds = this._makeTex(2, [0, 0, 0, 255]);
    this.texOverlay = this._makeTex(3, [0, 0, 0, 255]);

    this._loadImageTex(this.texAlbedo, '/world_lab/assets/planet/albedo.jpg', true);
    this._loadImageTex(this.texNormal, '/world_lab/assets/planet/normal_spec.png', true);
    this._loadImageTex(this.texClouds, '/world_lab/assets/planet/clouds.jpg', true);

    this.ready = true;
    if (typeof document !== 'undefined' && document.body) {
      document.body.dataset.renderer = 'webgl';
    }
  }

  _makeTex(unit, fallbackRgba) {
    const gl = this.gl;
    const tex = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(fallbackRgba));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    return tex;
  }

  _loadImageTex(tex, url, repeatX) {
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => {
      const gl = this.gl;
      if (!gl) return;
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, repeatX ? gl.REPEAT : gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      this.texturesLoaded++;
    };
    img.src = url;
  }

  updateOverlay(snapshot, worldSize, showAquifers) {
    if (!this.ready || !snapshot) return;
    const machines = snapshot.machines || [];
    const stores = snapshot.stores || snapshot.terrain?.stores || [];
    const people = snapshot.people || [];
    const key = `${snapshot.day}:${worldSize}:${machines.length}:${stores.length}:${showAquifers ? 1 : 0}`;
    if (this._ovKey === key) return;
    this._ovKey = key;

    const ctx = this._ovCtx;
    const W = this._ovCanvas.width;
    const H = this._ovCanvas.height;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = 'lighter';

    const inv = 1 / Math.max(1, worldSize);
    const drawRadial = (gx, gy, radiusPx, r, g, b, alpha) => {
      const cx = ((gx + 0.5) * inv) * W;
      const cy = ((gy + 0.5) * inv) * H;
      const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, radiusPx);
      grad.addColorStop(0, `rgba(${r},${g},${b},${alpha})`);
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, radiusPx, 0, Math.PI * 2);
      ctx.fill();
    };

    // Green channel: glowing cyan Vespene aquifer beds
    if (showAquifers) {
      for (let i = 0; i < stores.length; i++) {
        const st = stores[i];
        const intensity = Math.max(0.25, Math.min(1.0, (st.pct || 80) / 100));
        drawRadial(st.x, st.y, 14, 0, 255, 0, (0.65 * intensity).toFixed(2));
      }
    }

    // Red channel: powered colony city lights (machines & settlements) + Blue channel: regional hub territory
    for (let i = 0; i < machines.length; i++) {
      const m = machines[i];
      const rad = m.kind === 'deep' ? 12 : 8.5;
      drawRadial(m.x, m.y, rad, 255, 0, 0, 0.85);
      if (m.kind === 'deep' || (m.builders && m.builders.length >= 2)) {
        drawRadial(m.x, m.y, 18, 0, 0, 255, 0.42);
      }
    }

    // Subtle city-light pinpricks for awake colonist camps
    for (let i = 0; i < people.length; i++) {
      const p = people[i];
      if (!p.alive || !p.awake) continue;
      drawRadial(p.x, p.y, 3.8, 255, 0, 0, 0.24);
    }

    ctx.globalCompositeOperation = 'source-over';
    const gl = this.gl;
    gl.activeTexture(gl.TEXTURE3);
    gl.bindTexture(gl.TEXTURE_2D, this.texOverlay);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this._ovCanvas);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  }

  render(opts) {
    if (!this.ready) return false;
    const gl = this.gl;
    const {
      width, height, dpr,
      center, radius,
      rotLon, rotLat,
      nowSec, seed,
      viewMode, flatBounds,
      layers, worldSize,
    } = opts;

    const pw = Math.floor(width * dpr);
    const ph = Math.floor(height * dpr);
    if (this.canvas.width !== pw || this.canvas.height !== ph) {
      this.canvas.width = pw;
      this.canvas.height = ph;
    }

    gl.viewport(0, 0, pw, ph);
    gl.useProgram(this.prog);

    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.texAlbedo);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.texNormal);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.texClouds);
    gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, this.texOverlay);

    gl.uniform1i(this.u.uAlbedo, 0);
    gl.uniform1i(this.u.uNormalSpec, 1);
    gl.uniform1i(this.u.uClouds, 2);
    gl.uniform1i(this.u.uOverlay, 3);

    gl.uniform2f(this.u.uRes, pw, ph);
    gl.uniform2f(this.u.uCenter, center.x * dpr, center.y * dpr);
    gl.uniform1f(this.u.uRadius, radius * dpr);
    gl.uniform1f(this.u.uRotLon, rotLon);
    gl.uniform1f(this.u.uRotLat, rotLat);
    gl.uniform1f(this.u.uTime, nowSec);
    // Deterministic subtle planetary longitude phase per seed
    const seedPhase = (((Number(seed || 1701) * 2654435761) >>> 0) % 1000) / 1000;
    gl.uniform1f(this.u.uSeedOffset, seedPhase * 0.25);
    gl.uniform1i(this.u.uMode, viewMode === 'flat' ? 1 : 0);
    gl.uniform4f(
      this.u.uFlatRect,
      flatBounds.x * dpr,
      flatBounds.y * dpr,
      flatBounds.w * dpr,
      flatBounds.h * dpr,
    );
    gl.uniform1f(this.u.uGridOn, layers.grid ? 1.0 : 0.0);
    gl.uniform1f(this.u.uCloudsOn, layers.clouds !== false ? 1.0 : 0.0);
    gl.uniform1f(this.u.uNightLights, 1.0);
    gl.uniform1f(this.u.uWorldSize, Math.max(4, Number(worldSize || 64)));
    gl.uniform1f(this.u.uZoom, Math.max(0.5, Number(opts.zoom || 1.0)));

    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    return true;
  }
}
