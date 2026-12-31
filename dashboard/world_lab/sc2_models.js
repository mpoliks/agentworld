// WORLD LAB · StarCraft II 3D PBR Procedural Asset Factory
// Multi-part metallic PBR 3D Terran structures, articulated CMC power-armor units,
// cryo-stasis pods, and faceted refractive mineral crystal fields with live animations.

import * as THREE from './vendor/three.module.min.js';
import { resolveFactionKey } from './sprites.js';

const FACTION_PALETTE = {
  deepseek41:   { armor: 0xe24444, trim: 0x6a7886, visor: 0xffc43a }, // Crimson Vanguard
  qwen4:        { armor: 0x3ca4ec, trim: 0x64788c, visor: 0x76f6ff }, // Azure Syndicate
  inkling2mini: { armor: 0xf0ba38, trim: 0x68727c, visor: 0xffb830 }, // Gold Prospector SCV
  gptoss120b:   { armor: 0x828cd0, trim: 0x5c6678, visor: 0xffaa38 }, // Slate-Indigo Drifter
  gemma4:       { armor: 0x54ba6e, trim: 0x586e60, visor: 0x68ff90 }, // Emerald Recon
  kimi31pro:    { armor: 0x525a68, trim: 0xd99666, visor: 0x68f4ff }, // Obsidian & Bronze Archon
};

