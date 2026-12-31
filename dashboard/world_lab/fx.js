// WORLD LAB · 90s Tactical VFX & Particle Engine
// Renders steam puffs, forge sparks, orbital trade packets, floating callouts,
// X-COM corner target locks, and StarCraft move-order destination chevrons.

export class TacticalFX {
  constructor() {
    this.particles = [];
    this.callouts = [];
    this.movePings = [];
    this._emitAccum = 0;
  }

  clear() {
    this.particles.length = 0;
    this.callouts.length = 0;
    this.movePings.length = 0;
  }

  addCallout(gx, gy, text, color = '#9ef3ff') {
    if (this.callouts.length > 48) this.callouts.shift();
    this.callouts.push({
      gx,
      gy,
      text: String(text),
      color,
      age: 0,
      life: 2.2,
    });
  }

  addMovePing(gx, gy, color = '#4ef57b') {
    this.movePings.push({
      gx,
      gy,
      color,
      age: 0,
      life: 1.15,
    });
  }

  burst(gx, gy, kind = 'spark', count = 10) {
    for (let i = 0; i < count; i++) {
      if (this.particles.length > 260) this.particles.shift();
      const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.5;
      const spd = 8 + Math.random() * 20;
      this.particles.push({
        gx,
        gy,
        ox: (Math.random() - 0.5) * 6,
        oy: (Math.random() - 0.5) * 4,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd - (kind === 'steam' ? 18 : 10),
        size: kind === 'steam' ? 3.5 + Math.random() * 3.5 : 1.6 + Math.random() * 2,
        age: 0,
        life: kind === 'steam' ? 1.5 + Math.random() * 0.8 : 0.7 + Math.random() * 0.5,
        kind,
      });
    }
  }

  diffSnapshots(prev, next) {
    if (!prev || !next) return;
    if (prev.mode !== next.mode || (prev.terrain?.size || 0) !== (next.terrain?.size || 0)) {
      this.clear();
      return;
    }
    if ((next.day || 0) === (prev.day || 0)) {
      return;
    }

    const prevMachines = new Map((prev.machines || []).map((m) => [m.id, m]));
    for (const m of (next.machines || [])) {
      const pm = prevMachines.get(m.id);
      if (!pm) {
        this.addCallout(m.x, m.y, `+${(m.kind || 'SITE').toUpperCase()} #${m.id}`, '#ffd966');
        this.burst(m.x, m.y, m.kind === 'fire' ? 'spark' : 'steam', 12);
      } else if ((pm.deep_energy || 0) <= 0 && (m.deep_energy || 0) > 0) {
        this.addCallout(m.x, m.y, `DEEP #${m.id}`, '#4ef57b');
        this.burst(m.x, m.y, 'steam', 14);
      }
    }

    const prevPeople = new Map((prev.people || []).map((p) => [p.name, p]));
    let sleepCount = 0;
    for (const p of (next.people || [])) {
      const pp = prevPeople.get(p.name);
      if (!pp) continue;
      if (pp.alive && !p.alive) {
        this.addCallout(p.x, p.y, `☠ ${p.name}`, '#ff5c5c');
        this.burst(p.x, p.y, 'spark', 10);
      } else if (pp.awake && !p.awake && sleepCount < 3) {
        this.addCallout(p.x, p.y, `⚠ STASIS`, '#ffb84d');
        sleepCount++;
      } else if ((p.energy - pp.energy) >= 16) {
        this.addCallout(p.x, p.y, `+${Math.round(p.energy - pp.energy)}E`, '#56f59a');
      }
    }
  }

