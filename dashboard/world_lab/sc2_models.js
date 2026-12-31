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