function makeMetalPanelTexture() {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#9aa6b2';
  ctx.fillRect(0, 0, 256, 256);

  // Brushed directional metallic grain (bright SC2 painted titanium/steel base)
  for (let y = 0; y < 256; y += 2) {
    const v = 148 + Math.floor(Math.sin(y * 0.7) * 8 + (Math.random() - 0.5) * 14);
    ctx.fillStyle = `rgb(${v},${v + 5},${v + 10})`;
    ctx.fillRect(0, y, 256, 2);
  }
  // Armored plate seams & rivets
  ctx.strokeStyle = 'rgba(18, 24, 30, 0.72)';
  ctx.lineWidth = 3;
  ctx.strokeRect(4, 4, 120, 120);
  ctx.strokeRect(132, 4, 120, 120);
  ctx.strokeRect(4, 132, 120, 120);
  ctx.strokeRect(132, 132, 120, 120);

  ctx.strokeStyle = 'rgba(195, 215, 230, 0.28)';
  ctx.lineWidth = 1.5;
  ctx.strokeRect(7, 7, 114, 114);
  ctx.strokeRect(135, 7, 114, 114);
  ctx.strokeRect(7, 135, 114, 114);
  ctx.strokeRect(135, 135, 114, 114);

  // Weathering grime + rivets
  ctx.fillStyle = 'rgba(30, 24, 20, 0.35)';
  for (let i = 0; i < 40; i++) {
    ctx.fillRect(Math.random() * 256, Math.random() * 256, 4 + Math.random() * 14, 2 + Math.random() * 8);
  }
  for (const [rx, ry] of [[14, 14], [114, 14], [14, 114], [114, 114], [142, 14], [242, 14], [142, 114], [242, 114], [14, 142], [114, 142], [142, 142], [242, 142]]) {
    ctx.fillStyle = '#202830';
    ctx.beginPath(); ctx.arc(rx, ry, 3, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#9aaab8';
    ctx.beginPath(); ctx.arc(rx - 0.8, ry - 0.8, 1.5, 0, Math.PI * 2); ctx.fill();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeHazardTexture() {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 64;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#d8a220';
  ctx.fillRect(0, 0, 256, 64);
  ctx.fillStyle = '#1d2126';
  for (let x = -64; x < 320; x += 36) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x + 18, 0);
    ctx.lineTo(x - 14, 64);
    ctx.lineTo(x - 32, 64);
    ctx.closePath();
    ctx.fill();
  }
  // Subtle grime over stripes
  ctx.fillStyle = 'rgba(20, 18, 15, 0.26)';
  ctx.fillRect(0, 0, 256, 64);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(4, 1);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeSolarTexture() {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#102846';
  ctx.fillRect(0, 0, 256, 256);
  ctx.strokeStyle = '#3b7cb8';
  ctx.lineWidth = 2;
  for (let i = 0; i <= 256; i += 32) {
    ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, 256); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(256, i); ctx.stroke();
  }
  ctx.strokeStyle = 'rgba(130, 210, 255, 0.35)';
  ctx.lineWidth = 1;
  for (let i = 16; i < 256; i += 32) {
    ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, 256); ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export class SC2AssetFactory {
  constructor() {
    this.metalTex = makeMetalPanelTexture();
    this.hazardTex = makeHazardTexture();
    this.solarTex = makeSolarTexture();

    this.mats = {
      steel: new THREE.MeshStandardMaterial({ map: this.metalTex, color: 0xc2d0dc, metalness: 0.36, roughness: 0.42, envMapIntensity: 1.5 }),
      darkSteel: new THREE.MeshStandardMaterial({ map: this.metalTex, color: 0x7c8a98, metalness: 0.42, roughness: 0.46, envMapIntensity: 1.4 }),
      concrete: new THREE.MeshStandardMaterial({ map: this.metalTex, color: 0x8e969e, metalness: 0.14, roughness: 0.78 }),
      rustSteel: new THREE.MeshStandardMaterial({ map: this.metalTex, color: 0xa68674, metalness: 0.34, roughness: 0.52, envMapIntensity: 1.3 }),
      brass: new THREE.MeshStandardMaterial({ color: 0xd9ae5c, metalness: 0.58, roughness: 0.32, envMapIntensity: 1.6 }),
      hazard: new THREE.MeshStandardMaterial({ map: this.hazardTex, metalness: 0.18, roughness: 0.52 }),
      solar: new THREE.MeshStandardMaterial({ map: this.solarTex, color: 0x7ec0ff, metalness: 0.55, roughness: 0.22, envMapIntensity: 1.6 }),
      cyanGlow: new THREE.MeshStandardMaterial({
        color: 0x62f8ff, emissive: 0x26ecff, emissiveIntensity: 2.2, metalness: 0.08, roughness: 0.15, transparent: true, opacity: 0.94,
      }),
      orangeGlow: new THREE.MeshStandardMaterial({
        color: 0xffb848, emissive: 0xff6218, emissiveIntensity: 2.6, roughness: 0.2,
      }),
      redBeacon: new THREE.MeshStandardMaterial({
        color: 0xff5252, emissive: 0xff2828, emissiveIntensity: 2.4, roughness: 0.2,
      }),
      amberGlass: new THREE.MeshPhysicalMaterial({
        color: 0x8cecff, emissive: 0x2c7c9a, emissiveIntensity: 0.65,
        metalness: 0.08, roughness: 0.12, transparent: true, opacity: 0.72,
      }),
      rock: new THREE.MeshStandardMaterial({ color: 0x6a605a, metalness: 0.06, roughness: 0.88, flatShading: true }),
      radarCone: new THREE.MeshBasicMaterial({
        color: 0x48efff, transparent: true, opacity: 0.18, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending,
      }),
    };

    this.factionMats = {};
    for (const [k, p] of Object.entries(FACTION_PALETTE)) {
      this.factionMats[k] = {
        armor: new THREE.MeshStandardMaterial({ map: this.metalTex, color: p.armor, metalness: 0.34, roughness: 0.38, envMapIntensity: 1.4 }),
        trim: new THREE.MeshStandardMaterial({ color: p.trim, metalness: 0.44, roughness: 0.42, envMapIntensity: 1.35 }),
        visor: new THREE.MeshStandardMaterial({ color: p.visor, emissive: p.visor, emissiveIntensity: 2.5, roughness: 0.15 }),
      };
    }

    this.crystalMats = {
      mineral: new THREE.MeshPhysicalMaterial({
        color: 0x46d8ff, emissive: 0x0e6a9c, emissiveIntensity: 0.75, metalness: 0.15, roughness: 0.12, flatShading: true, transparent: true, opacity: 0.92,
      }),
      copper: new THREE.MeshPhysicalMaterial({
        color: 0xff9d42, emissive: 0x8f3808, emissiveIntensity: 0.65, metalness: 0.28, roughness: 0.16, flatShading: true, transparent: true, opacity: 0.94,
      }),
      salt: new THREE.MeshPhysicalMaterial({
        color: 0xe6f4ff, emissive: 0x5c7c92, emissiveIntensity: 0.35, metalness: 0.08, roughness: 0.18, flatShading: true, transparent: true, opacity: 0.90,
      }),
      deep: new THREE.MeshPhysicalMaterial({
        color: 0x3affc8, emissive: 0x0a9470, emissiveIntensity: 1.15, metalness: 0.1, roughness: 0.1, flatShading: true, transparent: true, opacity: 0.92,
      }),
    };
  }

  _shadow(mesh, cast = true, recv = true) {
    mesh.castShadow = cast;
    mesh.receiveShadow = recv;
    return mesh;
  }

  _octaBase(radius = 2.0, height = 0.38) {
    const g = new THREE.Group();
    const pad = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.92, radius * 1.06, height, 8), this.mats.concrete));
    pad.position.y = height * 0.5;
    g.add(pad);
    // Crisp open-ended hazard stripe band strictly around the beveled outer collar (clean steel deck on top!)
    const curb = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.94, radius * 1.02, 0.18, 8, 1, true), this.mats.hazard));
    curb.position.y = height * 0.68;
    g.add(curb);
    return g;
  }

  createBuilding(kind, enableLight = true) {
    const root = new THREE.Group();
    root.userData.anim = { kind };

    if (kind === 'deep') {
      root.add(this._octaBase(2.15, 0.42));
      // 4 angled steel lattice derrick legs + cross rings
      const legGeo = new THREE.BoxGeometry(0.18, 4.3, 0.18);
      for (let i = 0; i < 4; i++) {
        const ang = (i * Math.PI) / 2 + Math.PI / 4;
        const leg = this._shadow(new THREE.Mesh(legGeo, this.mats.darkSteel));
        leg.position.set(Math.cos(ang) * 0.62, 2.35, Math.sin(ang) * 0.62);
        leg.rotation.z = Math.cos(ang) * 0.13;
        leg.rotation.x = -Math.sin(ang) * 0.13;
        root.add(leg);
      }
      for (const [ry, rs] of [[1.4, 0.92], [2.6, 0.72], [3.7, 0.52], [4.3, 0.46]]) {
        const collar = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(rs * 2, 0.16, rs * 2), this.mats.steel));
        collar.position.y = ry;
        root.add(collar);
      }
      // Glowing electric-cyan Vespene plasma siphon column
      const core = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 3.85, 12), this.mats.cyanGlow);
      core.position.y = 2.3;
      root.add(core);
      // Animated rising energy rings
      const rings = [];
      for (let i = 0; i < 3; i++) {
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.46, 0.055, 8, 16), this.mats.cyanGlow);
        ring.rotation.x = Math.PI / 2;
        ring.position.y = 0.8 + i * 1.1;
        root.add(ring);
        rings.push(ring);
      }
      root.userData.anim.rings = rings;
      // Twin pressurized Vespene storage tanks + manifold pipes
      for (const sx of [-1.25, 1.25]) {
        const tank = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 1.25, 12), this.mats.steel));
        tank.position.set(sx, 1.05, 0.42);
        root.add(tank);
        const cap = this._shadow(new THREE.Mesh(new THREE.SphereGeometry(0.42, 10, 8), this.mats.darkSteel));
        cap.position.set(sx, 1.66, 0.42);
        root.add(cap);
        const pipe = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 1.1, 8), this.mats.darkSteel));
        pipe.rotation.z = Math.PI / 2;
        pipe.position.set(sx * 0.55, 1.25, 0.42);
        root.add(pipe);
      }
      // Top spire antenna
      const spire = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.07, 1.1, 6), this.mats.steel));
      spire.position.y = 4.9;
      root.add(spire);
      if (enableLight) {
        const pt = new THREE.PointLight(0x36eeff, 5.5, 14, 1.6);
        pt.position.set(0, 2.4, 0);
        root.add(pt);
        root.userData.anim.light = pt;
      }
    } else if (kind === 'fire') {
      root.add(this._octaBase(2.25, 0.36));
      // Heavy sloped industrial armored factory hull
      const hull = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(2.85, 1.45, 2.35), this.mats.steel));
      hull.position.set(0, 1.08, -0.1);
      root.add(hull);
      const roof = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.65, 0.52, 4), this.mats.darkSteel));
      roof.rotation.y = Math.PI / 4;
      roof.scale.set(1.2, 1, 0.96);
      roof.position.set(0, 2.04, -0.1);
      root.add(roof);
      // Heavy exterior armored buttress ribs
      for (const bx of [-1.05, -0.35, 0.35, 1.05]) {
        const rib = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.18, 1.5, 2.52), this.mats.darkSteel));
        rib.position.set(bx, 1.08, -0.1);
        root.add(rib);
      }
      // Molten furnace bay + hinged blast doors
      const furnace = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.84, 0.32), this.mats.orangeGlow);
      furnace.position.set(0, 0.84, 1.04);
      root.add(furnace);
      for (const side of [-1, 1]) {
        const door = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.88, 0.08), this.mats.rustSteel));
        door.position.set(side * 0.66, 0.84, 1.32);
        door.rotation.y = -side * 0.55;
        root.add(door);
      }
      // Twin tall weathered iron smokestacks
      for (const sx of [-0.62, 0.22]) {
        const stack = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.32, 2.2, 10), this.mats.rustSteel));
        stack.position.set(sx, 2.65, -0.85);
        root.add(stack);
      }
      // Overhead steel gantry crane frame
      for (const cx of [-1.45, 1.45]) {
        const post = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.16, 2.7, 0.16), this.mats.darkSteel));
        post.position.set(cx, 1.7, 0.62);
        root.add(post);
      }
      const beam = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(3.15, 0.22, 0.22), this.mats.hazard));
      beam.position.set(0, 3.05, 0.62);
      root.add(beam);
      if (enableLight) {
        const pt = new THREE.PointLight(0xff6e20, 6.2, 14, 1.6);
        pt.position.set(0, 1.2, 1.8);
        root.add(pt);
        root.userData.anim.light = pt;
      }
    } else if (kind === 'mind') {
      // Terran Orbital Comsat Command Center Bunker
      root.add(this._octaBase(2.2, 0.38));
      const bunker = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(1.42, 1.98, 1.15, 8), this.mats.steel));
      bunker.position.y = 0.94;
      root.add(bunker);
      const crown = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.92, 1.25, 0.45, 8), this.mats.darkSteel));
      crown.position.y = 1.72;
      root.add(crown);
      // Glowing cyan armored command windows around bunker perimeter
      for (let i = 0; i < 8; i++) {
        const ang = (i * Math.PI) / 4;
        const win = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.16, 0.08), this.mats.cyanGlow);
        win.position.set(Math.sin(ang) * 1.62, 1.15, Math.cos(ang) * 1.62);
        win.rotation.y = ang;
        root.add(win);
      }
      // Rotating Parabolic Radar Turret Assembly
      const turret = new THREE.Group();
      turret.position.y = 1.95;
      const ped = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.72, 0.56), this.mats.darkSteel));
      ped.position.y = 0.36;
      turret.add(ped);
      // Sculpted parabolic dish via LatheGeometry
      const dishPts = [
        new THREE.Vector2(0.0, 0.0),
        new THREE.Vector2(0.45, 0.09),
        new THREE.Vector2(0.92, 0.32),
        new THREE.Vector2(1.26, 0.68),
      ];
      const dish = this._shadow(new THREE.Mesh(new THREE.LatheGeometry(dishPts, 18), this.mats.steel));
      dish.material = this.mats.steel.clone();
      dish.material.side = THREE.DoubleSide;
      dish.position.set(0, 1.05, 0.12);
      dish.rotation.x = 1.02;
      turret.add(dish);
      // Glowing plasma emitter horn inside dish
      const horn = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.09, 1.05, 8), this.mats.cyanGlow);
      horn.position.set(0, 1.28, 0.55);
      horn.rotation.x = 1.02;
      turret.add(horn);
      // Translucent 3D holographic radar scan wedge rotating with the dish!
      const wedge = new THREE.Mesh(new THREE.CircleGeometry(4.2, 14, -0.35, 0.7), this.mats.radarCone);
      wedge.rotation.x = -Math.PI / 2;
      wedge.position.y = -1.62;
      turret.add(wedge);

      root.add(turret);
      root.userData.anim.turret = turret;
    } else if (kind === 'wind') {
      root.add(this._octaBase(1.65, 0.34));
      // Tapered armored lattice mast
      const mast = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.56, 3.6, 6), this.mats.darkSteel));
      mast.position.y = 2.1;
      root.add(mast);
      const nacelle = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.62, 1.28), this.mats.steel));
      nacelle.position.set(0, 4.05, 0.08);
      root.add(nacelle);
      const beacon = new THREE.Mesh(new THREE.SphereGeometry(0.11, 8, 8), this.mats.redBeacon);
      beacon.position.set(0, 4.44, -0.36);
      root.add(beacon);
      // 3 continuously spinning brushed-titanium rotor blades!
      const rotor = new THREE.Group();
      rotor.position.set(0, 4.05, 0.78);
      const hub = this._shadow(new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.52, 10), this.mats.brass));
      hub.rotation.x = Math.PI / 2;
      hub.position.z = 0.16;
      rotor.add(hub);
      for (let i = 0; i < 3; i++) {
        const arm = new THREE.Group();
        arm.rotation.z = (i * Math.PI * 2) / 3;
        const blade = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.22, 1.85, 0.06), this.mats.steel));
        blade.position.y = 1.02;
        blade.rotation.y = 0.24;
        arm.add(blade);
        rotor.add(arm);
      }
      root.add(rotor);
      root.userData.anim.rotor = rotor;
    } else if (kind === 'sun') {
      root.add(this._octaBase(1.9, 0.34));
      const ped = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.44, 0.74, 1.35, 8), this.mats.darkSteel));
      ped.position.y = 1.0;
      root.add(ped);
      // Glowing cyan capacitor coils under panels
      for (const sx of [-0.65, 0.65]) {
        const coil = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.7, 10), this.mats.cyanGlow);
        coil.rotation.z = Math.PI / 2;
        coil.position.set(sx, 1.48, 0);
        root.add(coil);
      }
      // Dual angled photovoltaic wings
      const array = new THREE.Group();
      array.position.y = 1.88;
      array.rotation.x = 0.44;
      for (const sx of [-1.05, 1.05]) {
        const frame = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(1.65, 0.1, 1.42), this.mats.brass));
        frame.position.x = sx;
        array.add(frame);
        const panel = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.12, 1.28), this.mats.solar));
        panel.position.set(sx, 0.02, 0);
        array.add(panel);
      }
      root.add(array);
      root.userData.anim.array = array;
    } else {
      // 'dig' — Heavy Tracked Strip-Mining Excavator / SCV Dredger Rig
      root.add(this._octaBase(1.95, 0.28));
      for (const tx of [-0.88, 0.88]) {
        const track = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.52, 2.35), this.mats.darkSteel));
        track.position.set(tx, 0.54, 0);
        root.add(track);
      }
      const chassis = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(1.65, 0.92, 1.85), this.mats.rustSteel));
      chassis.position.set(0, 1.12, -0.1);
      root.add(chassis);
      const cab = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.65, 0.78), this.mats.steel));
      cab.position.set(0.42, 1.65, 0.35);
      root.add(cab);
      const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.24, 0.1), this.mats.orangeGlow);
      lamp.position.set(0.42, 1.68, 0.75);
      root.add(lamp);
      // Articulated excavator boom arm + continuously spinning rotary cutter drum
      const boom = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.24, 1.85, 0.26), this.mats.hazard));
      boom.position.set(-0.32, 1.75, 1.12);
      boom.rotation.x = 0.72;
      root.add(boom);
      const drill = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.75, 10), this.mats.steel));
      drill.rotation.z = Math.PI / 2;
      drill.position.set(-0.32, 1.05, 1.98);
      root.add(drill);
      root.userData.anim.drill = drill;
    }

    return root;
  }

  createUnit(model, asleep = false) {
    const root = new THREE.Group();
    if (asleep) {
      // Heavy Armored Terran Cryo-Stasis Pod
      const cradle = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.26, 0.74), this.mats.darkSteel));
      cradle.position.y = 0.14;
      root.add(cradle);
      const body = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 1.24, 12), this.mats.steel));
      body.rotation.z = Math.PI / 2;
      body.position.y = 0.52;
      root.add(body);
      const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.38, 0.64, 12, 1, false, -0.9, 1.8), this.mats.amberGlass);
      glass.rotation.z = Math.PI / 2;
      glass.position.y = 0.54;
      root.add(glass);
      const strobe = new THREE.Mesh(new THREE.SphereGeometry(0.09, 8, 8), this.mats.orangeGlow);
      strobe.position.set(0.55, 0.88, 0);
      root.add(strobe);
      root.userData.unitAnim = { asleep: true, strobe };
      return root;
    }

    const key = resolveFactionKey(model);
    const fm = this.factionMats[key] || this.factionMats.qwen4;

    // Articulated StarCraft II Terran CMC Powered Combat Suit
    const body = new THREE.Group();
    // Armored legs + heavy boots
    for (const lx of [-0.21, 0.21]) {
      const boot = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.2, 0.34), fm.trim));
      boot.position.set(lx, 0.10, 0.04);
      body.add(boot);
      const leg = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.13, 0.56, 8), fm.armor));
      leg.position.set(lx, 0.44, 0);
      body.add(leg);
    }
    // Heavy chestplate cuirass
    const torso = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.64, 0.48), fm.armor));
    torso.position.y = 0.98;
    body.add(torso);
    const chestPlate = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.36, 0.54), fm.trim));
    chestPlate.position.set(0, 1.04, 0.04);
    body.add(chestPlate);

    // Iconic bulky rounded SC2 Terran Marine shoulder pauldrons!
    for (const sx of [-0.46, 0.46]) {
      const pauldron = this._shadow(new THREE.Mesh(new THREE.SphereGeometry(0.26, 10, 8), fm.armor));
      pauldron.scale.set(1.05, 0.92, 1.12);
      pauldron.position.set(sx, 1.24, 0);
      body.add(pauldron);
      const arm = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.11, 0.52, 8), fm.trim));
      arm.position.set(sx * 1.04, 0.88, 0.12);
      arm.rotation.x = -0.35;
      body.add(arm);
    }
    // Heavy CMC Rifle / Mining Cutter across front
    const weapon = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.16, 0.82), this.mats.darkSteel));
    weapon.position.set(0.32, 0.84, 0.38);
    weapon.rotation.y = -0.22;
    body.add(weapon);

    // Dorsal fusion thruster pack
    const pack = this._shadow(new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.56, 0.34), fm.trim));
    pack.position.set(0, 1.10, -0.32);
    body.add(pack);
    for (const vx of [-0.16, 0.16]) {
      const vent = this._shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.10, 0.24, 8), this.mats.steel));
      vent.position.set(vx, 1.44, -0.34);
      body.add(vent);
    }

    // Recessed armored helmet + glowing emissive visor
    const helm = this._shadow(new THREE.Mesh(new THREE.SphereGeometry(0.23, 10, 8), fm.armor));
    helm.position.set(0, 1.44, 0.04);
    body.add(helm);
    const visor = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.11, 0.14), fm.visor);
    visor.position.set(0, 1.44, 0.20);
    body.add(visor);

    root.add(body);
    root.userData.unitAnim = { asleep: false, body, phase: Math.random() * Math.PI * 2 };
    return root;
  }

  createMineralCluster(kind = 'mineral') {
    const root = new THREE.Group();
    const rock = this._shadow(new THREE.Mesh(new THREE.DodecahedronGeometry(0.95, 1), this.mats.rock));
    rock.scale.set(1.25, 0.42, 1.15);
    rock.position.y = 0.18;
    root.add(rock);

    const cMat = this.crystalMats[kind] || this.crystalMats.mineral;
    const spires = [
      [0.0, 0.92, 0.0, 0.26, 1.75, 0.04, -0.05],
      [-0.42, 0.65, 0.24, 0.20, 1.25, 0.22, 0.34],
      [0.44, 0.68, 0.18, 0.21, 1.32, 0.18, -0.32],
      [-0.22, 0.56, -0.38, 0.18, 1.08, -0.32, 0.18],
      [0.28, 0.52, -0.34, 0.17, 0.98, -0.28, -0.26],
      [-0.58, 0.42, -0.14, 0.14, 0.78, -0.08, 0.48],
      [0.56, 0.44, -0.12, 0.14, 0.82, -0.12, -0.46],
    ];
    for (const [x, y, z, r, h, rx, rz] of spires) {
      const crystal = this._shadow(new THREE.Mesh(new THREE.ConeGeometry(r, h, 5), cMat), true, false);
      crystal.position.set(x, y, z);
      crystal.rotation.set(rx, Math.random() * Math.PI, rz);
      root.add(crystal);
    }
    return root;
  }
}