  update(dt, snapshot) {
    const step = Math.min(dt, 0.08);
    // Ambient machine emissions (steam from deep wells, sparks from foundries, pings from mind dishes)
    this._emitAccum += step;
    if (snapshot && this._emitAccum >= 0.14) {
      this._emitAccum = 0;
      const machines = snapshot.machines || [];
      for (let i = 0; i < machines.length; i++) {
        const m = machines[i];
        const active = (m.strength || 0) > 0 || (m.deep_energy || 0) > 0 || (m.energy || 0) > 0;
        if (!active) continue;
        if (this.particles.length > 260) break;
        if (m.kind === 'deep' && Math.random() < 0.65) {
          this.particles.push({
            gx: m.x,
            gy: m.y,
            ox: (Math.random() - 0.5) * 4,
            oy: -10,
            vx: (Math.random() - 0.5) * 5,
            vy: -14 - Math.random() * 10,
            size: 2.5 + Math.random() * 3,
            age: 0,
            life: 1.4 + Math.random() * 0.7,
            kind: 'steam',
          });
        } else if (m.kind === 'fire' && Math.random() < 0.75) {
          this.particles.push({
            gx: m.x,
            gy: m.y,
            ox: (Math.random() - 0.5) * 6,
            oy: -8,
            vx: (Math.random() - 0.5) * 10,
            vy: -18 - Math.random() * 14,
            size: 1.5 + Math.random() * 1.8,
            age: 0,
            life: 0.75 + Math.random() * 0.45,
            kind: 'spark',
          });
        } else if (m.kind === 'mind' && Math.random() < 0.28) {
          this.particles.push({
            gx: m.x,
            gy: m.y,
            ox: 0,
            oy: -12,
            vx: 0,
            vy: 0,
            size: 4,
            age: 0,
            life: 1.1,
            kind: 'pulse',
          });
        }
      }
    }

    for (let i = this.particles.length - 1; i >= 0; i--) {
      const p = this.particles[i];
      p.age += step;
      if (p.age >= p.life) {
        this.particles.splice(i, 1);
        continue;
      }
      p.ox += p.vx * step;
      p.oy += p.vy * step;
      if (p.kind === 'steam') p.size += step * 2.8;
      if (p.kind === 'pulse') p.size += step * 22;
    }

    for (let i = this.callouts.length - 1; i >= 0; i--) {
      const c = this.callouts[i];
      c.age += step;
      if (c.age >= c.life) this.callouts.splice(i, 1);
    }

    for (let i = this.movePings.length - 1; i >= 0; i--) {
      const m = this.movePings[i];
      m.age += step;
      if (m.age >= m.life) this.movePings.splice(i, 1);
    }
  }

  drawParticles(ctx, projectFn) {
    ctx.save();
    for (let i = 0; i < this.particles.length; i++) {
      const p = this.particles[i];
      const pt = projectFn(p.gx, p.gy);
      if (!pt || !pt.visible) continue;
      const t = p.age / p.life;
      const alpha = Math.max(0, 1 - t);
      const sx = pt.sx + p.ox * pt.scale;
      const sy = pt.sy + p.oy * pt.scale;
      if (p.kind === 'steam') {
        ctx.fillStyle = `rgba(116, 238, 255, ${(alpha * 0.42).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(sx, sy, Math.max(1, p.size * pt.scale), 0, Math.PI * 2);
        ctx.fill();
      } else if (p.kind === 'spark') {
        ctx.fillStyle = t < 0.45
          ? `rgba(255, 224, 118, ${(alpha * 0.92).toFixed(3)})`
          : `rgba(255, 116, 48, ${(alpha * 0.85).toFixed(3)})`;
        const r = Math.max(1, p.size * pt.scale);
        ctx.fillRect(sx - r * 0.5, sy - r * 0.5, r, r);
      } else if (p.kind === 'pulse') {
        ctx.strokeStyle = `rgba(92, 240, 255, ${(alpha * 0.65).toFixed(3)})`;
        ctx.lineWidth = 1.25;
        ctx.beginPath();
        ctx.arc(sx, sy, p.size * pt.scale, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  drawMovePings(ctx, projectFn) {
    ctx.save();
    for (let i = 0; i < this.movePings.length; i++) {
      const m = this.movePings[i];
      const pt = projectFn(m.gx, m.gy);
      if (!pt || !pt.visible) continue;
      const t = m.age / m.life;
      const alpha = Math.max(0, 1 - t);
      const rad = (18 * (1 - t * 0.65) + 4) * pt.scale;
      ctx.strokeStyle = m.color;
      ctx.globalAlpha = alpha;
      ctx.lineWidth = 1.8;
      // Expanding StarCraft isometric target diamond + 4 inward chevrons
      ctx.beginPath();
      ctx.ellipse(pt.sx, pt.sy, rad, rad * 0.52, 0, 0, Math.PI * 2);
      ctx.stroke();
      const ch = 6 * pt.scale;
      for (const [dx, dy] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) {
        const cx = pt.sx + dx * (rad + 4);
        const cy = pt.sy + dy * (rad * 0.55 + 3);
        ctx.beginPath();
        ctx.moveTo(cx - dy * ch * 0.5, cy - dx * ch * 0.5);
        ctx.lineTo(cx - dx * ch * 0.7, cy - dy * ch * 0.7);
        ctx.lineTo(cx + dy * ch * 0.5, cy + dx * ch * 0.5);
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  drawCallouts(ctx, projectFn) {
    if (!this.callouts.length) return;
    ctx.save();
    ctx.font = 'bold 10px "JetBrains Mono", "SF Mono", Menlo, monospace';
    ctx.textAlign = 'center';
    for (let i = 0; i < this.callouts.length; i++) {
      const c = this.callouts[i];
      const pt = projectFn(c.gx, c.gy);
      if (!pt || !pt.visible) continue;
      const t = c.age / c.life;
      const alpha = t < 0.15 ? t / 0.15 : Math.max(0, 1 - (t - 0.15) / 0.85);
      const sy = pt.sy - (20 + t * 28) * Math.max(0.75, pt.scale);
      ctx.globalAlpha = alpha;
      ctx.fillStyle = '#04090d';
      ctx.fillText(c.text, pt.sx + 1, sy + 1);
      ctx.fillStyle = c.color;
      ctx.fillText(c.text, pt.sx, sy);
    }
    ctx.restore();
  }
}

export function drawTargetLock(ctx, sx, sy, radius, color, nowSec) {
  const pulse = 1 + Math.sin(nowSec * 6.5) * 0.08;
  const r = radius * pulse;
  const b = Math.max(5, r * 0.34);
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.8;
  ctx.shadowColor = color;
  ctx.shadowBlur = 8;

  // 4 X-COM corner target brackets
  const corners = [
    [-1, -1],
    [1, -1],
    [1, 1],
    [-1, 1],
  ];
  for (const [cx, cy] of corners) {
    const x0 = sx + cx * r;
    const y0 = sy + cy * r;
    ctx.beginPath();
    ctx.moveTo(x0 - cx * b, y0);
    ctx.lineTo(x0, y0);
    ctx.lineTo(x0, y0 - cy * b);
    ctx.stroke();
  }

  // Subtle center crosshair ticks
  ctx.lineWidth = 1;
  ctx.globalAlpha = 0.6;
  ctx.beginPath();
  ctx.moveTo(sx - r - 5, sy);
  ctx.lineTo(sx - r + 1, sy);
  ctx.moveTo(sx + r - 1, sy);
  ctx.lineTo(sx + r + 5, sy);
  ctx.moveTo(sx, sy - r - 5);
  ctx.lineTo(sx, sy - r + 1);
  ctx.moveTo(sx, sy + r - 1);
  ctx.lineTo(sx, sy + r + 5);
  ctx.stroke();
  ctx.restore();
}

export function drawTradeArcs(ctx, arcs, projectFn, isGlobe, globeCenter, globeRadius, nowSec, project3D = null) {
  if (!arcs || !arcs.length) return;
  ctx.save();
  const limit = Math.min(arcs.length, 140);
  for (let i = 0; i < limit; i++) {
    const a = arcs[i];
    const isEnergy = a.kind === 'give' && a.what === 'energy';
    const isMatter = a.kind === 'give' && a.what !== 'energy';
    const stroke = isEnergy
      ? 'rgba(255, 214, 84, 0.66)'
      : isMatter
        ? 'rgba(72, 232, 255, 0.62)'
        : 'rgba(130, 245, 168, 0.42)';
    const glowCol = isEnergy ? 'rgba(255, 200, 64, 0.28)' : isMatter ? 'rgba(60, 224, 255, 0.25)' : 'rgba(110, 245, 160, 0.18)';
    const packetColor = isEnergy ? '#fff1a8' : isMatter ? '#a8f8ff' : '#b2ffd0';

    if (isGlobe && project3D) {
      // True 3D spherical geodesic elevated into low orbit with horizon occlusion!
      const v1 = project3D.gridToUnitVec(a.x1, a.y1);
      const v2 = project3D.gridToUnitVec(a.x2, a.y2);
      const dot = Math.max(-1, Math.min(1, v1.x * v2.x + v1.y * v2.y + v1.z * v2.z));
      const ang = Math.acos(dot);
      const altPeak = Math.min(0.28, 0.045 + ang * 0.13);
      const steps = 16;
      const pts = [];
      let anyVisible = false;
      for (let s = 0; s <= steps; s++) {
        const f = s / steps;
        let vx, vy, vz;
        if (ang > 0.002) {
          const sinA = Math.sin(ang);
          const w1 = Math.sin((1 - f) * ang) / sinA;
          const w2 = Math.sin(f * ang) / sinA;
          vx = v1.x * w1 + v2.x * w2;
          vy = v1.y * w1 + v2.y * w2;
          vz = v1.z * w1 + v2.z * w2;
        } else {
          vx = v1.x; vy = v1.y; vz = v1.z;
        }
        const lift = 1.0 + Math.sin(Math.PI * f) * altPeak;
        const scr = project3D.unitVecToScreen(vx * lift, vy * lift, vz * lift);
        if (scr.z > -0.05) anyVisible = true;
        pts.push(scr);
      }
      if (!anyVisible) continue;

      // Subtle additive ribbon glow + crisp core filament
      for (const pass of [0, 1]) {
        ctx.strokeStyle = pass === 0 ? glowCol : stroke;
        ctx.lineWidth = pass === 0 ? (isEnergy ? 4.2 : 3.2) : (isEnergy ? 1.5 : 1.15);
        ctx.beginPath();
        let pen = false;
        for (let s = 0; s < pts.length; s++) {
          const p = pts[s];
          if (p.z > -0.04) {
            if (!pen) { ctx.moveTo(p.sx, p.sy); pen = true; } else ctx.lineTo(p.sx, p.sy);
          } else {
            pen = false;
          }
        }
        ctx.stroke();
      }

      // Luminous orbital cargo shuttle / energy comet travelling along geodesic
      const t = ((nowSec * 0.42) + (i * 0.173)) % 1;
      const fIdx = t * steps;
      const idx0 = Math.min(steps - 1, Math.floor(fIdx));
      const frac = fIdx - idx0;
      const pA = pts[idx0];
      const pB = pts[idx0 + 1];
      const pz = pA.z + (pB.z - pA.z) * frac;
      if (pz > -0.03) {
        const px = pA.sx + (pB.sx - pA.sx) * frac;
        const py = pA.sy + (pB.sy - pA.sy) * frac;
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        ctx.fillStyle = glowCol;
        ctx.beginPath();
        ctx.arc(px, py, isEnergy ? 6.5 : 5.2, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = packetColor;
        ctx.beginPath();
        ctx.arc(px, py, isEnergy ? 2.5 : 2.0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
      continue;
    }

    const p1 = projectFn(a.x1, a.y1);
    const p2 = projectFn(a.x2, a.y2);
    if (!p1 || !p2 || (!p1.visible && !p2.visible)) continue;
    const mx = (p1.sx + p2.sx) * 0.5;
    const my = (p1.sy + p2.sy) * 0.5 - 24;
    ctx.strokeStyle = stroke;
    ctx.lineWidth = isEnergy ? 1.6 : 1.2;
    ctx.beginPath();
    ctx.moveTo(p1.sx, p1.sy);
    ctx.quadraticCurveTo(mx, my, p2.sx, p2.sy);
    ctx.stroke();

    const t = ((nowSec * 0.45) + (i * 0.173)) % 1;
    const inv = 1 - t;
    const px = inv * inv * p1.sx + 2 * inv * t * mx + t * t * p2.sx;
    const py = inv * inv * p1.sy + 2 * inv * t * my + t * t * p2.sy;
    ctx.fillStyle = packetColor;
    ctx.beginPath();
    ctx.arc(px, py, isEnergy ? 2.7 : 2.2, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}
