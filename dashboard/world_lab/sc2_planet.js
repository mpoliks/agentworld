// WORLD LAB · The planet: one globe from orbit down to the ground, and all that stands and moves on it.
//
// What is drawn follows from three things only: the state of a day (the snapshot given to render), the acts of
// that day (setDayActs) and the hour (setHour). A day is first turned into a plan: who walks when from where to
// where, who digs, speaks, gives, builds, falls asleep. Each frame then reads the plan at the hour it is asked
// for. Nothing is carried over from the frame before, so the clock can run fast, stand still or jump.

import * as THREE from './vendor/three.module.min.js';
import {
  PLANET_R, MAP, SIGNS, paintGround, groundKey, makeDetailTile, makeSignSheet, materialKey, materialColor, crystalColor,
  FigureBatch, SoftBatch, RibbonBatch,
  GROUND_VERT, GROUND_FRAG, AIR_VERT, AIR_FRAG, DUST_VERT, DUST_FRAG, ROCK_VERT, ROCK_FRAG,
} from './sc2_models.js';
import { getFactionSkin, resolveFactionKey } from './sprites.js';

const WORLD_UP = new THREE.Vector3(0, 1, 0);
const TAU = Math.PI * 2;
const MESH_U = 384;
const MESH_V = 192;
const SPEECH = new THREE.Color(0xa9ffd2);
const DUST = new THREE.Color(0xa08a72);
const TRAIL_DUST = new THREE.Color(0x9a846b);
const PAD_SOIL = new THREE.Color(0x28211a);
const PAD_RIM = new THREE.Color(0x7c6954);
const GOLD = new THREE.Color(0xffcf4a);
const FLAME = new THREE.Color(0xff8a3c);
const WHITE = new THREE.Color(0xffffff);
const BLACK = new THREE.Color(0x05060a);
const AMBER = new THREE.Color(0xffa63a);
const FORCE = new THREE.Color(0xff3324);
const PICKED = new THREE.Color(0x6eff9a);
const RELAY_CYAN = new THREE.Color(0x5ceeff);
const KINDS = ['deep', 'fire', 'mind', 'wind', 'sun', 'dig'];
const HEARD = 5; // tiles within which a word to all near is heard

const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const ease = (t) => { const x = clamp(t, 0, 1); return x * x * (3 - 2 * x); };
const fract = (x) => x - Math.floor(x);
function hash(text) {
  let h = 2166136261;
  const s = String(text);
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  h ^= h >>> 13; h = Math.imul(h, 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

// Places within a square, as parts of it. What stands at the middle is the site or the machine; beings stand in
// front of it and beside it, so that none is hidden behind it and each can be clicked. When zoomed in on a busy
// industrial hub, these offsets fan out gently so clustered machines and crews read like a real base.
const PLACES = [
  ...[0, 0.18, -0.18, 0.36, -0.36, 0.52, -0.52].map((x) => [x, 0.30]),
  ...[0.09, -0.09, 0.27, -0.27, 0.44, -0.44, 0.58, -0.58].map((x) => [x, 0.48]),
  ...[0.42, -0.42, 0.56, -0.56].map((x) => [x, 0.10]),
];
const MACHINE_PLACES = [
  [0, -0.10], [0.40, -0.12], [-0.40, -0.12], [0.22, -0.42], [-0.22, -0.42],
  [0.54, -0.38], [-0.54, -0.38], [0.24, 0.14], [-0.24, 0.14], [0, -0.32],
  [0.42, -0.28], [-0.42, -0.28], [0.56, 0.06], [-0.56, 0.06], [0, -0.54],
];

function clipCallout(text, max = 44) {
  const s = String(text || '').replace(/\s+/g, ' ').trim();
  if (!s) return '';
  if (s.length <= max) return s;
  const cut = s.slice(0, max - 1);
  const sp = cut.lastIndexOf(' ');
  return `${(sp > max * 0.55 ? cut.slice(0, sp) : cut).replace(/[.,;:!?-]+$/, '')}…`;
}

function shortActor(name) {
  const n = programNumber(name);
  return n !== null ? `#${n}` : String(name || '');
}

// What has no figure of its own is drawn as a digger, but is called by what it does best.
const CALLED = { live: 'SHELTER', grow: 'GROW', go: 'CART', build: 'BUILDER', wire: 'LINE', guard: 'GUARD', force: 'FORCE', move: 'ROAD' };
function callIt(m) {
  const sort = m.sort || 'dig';
  const does = Object.entries(m.data?.does || {}).sort((a, b) => b[1] - a[1]);
  if (sort !== 'dig' || !does.length || does[0][0] === 'dig') return sort.toUpperCase();
  return CALLED[does[0][0]] || does[0][0].toUpperCase();
}

function kindFromWords(text) {
  const low = String(text || '').toLowerCase();
  const has = (...w) => w.some((x) => low.includes(x));
  if (has('deep', 'well', 'pump', 'drill')) return 'deep';
  if (has('wind', 'mill', 'sail', 'turbine')) return 'wind';
  if (has('furnace', 'smelt', 'fire', 'hearth', 'kiln')) return 'fire';
  if (has('computer', 'mind', 'think', 'valve', 'wiring')) return 'mind';
  if (has('sun', 'solar', 'mirror')) return 'sun';
  return 'dig';
}

// ---------------------------------------------------------------------------
// The plan of a day
// ---------------------------------------------------------------------------
class Mover {
  constructor(name, kind) {
    this.name = name;
    this.kind = kind; // 'agent' or 'machine'
    this.x = 0; this.y = 0; // where it stands in the morning
    this.place = 0;
    this.walks = [];
    this.turns = []; // falls asleep, wakes, dies, is born
    this.digs = [];
    this.asleep = false;
    this.from = -1; // there from this hour
    this.until = 99; // gone from this hour
    // filled in for each frame
    this.pos = new THREE.Vector3();
    this.nrm = new THREE.Vector3(0, 1, 0);
    this.u = 0; this.v = 0;
    this.size = 1;
    this.seen = false;
  }

  /** The square it stands on or is walking to at an hour. */
  squareAt(h) {
    let x = this.x; let y = this.y;
    for (const w of this.walks) {
      if (w.t0 > h) break;
      const next = w.path ? w.path.find((q) => q.t >= h) || w : null;
      x = next?.x ?? w.x1; y = next?.y ?? w.y1;
    }
    return [x, y];
  }
}

// What a history of bodies that walk by the hour says of one of them: points [hour, x, y], to be gone through evenly.
// Each stretch without a halt becomes one walk. It goes through every point at its hour, and round the corners.
function walksFrom(points) {
  const walks = []; let w = null;
  for (let i = 1; i < points.length; i++) {
    const [t0, x0, y0] = points[i - 1]; const [t, x, y] = points[i];
    if (x0 === x && y0 === y) { w = null; continue; }
    if (!w) { w = { t0, x0, y0, path: [{ t: t0, x: x0, y: y0, gone: 0, vx: 0, vy: 0 }] }; walks.push(w); }
    const last = w.path[w.path.length - 1];
    w.path.push({ t: Math.max(t, last.t + 0.05), x, y, gone: last.gone + Math.hypot(x - x0, y - y0), vx: 0, vy: 0 });
    Object.assign(w, { t1: w.path[w.path.length - 1].t, x1: x, y1: y });
  }
  // the pace at a corner, never so fast that it would overshoot
  const pace = (v0, v1, mean) => (v0 * v1 <= 0 ? 0 : Math.sign(mean) * Math.min(Math.abs(mean), 3 * Math.min(Math.abs(v0), Math.abs(v1))));
  for (const { path } of walks) {
    for (let i = 1; i < path.length - 1; i++) {
      const a = path[i - 1]; const q = path[i]; const b = path[i + 1];
      for (const [k, v] of [['x', 'vx'], ['y', 'vy']]) q[v] = pace((q[k] - a[k]) / (q.t - a.t), (b[k] - q[k]) / (b.t - q.t), (b[k] - a[k]) / (b.t - a.t));
    }
  }
  return walks;
}

// Where one who walks is at an hour: the square as a broken number, the place in it, the direction, and the steps done.
const WAY = { x: 0, y: 0, ox: 0, oy: 0, dx: 0, dy: 0, steps: 0 };
function wayAt(w, h, places) {
  const f = clamp((h - w.t0) / (w.t1 - w.t0), 0, 1);
  // sets out and arrives gently, with an even pace between
  const e = f < 0.12 ? (f * f) / 0.24 / 0.88 : f > 0.88 ? 1 - ((1 - f) * (1 - f)) / 0.24 / 0.88 : (f - 0.06) / 0.88;
  const a = places[w.p0]; const b = places[w.p1];
  WAY.ox = a[0] + (b[0] - a[0]) * e; WAY.oy = a[1] + (b[1] - a[1]) * e;
  if (!w.path) {
    WAY.dx = w.x1 - w.x0; WAY.dy = w.y1 - w.y0;
    WAY.x = w.x0 + WAY.dx * e; WAY.y = w.y0 + WAY.dy * e;
    WAY.steps = e * (2 + Math.hypot(WAY.dx, WAY.dy) * 2.5);
    return WAY;
  }
  let i = 1; while (i < w.path.length - 1 && w.path[i].t < h) i++;
  const p = w.path[i - 1]; const q = w.path[i]; const long = q.t - p.t; const k = clamp((h - p.t) / long, 0, 1);
  const k2 = k * k; const k3 = k2 * k; const at = 3 * k2 - 2 * k3; const out = (k3 - 2 * k2 + k) * long; const into = (k3 - k2) * long;
  WAY.dx = q.x - p.x; WAY.dy = q.y - p.y;
  WAY.x = p.x + WAY.dx * at + p.vx * out + q.vx * into; WAY.y = p.y + WAY.dy * at + p.vy * out + q.vy * into;
  WAY.steps = (p.gone + (q.gone - p.gone) * k) * 2.5;
  return WAY;
}

// How strongly something is under way at an hour: up within half an hour, then even, and down again.
function under(n, h) {
  const edge = Math.min(0.5, (n.t1 - n.t0) / 2);
  return h <= n.t0 || h >= n.t1 ? 0 : Math.sin(Math.min(1, (h - n.t0) / edge, (n.t1 - h) / edge) * Math.PI * 0.5);
}

function programNumber(name) {
  const m = /^program (\d+)$/.exec(String(name || ''));
  return m ? Number(m[1]) : null;
}

function freePlace(taken, wanted, count) {
  if (!taken.has(wanted)) return wanted;
  for (let i = 0; i < count; i++) if (!taken.has(i)) return i;
  return wanted;
}

// The place of each one in its square when all stand still. It follows from who stands where and from nothing else, so
// that an evening and the morning after it agree. `spots` is [[mover, x, y]].
function restingPlaces(spots, count) {
  const taken = new Map(); const places = new Map();
  for (const [m, x, y] of [...spots].sort(([a], [b]) => (a.id ?? 0) - (b.id ?? 0) || (a.name < b.name ? -1 : 1))) {
    const k = `${x},${y}`; if (!taken.has(k)) taken.set(k, new Set());
    const p = freePlace(taken.get(k), m.wish ?? 0, count); taken.get(k).add(p); places.set(m, p);
  }
  return places;
}

/**
 * Turn a day into a plan. `day` is what /api/archive/day gives, or null: then everybody stands where the snapshot
 * says and nothing happens. The snapshot may show the morning or the evening of the day; which of the two is
 * found out from where the beings stand. `before` is the frame of the day before, if the page has it: some old
 * histories tell only from one morning to the next that a machine has gone elsewhere.
 */
export function planDay(snapshot, day, before = null) {
  const people = new Map(); const machines = new Map();
  const about = new Map((snapshot?.people || []).map((p) => [p.name, p]));
  const built = new Map((snapshot?.machines || []).map((m) => [Number(m.id), m]));
  const acts = day ? [...(day.acts || [])].sort((a, b) => a.hour - b.hour || a.i - b.i) : [];
  const start = day?.start || {};
  const ways = day?.ways || null; // in a world by the hour: everybody and every machine that moved
  const fx = [];

  // the night is hour 24: its acts are played in the last stretch before it, so that they can be seen
  let latest = 0;
  for (const a of acts) if (a.hour < 24) latest = Math.max(latest, a.hour);
  const dusk = clamp(latest + 0.4, 21.4, 23);

  const person = (name) => {
    let m = people.get(name);
    if (!m && name) {
      m = new Mover(name, 'agent');
      m.data = about.get(name) || { name, model: '', awake: true, alive: true, energy: 0 };
      m.faction = resolveFactionKey(m.data.model);
      m.color = new THREE.Color(getFactionSkin(m.data.model).color);
      m.wish = Math.floor(hash(name) * 7);
      people.set(name, m);
    }
    return m;
  };
  const machine = (number) => {
    let m = machines.get(number);
    if (!m) {
      m = new Mover(`program ${number}`, 'machine');
      m.id = number;
      m.grows = []; m.nights = [];
      machines.set(number, m);
    }
    return m;
  };
  const mover = (name) => { const n = programNumber(name); return n === null ? person(name) : machine(n); };

  // who stands where in the morning
  if (day) {
    for (const [name, at] of Object.entries(start)) { const m = mover(name); m.x = at[0]; m.y = at[1]; m.placed = true; }
  } else {
    for (const p of about.values()) {
      if (!p.alive || p.x < 0) continue;
      const m = person(p.name); m.x = p.x; m.y = p.y; m.placed = true; m.asleep = !p.awake;
    }
  }

  // ways: what is known of each step, in the order of the hours
  const nextHour = new Map();
  for (let i = acts.length - 1; i >= 0; i--) { acts[i] = { ...acts[i], next: nextHour.get(acts[i].by) ?? 24 }; if (acts[i].hour < (nextHour.get(acts[i].by) ?? 25)) nextHour.set(acts[i].by, acts[i].hour); }
  const ends = new Map();
  for (const [name, points] of Object.entries(ways || {})) {
    if (!points.length) continue;
    const m = mover(name); const last = points[points.length - 1];
    [, m.x, m.y] = points[0]; m.placed = true;
    m.walks = walksFrom(points);
    ends.set(m, { x: last[1], y: last[2], t: last[0] });
  }
  for (const a of ways ? [] : acts) {
    if (!a.by || !Array.isArray(a.at) || a.kind === 'born') continue;
    const m = mover(a.by);
    if (m.kind === 'machine' && a.hour >= 24 && a.kind !== 'move') continue; // the frame tells better where it ended the day
    if (!m.placed) { m.x = a.at[0]; m.y = a.at[1]; m.placed = true; }
    const e = ends.get(m) || { x: m.x, y: m.y, t: 0 };
    if (e.x !== a.at[0] || e.y !== a.at[1]) {
      const t0 = Math.max(a.hour, e.t);
      const far = Math.max(Math.abs(a.at[0] - e.x), Math.abs(a.at[1] - e.y));
      const t1 = a.kind === 'move' ? Math.max(t0 + 0.2, a.till ?? Math.min(t0 + 0.5 + 0.25 * far, Math.max(t0 + 0.3, a.next))) : t0 + 0.05;
      m.walks.push({ t0, t1, x0: e.x, y0: e.y, x1: a.at[0], y1: a.at[1] });
      ends.set(m, { x: a.at[0], y: a.at[1], t: t1 });
    } else ends.set(m, e);
  }

  // does the snapshot show the morning or the evening?
  let evening = 0;
  for (const m of people.values()) {
    const p = about.get(m.name); const e = ends.get(m);
    if (!p || !e || (e.x === m.x && e.y === m.y)) continue;
    if (p.x === e.x && p.y === e.y) evening++; else if (p.x === m.x && p.y === m.y) evening--;
  }
  for (const a of acts) {
    if (a.kind === 'program') evening += built.has(a.number) ? 3 : -3;
    if (a.kind === 'removed' || a.kind === 'broken') evening += built.has(a.number) ? -3 : 3;
    const p = about.get(a.by);
    if (p?.alive && a.kind === 'asleep') evening += p.awake ? -1 : 1;
  }
  const late = evening > 0;

  // in a world by the hour a machine that did not move was begun where it stands, or stood there the day before
  if (ways) for (const a of acts) if (a.kind === 'program' && Array.isArray(a.at)) { const m = machine(Number(a.number)); if (!m.placed) { m.x = a.at[0]; m.y = a.at[1]; m.placed = true; } }

  for (const b of built.values()) {
    const m = machine(Number(b.id));
    m.data = b; m.sort = KINDS.includes(b.kind) ? b.kind : 'dig';
    m.strength = Math.max(0.2, Number(b.strength) || 1);
    m.per = b.matter_total > 0 && b.strength > 0 ? b.matter_total / b.strength : 24;
    if (!m.placed) { m.x = b.x; m.y = b.y; m.placed = true; }
  }
  if (day && before && Number(before.day) === Number(day.day) - 1) {
    const removed = new Set(acts.filter((a) => a.kind === 'removed' || a.kind === 'broken').map((a) => Number(a.number)));
    for (const b of before.machines || []) {
      const m = removed.has(Number(b.id)) ? machine(Number(b.id)) : machines.get(Number(b.id));
      if (!m) continue;
      if (!m.data) { m.data = b; m.sort = KINDS.includes(b.kind) ? b.kind : 'dig'; m.strength = Math.max(0.2, Number(b.strength) || 1); m.per = b.matter_total > 0 ? b.matter_total / m.strength : 24; if (!m.placed) { m.x = b.x; m.y = b.y; m.placed = true; } }
      if (ways) continue;
      if (m.x === b.x && m.y === b.y) continue;
      // it went at an hour nobody wrote down: after it was last met at the old place and before it was first met at the new one
      let t0 = null; let t1 = m.walks.length ? m.walks[0].t0 : 24;
      for (const a of acts) {
        if (a.hour >= 24 || !Array.isArray(a.at) || (a.number ?? programNumber(a.to?.[0])) !== m.id) continue;
        if (a.at[0] === b.x && a.at[1] === b.y) t0 = a.hour; else if (a.at[0] === m.x && a.at[1] === m.y) { t1 = a.hour; break; }
      }
      t0 = Math.max(t0 ?? 0, t1 - 2);
      if (t1 - t0 > 0.05) { m.walks.unshift({ t0, t1, x0: b.x, y0: b.y, x1: m.x, y1: m.y }); m.x = b.x; m.y = b.y; }
    }
  }

  // a machine ends the day where an evening frame has it
  if (day && late) {
    for (const b of built.values()) {
      const m = machine(Number(b.id)); const [x, y] = m.squareAt(24);
      if (x === b.x && y === b.y) continue;
      const last = m.walks[m.walks.length - 1]; const t0 = Math.max(dusk, last ? last.t1 : 0);
      if (t0 > 23.9) { last.x1 = b.x; last.y1 = b.y; last.t0 = Math.min(last.t0, 23.5); last.t1 = Math.min(last.t1, 24); } else m.walks.push({ t0, t1: 24, x0: x, y0: y, x1: b.x, y1: b.y });
    }
  }

  // what happens, each thing with the hour it begins and the hour it is over
  const signs = new Map();
  const sign = (who, t, which, color = null) => {
    // one after the other, so that no sign covers another
    const t0 = Math.max(t, (signs.get(who) ?? -1) + 0.8);
    signs.set(who, t0);
    fx.push({ sort: 'sign', t0, t1: t0 + 0.95, who, which, color });
  };
  const turnOf = (name, sort, t, d) => {
    const m = person(name); const before = m.turns.length ? null : sort;
    if (before) m.asleep = sort === 'woke' || (sort === 'died' && (late || !about.get(name) || !about.get(name).awake));
    if (sort === 'born') m.from = t;
    m.turns.push({ sort, t0: t, t1: t + d });
  };
  // What one body did by order with one other on the day comes as a sum. It is handed over in parts, one in each of
  // the hours in which the two stood nearest to each other; the first and the last hour are known.
  const handovers = (a, from, to) => {
    const first = Math.min(a.till, a.hour + 1); const hours = [];
    for (let t = first; t <= a.till; t += 1) { const p = from.squareAt(t); const q = to.squareAt(t); hours.push([t === first || t + 1 > a.till ? -1 : Math.max(Math.abs(p[0] - q[0]), Math.abs(p[1] - q[1])), t]); }
    return hours.sort((p, q) => p[0] - q[0] || p[1] - q[1]).slice(0, Math.max(1, Math.min(a.times || 1, 24))).map((p) => p[1]);
  };
  const atNight = new Map();
  for (const a of acts) if (a.hour >= 24) atNight.set(a.by, (atNight.get(a.by) || 0) + 1);
  const nightDone = new Map();
  const span = 24 - dusk;
  for (const a of acts) {
    const night = a.hour >= 24;
    const number = a.number ?? programNumber(a.to?.[0]) ?? programNumber(a.by);
    const byMachine = programNumber(a.by) !== null;
    let t = a.hour; let d = a.till ? a.till - a.hour : null;
    if (night) {
      const n = atNight.get(a.by); const k = nightDone.get(a.by) || 0; nightDone.set(a.by, k + 1);
      if (byMachine) { t = dusk + span * 0.9 * ((k + hash(a.by) * 0.7) / n); d = Math.min(24 - t, Math.max(0.5, (span / n) * 1.5)); }
      else { t = dusk + span * (0.15 + 0.4 * hash(a.by)); d = Math.min(1, 24 - t); }
    }
    const kind = a.kind;
    if (kind === 'gather' && !byMachine) {
      const t1 = d ? t + d : Math.min(t + 1.2, Math.max(t + 0.4, a.next));
      const dig = { t0: t, t1 };
      person(a.by).digs.push(dig);
      fx.push({ sort: 'dig', dig, t0: t, t1, who: a.by, color: materialColor(a.what), what: a.what, units: a.units });
    } else if (kind === 'gather' || kind === 'ran' || kind === 'smelt' || kind === 'burn') {
      const m = machine(number ?? programNumber(a.by));
      m.nights.push({ t0: t, t1: t + (d || 1), units: kind === 'gather' ? a.units || 0 : 0, what: a.what || 'energy', sort: kind });
    } else if (kind === 'say') {
      let to = (a.to || []).filter((n) => n !== a.by); let near = false;
      const many = /^(\d+) near/.exec(a.label || (typeof a.to === 'string' ? a.to : ''));
      if (!to.length && many) {
        // the history says how many heard it: those are the nearest so many
        near = true;
        const [x, y] = person(a.by).squareAt(t);
        to = [...people.values()].filter((p) => p.name !== a.by && p.placed).map((p) => { const q = p.squareAt(t); return [Math.max(Math.abs(q[0] - x), Math.abs(q[1] - y)), p.name]; })
          .filter((q) => q[0] <= HEARD).sort((p, q) => p[0] - q[0] || (p[1] < q[1] ? -1 : 1)).slice(0, Number(many[1])).map((q) => q[1]);
      }
      fx.push({ sort: 'say', t0: t, t1: t + 1.5, callEnd: Math.min(24, t + 2.35), who: a.by, to, near, text: clipCallout(a.text, 44) });
    } else if (kind === 'give' || kind === 'take') {
      const other = a.to?.[0];
      if (other && a.by_orders && a.till > a.hour) {
        const who = kind === 'give' ? a.by : other; const to = kind === 'give' ? other : a.by;
        const at = handovers(a, mover(who), mover(to));
        for (const h of at) {
          const t0 = Math.max(0, h - 0.35);
          fx.push({ sort: 'give', flight: 0.7, t0, t1: Math.min(24, h + 0.85), callEnd: Math.min(24, t0 + 1.9), who, to, what: a.what, units: Number(((a.units || 0) / at.length).toFixed(2)), color: materialColor(a.what) });
        }
      } else if (other) {
        const e = { sort: 'give', t0: t, t1: t + 3.0, callEnd: Math.min(24, t + 2.4), who: kind === 'give' ? a.by : other, to: kind === 'give' ? other : a.by, what: a.what, units: a.units || 0, color: materialColor(a.what) };
        if (night) e.t1 = Math.min(24, e.t1);
        fx.push(e);
      }
    } else if (kind === 'force') {
      const other = a.to?.[0];
      if (other) {
        fx.push({ sort: 'force', t0: t, t1: Math.min(24, t + 2.4), who: a.by, to: other });
        if (a.units > 0) fx.push({ sort: 'give', t0: Math.min(23.2, t + 0.7), t1: Math.min(24, t + 3.4), who: other, to: a.by, what: a.what, units: a.units, color: materialColor(a.what) });
      }
    } else if (kind === 'program') {
      const m = machine(number);
      m.from = t; m.sort = m.sort || kindFromWords(a.text);
      if (!m.data) { m.data = { id: number, kind: m.sort, x: a.at?.[0], y: a.at?.[1], strength: 0 }; m.strength = 0; m.per = 24; }
      if (!m.placed) { m.x = a.at[0]; m.y = a.at[1]; m.placed = true; }
      if (a.hour > 0) sign(a.by, t, SIGNS.tool);
      fx.push({ sort: 'begun', t0: t, t1: t + 1.6, who: `program ${number}`, color: WHITE });
    } else if (kind === 'build') {
      const m = machine(number);
      if (!m.placed) { m.x = a.at[0]; m.y = a.at[1]; m.placed = true; m.from = t; m.sort = 'dig'; m.data = { id: number, kind: 'dig', strength: 0 }; m.strength = 0; m.per = 24; }
      const t1 = t + (d || Math.min(1.5, Math.max(0.5, a.next - t)));
      m.grows.push({ t0: t, t1, matter: a.units || 0 });
      fx.push({ sort: 'build', t0: t, t1: t1 + 0.5, done: t1, who: a.by, to: `program ${number}`, units: a.units || 0, what: a.what, color: materialColor(a.what) });
    } else if (kind === 'removed') {
      const m = machine(number);
      if (!m.placed) { m.x = a.at[0]; m.y = a.at[1]; m.placed = true; m.sort = 'dig'; m.data = { id: number, kind: 'dig', strength: 1 }; m.strength = 1; m.per = 24; }
      m.until = t + 1.2; m.leaves = t;
      sign(a.by, t, SIGNS.tool);
    } else if (kind === 'broken') {
      const m = machine(number);
      if (m.placed) { m.leaves = Math.min(t, 22.7); m.until = m.leaves + 1.2; if (!m.data) { m.data = { id: number, kind: 'dig', strength: 0 }; m.strength = 0; m.per = 24; m.sort = 'dig'; } }
    } else if (kind === 'orders') {
      const to = (a.to || []).filter((n) => n !== a.by);
      if (to.length) fx.push({ sort: 'say', t0: t, t1: t + 1.5, callEnd: Math.min(24, t + 2.1), who: a.by, to, near: to.length > 6, color: AMBER, isOrder: true, text: clipCallout(a.text, 38) }); else sign(a.by, t, SIGNS.tool);
    } else if (kind === 'asleep' || kind === 'woke' || kind === 'died') {
      const who = a.by || a.name;
      turnOf(who, kind, t, d ?? 1);
      fx.push({ sort: kind, t0: t, t1: kind === 'died' ? 24.01 : Math.min(24.01, t + 1.8), who, last: d ?? 1 });
    } else if (kind === 'born') {
      for (const child of a.to || []) {
        const m = person(child);
        if (!m.placed) { m.x = a.at[0]; m.y = a.at[1]; m.placed = true; }
        turnOf(child, 'born', t, d ?? 1);
        fx.push({ sort: 'woke', t0: t, t1: t + 1.8, who: child, last: d ?? 1 });
      }
    } else if (kind === 'picked up') {
      fx.push({ sort: 'pickup', t0: t, t1: t + 1.2, who: a.by, color: materialColor(a.what), units: a.units || 0 });
    } else if (kind === 'relay') {
      fx.push({ sort: 'relay', t0: t, t1: Math.min(24, t + 2.2), id: a.id ?? a.number, at: a.at, who: a.by, reward: a.reward || a.units || 0 });
    } else if (kind === 'anomaly') {
      fx.push({ sort: 'relay', t0: t, t1: Math.min(24, t + 2.6), id: a.id, at: a.at, who: a.by, reward: 0 });
    } else if (kind === 'signal') {
      for (const to of a.to || []) fx.push({ sort: 'say', t0: t, t1: Math.min(24, t + 2.0), who: a.by, to, text: a.text || '' });
    } else if (kind === 'book') sign(a.by, t, SIGNS.book);
    else if (kind === 'wrote') sign(a.by, t, SIGNS.page);
    else if (kind === 'open' || kind === 'lock') sign(a.by, t, SIGNS.lock);
    else if (kind === 'rewrite') sign(a.by, t, SIGNS.tool);
    else if (kind === 'guard') sign(a.by, t, SIGNS.shield);
    else if (kind === 'read') sign(a.by, t, SIGNS.eye);
    else if (kind === 'looked up') sign(a.by, t, SIGNS.search);
    else if (kind === 'refused') sign(a.by, t, SIGNS.no);
  }
  // those who neither fell asleep nor woke are as the snapshot has them
  if (day) for (const m of people.values()) if (!m.turns.length) m.asleep = Boolean(about.get(m.name)) && !about.get(m.name).awake;
  // a machine in an evening snapshot already holds what was added during the day
  for (const m of machines.values()) {
    m.base = (m.strength || 0) - (late && m.data ? m.grows.reduce((s, g) => s + g.matter, 0) / m.per : 0);
    // one that is begun today starts from nothing, unless it was put there whole, as on the first day
    if (m.base < 0 || (m.from > 0 && (!late || m.grows.length))) m.base = 0;
  }

  // where in its square each one stands: a place is taken when one sets out for it and free when its holder leaves
  for (const [group, places] of [[people, PLACES], [machines, MACHINE_PLACES]]) {
    const taken = new Map();
    const at = (x, y) => { const k = `${x},${y}`; if (!taken.has(k)) taken.set(k, new Set()); return taken.get(k); };
    const list = [...group.values()].filter((m) => m.placed);
    const morning = restingPlaces(list.filter((m) => m.from <= 0).map((m) => [m, m.x, m.y]), places.length);
    for (const m of list) { const set = at(m.x, m.y); m.place = morning.get(m) ?? freePlace(set, m.wish ?? 0, places.length); set.add(m.place); }
    const evening = restingPlaces(list.filter((m) => m.until >= 24 && !m.turns.some((q) => q.sort === 'died')).map((m) => [m, ...m.squareAt(24)]), places.length);
    const steps = [];
    for (const m of list) for (const w of m.walks) steps.push([w.t0, m, w]);
    steps.sort((a, b) => a[0] - b[0]);
    const now = new Map(list.map((m) => [m, m.place]));
    for (const [, m, w] of steps) {
      at(w.x0, w.y0).delete(now.get(m));
      const wish = w === m.walks[m.walks.length - 1] ? evening.get(m) : undefined;
      const set = at(w.x1, w.y1); const p = freePlace(set, wish ?? m.wish ?? 0, places.length); set.add(p);
      w.p0 = now.get(m); w.p1 = p; now.set(m, p);
    }
    // the few who do not stand where the next morning has them in their square step aside before midnight
    for (const [m, p] of evening) {
      if (now.get(m) === p) continue;
      const last = m.walks[m.walks.length - 1]; const t0 = Math.max(23.2, last ? last.t1 : 0);
      if (t0 >= 23.95) { last.p1 = p; continue; }
      const [x, y] = m.squareAt(24);
      m.walks.push({ t0, t1: Math.min(24, t0 + 0.7), x0: x, y0: y, x1: x, y1: y, p0: now.get(m), p1: p });
    }
  }
  for (const m of [...people.values(), ...machines.values()]) if (!m.placed) (m.kind === 'agent' ? people : machines).delete(m.kind === 'agent' ? m.name : m.id);
  fx.sort((a, b) => a.t0 - b.t0);

  // Worn footpaths: aggregate frequent walking segments from ways/walks (machines pack dirt heavier than feet).
  const trailMap = new Map();
  const addSeg = (ax, ay, bx, by, w) => {
    const dist = Math.hypot(bx - ax, by - ay);
    if (dist < 0.1 || dist > 18) return;
    const fwd = ax < bx || (ax === bx && ay <= by);
    const x0 = fwd ? ax : bx; const y0 = fwd ? ay : by;
    const x1 = fwd ? bx : ax; const y1 = fwd ? by : ay;
    const k = `${x0},${y0}:${x1},${y1}`;
    const cur = trailMap.get(k);
    if (cur) cur.w += w;
    else trailMap.set(k, { x0, y0, x1, y1, w });
  };
  for (const m of [...people.values(), ...machines.values()]) {
    const w = m.kind === 'machine' ? 1.8 : 1.0;
    for (const walk of m.walks) {
      if (walk.path && walk.path.length > 1) {
        for (let i = 1; i < walk.path.length; i++) {
          addSeg(walk.path[i - 1].x, walk.path[i - 1].y, walk.path[i].x, walk.path[i].y, w);
        }
      } else {
        addSeg(walk.x0, walk.y0, walk.x1, walk.y1, w);
      }
    }
  }
  if (!trailMap.size) {
    for (const e of fx) {
      if (e.sort !== 'give') continue;
      const a = people.get(e.who) || machines.get(programNumber(e.who));
      const b = people.get(e.to) || machines.get(programNumber(e.to));
      if (a && b && Math.hypot(a.x - b.x, a.y - b.y) <= 6) addSeg(a.x, a.y, b.x, b.y, 0.8);
    }
  }
  const trails = [...trailMap.values()].sort((a, b) => b.w - a.w).slice(0, 140);

  return { people, machines, fx, dusk, trails, find: (name) => { const n = programNumber(name); return n === null ? people.get(name) : machines.get(n); } };
}

// ---------------------------------------------------------------------------
// The engine
// ---------------------------------------------------------------------------
export class UnifiedPlanetEngine {
  constructor(canvas, overlayCanvas) {
    this.canvas = canvas;
    this.overlayCanvas = overlayCanvas;
    this.overlayCtx = overlayCanvas ? overlayCanvas.getContext('2d') : null;
    this.ready = false;
    this.worldSize = 200;
    this.minimapAlbedo = null; // the small picture of the ground, made with it

    // One camera from orbit (165) down to the ground (10)
    this.camLon = Math.PI * 0.94;
    this.camLat = 0.18;
    this.camAlt = 128;
    this.targetAlt = 128;
    this.targetLon = null;
    this.targetLat = null;
    this.camYaw = 0.0;
    this.extraTilt = 0.0;
    this.viewPanX = 0.0;
    this.viewPanY = 0.0;
    this.targetPanX = 0.0;
    this.targetPanY = 0.0;
    this.autoSpin = true;
    this.keys = new Set();
    this.followed = null;

    this.layers = { arcs: true, resources: true, grid: true, labels: true, callouts: true, trails: true, aquifers: true, clouds: true };

    this.dayActs = null; this.dayBefore = null;
    this.hour = null;
    this.plan = null;
    this.figures = []; // beings and machines as they were drawn last, for clicks, labels and the minimap
    this._beacons = [];
    this._planOf = [];
    this._tileCrowd = new Map();
    this._trailStamps = [];
    this._trailsOf = null;
    this._relays = [];
    this._labelSpots = new Map();
    this._textWidth = new Map();
    this._tmp = Array.from({ length: 8 }, () => new THREE.Vector3());
    this._q = new THREE.Color();
    this.stats = { groundMs: 0, planMs: 0 };

    this._initThree();
  }

  _initThree() {
    if (!this.canvas) return;
    try {
      this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, powerPreference: 'high-performance' });
    } catch (err) {
      console.error('WORLD LAB Three.js init failed:', err);
      return;
    }
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.18;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x030810);
    this.camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.35, 1200);

    this.sunDir = this._lonLatToVec(Math.PI + 0.55, 0.42);
    this.shared = { uSun: { value: this.sunDir }, uNight: { value: 1.0 }, uDay: { value: 1.0 } };

    this._buildStarfield();
    this._buildAir();
    this._buildBatches();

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
      const r = 420 + Math.random() * 240;
      const theta = Math.random() * TAU;
      const phi = Math.acos(2 * Math.random() - 1);
      pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      pos[i * 3 + 1] = r * Math.cos(phi);
      pos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
      const tint = Math.random();
      const b = 0.25 + Math.random() ** 3 * 0.75;
      col[i * 3] = (tint < 0.18 ? 0.72 : 1.0) * b;
      col[i * 3 + 1] = (tint < 0.12 ? 0.88 : 0.96) * b;
      col[i * 3 + 2] = (tint > 0.85 ? 0.75 : 1.0) * b;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    this.stars = new THREE.Points(geo, new THREE.PointsMaterial({ size: 1.8, vertexColors: true, transparent: true, opacity: 0.9, sizeAttenuation: true }));
    this.scene.add(this.stars);
  }

  _buildAir() {
    // thin veils of dust, which fade when one dives below them
    const loader = new THREE.TextureLoader();
    const veil = loader.load('/world_lab/assets/planet/clouds.jpg', (t) => { t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; });
    this.cloudMat = new THREE.ShaderMaterial({
      vertexShader: DUST_VERT, fragmentShader: DUST_FRAG, transparent: true, depthWrite: false,
      uniforms: { uMask: { value: veil }, uThick: { value: 0.3 }, ...this.shared },
    });
    this.cloudMesh = new THREE.Mesh(new THREE.SphereGeometry(PLANET_R + 3.0, 96, 64), this.cloudMat);
    this.cloudMesh.renderOrder = 4;
    this.scene.add(this.cloudMesh);

    const high = PLANET_R + 9;
    this.airMesh = new THREE.Mesh(new THREE.SphereGeometry(high, 72, 48), new THREE.ShaderMaterial({
      vertexShader: AIR_VERT, fragmentShader: AIR_FRAG, side: THREE.BackSide, transparent: true, depthWrite: false,
      blending: THREE.AdditiveBlending, uniforms: { uLow: { value: PLANET_R }, uHigh: { value: high }, ...this.shared },
    }));
    this.airMesh.renderOrder = 1;
    this.scene.add(this.airMesh);
  }

  _buildBatches() {
    const loader = new THREE.TextureLoader();
    const load = (url) => {
      const t = loader.load(url);
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = 4;
      return t;
    };
    const base = '/world_lab/assets';
    const figure = (url, opts) => { const b = new FigureBatch(load(url), this.shared, opts); this.scene.add(b.mesh); return b; };
    this.buildings = Object.fromEntries(KINDS.map((k) => [k, figure(`${base}/buildings/${k}.png`, { anchor: [0.5, 0.09] })]));
    this.units = Object.fromEntries(['deepseek41', 'qwen4', 'inkling2mini', 'gptoss120b', 'gemma4', 'kimi31pro'].map((k) => [k, figure(`${base}/units/${k}.png`, { anchor: [0.5, 0.07] })]));
    this.pods = figure(`${base}/units/stasis.png`, { anchor: [0.5, 0.2] });
    // Varied 3D-CGI geological & organic deposit sprites (no single recycled crystal for all materials)
    this.resSprites = {
      mineral: figure(`${base}/resources/mineral.png`, { anchor: [0.5, 0.12], stainLightOnly: true, room: 256 }),
      deep: figure(`${base}/resources/deep.png`, { anchor: [0.5, 0.12], stainLightOnly: true, room: 128 }),
      salt: figure(`${base}/resources/salt.png`, { anchor: [0.5, 0.12], stainLightOnly: true, room: 256 }),
      ore_rock: figure(`${base}/resources/ore_rock.png`, { anchor: [0.5, 0.12], stainLightOnly: true, room: 512 }),
      coal_vent: figure(`${base}/resources/coal_vent.png`, { anchor: [0.5, 0.12], stainLightOnly: true, room: 256 }),
      timber_scrub: figure(`${base}/resources/timber_scrub.png`, { anchor: [0.5, 0.14], stainLightOnly: true, room: 512 }),
      clay_mesa: figure(`${base}/resources/clay_mesa.png`, { anchor: [0.5, 0.12], stainLightOnly: true, room: 256 }),
    };
    this.crystals = this.resSprites.salt;
    // Four bespoke 3D-CGI Frontier Anomaly monument landmarks
    this.anomSprites = {
      vitrified_ring: figure(`${base}/resources/anom_ring.png`, { anchor: [0.5, 0.12], room: 32 }),
      pitch_dome: figure(`${base}/resources/anom_dome.png`, { anchor: [0.5, 0.12], room: 32 }),
      grooved_monolith: figure(`${base}/resources/anom_monolith.png`, { anchor: [0.5, 0.10], room: 32 }),
      luminescent_sink: figure(`${base}/resources/anom_sink.png`, { anchor: [0.5, 0.12], room: 32 }),
    };
    this.signs = new FigureBatch(makeSignSheet(), this.shared, { cells: 4, anchor: [0.5, 0.1], solid: false });
    this.onGround = new SoftBatch(2, 2048);
    this.inAir = new SoftBatch(6, 512);
    this.ribbons = new RibbonBatch(1024);
    this.scene.add(this.signs.mesh, this.onGround.mesh, this.inAir.mesh, this.ribbons.mesh);
    this.batches = [
      ...Object.values(this.buildings),
      ...Object.values(this.units),
      this.pods,
      ...Object.values(this.resSprites),
      ...Object.values(this.anomSprites),
      this.signs,
      this.onGround,
      this.inAir,
      this.ribbons,
    ];

    // close-up detail: first without, then with the pictures of sand and rock
    const [tile, slopes] = makeDetailTile();
    this.detail = { value: tile }; this.slopes = { value: slopes };
    const image = (url) => new Promise((done) => { const i = new Image(); i.onload = () => done(i); i.onerror = () => done(null); i.src = url; });
    Promise.all([image(`${base}/planet/ground_desert.jpg`), image(`${base}/planet/ground_basalt.jpg`)]).then(([desert, basalt]) => {
      if (!this.ready) return;
      this.detail.value.dispose(); this.slopes.value.dispose();
      [this.detail.value, this.slopes.value] = makeDetailTile({ desert, basalt });
    });
  }

  // ------------------------------------------------------------------ the ground
  _syncGround(terrain) {
    if (!terrain || terrain === this._terrain) return;
    this._terrain = terrain;
    const key = groundKey(terrain);
    if (key === this._groundKey) return;
    this._groundKey = key;
    this.worldSize = Math.max(4, Number(terrain.size) || 200);
    this._dropGround();

    const g = paintGround(terrain);
    const tex = (data, w, h, srgb) => {
      const t = new THREE.DataTexture(data, w, h, THREE.RGBAFormat);
      if (srgb) t.colorSpace = THREE.SRGBColorSpace;
      t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping;
      t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
      t.anisotropy = 8; t.needsUpdate = true;
      // the pixels are not needed here once they are on the graphics card
      t.onUpdate = () => { t.image = { data: null, width: w, height: h }; t.onUpdate = null; };
      return t;
    };
    this._depth = g.depth;
    this._glowData = new Uint8Array(g.depth.w * g.depth.h * 4);
    const glow = new THREE.DataTexture(this._glowData, g.depth.w, g.depth.h, THREE.RGBAFormat);
    glow.wrapS = THREE.RepeatWrapping; glow.magFilter = THREE.LinearFilter; glow.minFilter = THREE.LinearFilter;
    this._storesOf = null;

    // heights on the corners of the mesh, so that things stand on what is drawn and not on what was meant
    const n = MESH_U + 1;
    const heights = new Float32Array(n * (MESH_V + 1));
    for (let j = 0; j <= MESH_V; j++) {
      const y = clamp((j / MESH_V) * g.heightH - 0.5, 0, g.heightH - 1); const j0 = Math.floor(y); const j1 = Math.min(g.heightH - 1, j0 + 1); const ty = y - j0;
      for (let i = 0; i <= MESH_U; i++) {
        const x = ((i % MESH_U) / MESH_U) * g.heightW - 0.5; const i0 = (Math.floor(x) + g.heightW) % g.heightW; const i1 = (i0 + 1) % g.heightW; const tx = x - Math.floor(x);
        const a = g.height[j0 * g.heightW + i0] * (1 - tx) + g.height[j0 * g.heightW + i1] * tx;
        const b = g.height[j1 * g.heightW + i0] * (1 - tx) + g.height[j1 * g.heightW + i1] * tx;
        heights[j * n + i] = a + (b - a) * ty;
      }
    }
    // one height at each pole
    for (const j of [0, MESH_V]) { let s = 0; for (let i = 0; i < MESH_U; i++) s += heights[j * n + i]; heights.fill(s / MESH_U, j * n, j * n + n); }
    this._heights = heights;

    const pos = new Float32Array(n * (MESH_V + 1) * 3); const uv = new Float32Array(n * (MESH_V + 1) * 2);
    for (let j = 0; j <= MESH_V; j++) {
      const th = (j / MESH_V) * Math.PI; const s = Math.sin(th); const c = Math.cos(th);
      for (let i = 0; i <= MESH_U; i++) {
        const ph = (i / MESH_U) * TAU; const o = j * n + i; const r = PLANET_R + heights[o];
        pos[o * 3] = -Math.cos(ph) * s * r; pos[o * 3 + 1] = c * r; pos[o * 3 + 2] = Math.sin(ph) * s * r;
        uv[o * 2] = i / MESH_U; uv[o * 2 + 1] = j / MESH_V;
      }
    }
    const index = new Uint32Array(MESH_U * MESH_V * 6); let q = 0;
    for (let j = 0; j < MESH_V; j++) {
      for (let i = 0; i < MESH_U; i++) {
        const a = j * n + i; const b = a + 1; const c = a + n; const d = c + 1;
        index[q++] = b; index[q++] = a; index[q++] = c; index[q++] = b; index[q++] = c; index[q++] = d;
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setIndex(new THREE.BufferAttribute(index, 1));
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), PLANET_R + 4);
    this.landMat = new THREE.ShaderMaterial({
      vertexShader: GROUND_VERT, fragmentShader: GROUND_FRAG,
      uniforms: {
        uColour: { value: tex(g.colour, g.W, g.H, true) }, uRelief: { value: tex(g.relief, g.W, g.H, false) },
        uCharacter: { value: tex(g.character, g.charW, g.charH, false) }, uGlow: { value: glow }, uDetail: this.detail, uSlopes: this.slopes,
        uNear: { value: 0 }, uTime: { value: 0 }, uSize: { value: this.worldSize }, uGrid: { value: 1 }, uGlowOn: { value: 1 },
        uMap: { value: new THREE.Vector4(MAP.u0, MAP.v0, MAP.u1, MAP.v1) }, ...this.shared,
      },
    });
    this.landMesh = new THREE.Mesh(geo, this.landMat);
    this.landMesh.renderOrder = 0;
    this.scene.add(this.landMesh);
    this._scatterRocks(g, terrain);
    this.minimapAlbedo = g.small;

    const tileW = ((MAP.u1 - MAP.u0) * TAU * PLANET_R) / this.worldSize; const tileH = ((MAP.v1 - MAP.v0) * Math.PI * PLANET_R) / this.worldSize;
    this.tile = { w: tileW, h: tileH, unit: clamp(Math.min(tileH, tileW * 0.6), 1.5, 6) };
    this.stats.groundMs = Math.round(g.ms);
  }

  _dropGround() {
    this.followed = null;
    if (!this.landMesh) return;
    this.scene.remove(this.landMesh, this.rocks);
    this.landMesh.geometry.dispose();
    for (const k of ['uColour', 'uRelief', 'uCharacter', 'uGlow']) this.landMat.uniforms[k].value.dispose();
    this.landMat.dispose();
    this.rocks.geometry.dispose(); this.rocks.material.dispose(); this.rocks.dispose();
    this.landMesh = this.landMat = this.rocks = null;
    this._tileCrowd.clear(); this._trailStamps = []; this._trailsOf = null;
    this._labelSpots.clear(); this._textWidth.clear();
  }

  _scatterRocks(g, terrain) {
    const geo = new THREE.IcosahedronGeometry(0.42, 1);
    const p = geo.attributes.position; const v = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      v.multiplyScalar(0.78 + 0.26 * Math.sin(v.x * 7.3 + v.y * 5.1) * Math.cos(v.z * 6.7) + 0.16 * Math.sin(v.y * 13.1 - v.z * 9.4));
      if (v.y < 0) v.y *= 0.45;
      p.setXYZ(i, v.x, v.y, v.z);
    }
    geo.computeVertexNormals();
    const rand = g.rand; const many = 900;
    const mat = new THREE.ShaderMaterial({ vertexShader: ROCK_VERT, fragmentShader: ROCK_FRAG, uniforms: { ...this.shared } });
    const mesh = new THREE.InstancedMesh(geo, mat, many);
    const size = this.worldSize; const busy = new Set((terrain.sites || []).map((s) => `${s.x},${s.y}`));
    const o = new THREE.Object3D(); const c = new THREE.Color(); const spin = new THREE.Quaternion();
    let n = 0;
    for (let tries = 0; tries < many * 8 && n < many; tries++) {
      const u = rand(); const vv = Math.acos(1 - 2 * rand()) / Math.PI;
      const k = (Math.floor(vv * g.charH) * g.charW + Math.floor(u * g.charW)) * 4;
      if (rand() > 0.10 + (g.character[k + 2] / 255) * 0.9) continue;
      const gx = ((u - MAP.u0) / (MAP.u1 - MAP.u0)) * size; const gy = ((vv - MAP.v0) / (MAP.v1 - MAP.v0)) * size;
      if (busy.has(`${Math.floor(gx)},${Math.floor(gy)}`) && Math.hypot(fract(gx) - 0.5, fract(gy) - 0.5) < 0.4) continue;
      const nrm = this._uvToNormal(u, vv);
      o.position.copy(nrm).multiplyScalar(PLANET_R + this._sampleHeightUV(u, vv) - 0.04);
      o.quaternion.setFromUnitVectors(WORLD_UP, nrm).multiply(spin.setFromAxisAngle(WORLD_UP, rand() * TAU));
      const big = 0.25 + 1.15 * rand() ** 3;
      o.scale.set(big * (0.8 + rand() * 0.5), big * (0.5 + rand() * 0.6), big * (0.8 + rand() * 0.5));
      o.updateMatrix(); mesh.setMatrixAt(n, o.matrix);
      const q = (Math.floor(vv * g.H) * g.W + Math.floor(u * g.W)) * 4; const f = (0.95 + rand() * 0.45) / 255;
      mesh.setColorAt(n, c.setRGB(g.colour[q] * f, g.colour[q + 1] * f, g.colour[q + 2] * f, THREE.SRGBColorSpace));
      n++;
    }
    mesh.count = n; mesh.frustumCulled = false; mesh.renderOrder = 0;
    this.rocks = mesh;
    this.scene.add(mesh);
  }

  // How brightly the deep stores shine through the ground, from how full they are.
  // A world without stores has energy deep below all the same; it glows alike on all days, for no one counts it.
  _syncStores(stores) {
    if (!this._depth || stores === this._storesOf) return;
    this._storesOf = stores;
    const full = this._depth.lasting ? [0.62] : (stores || []).map((s) => Math.pow(clamp((s.pct ?? 0) / 92, 0, 1), 1.25));
    const { store, strength } = this._depth; const d = this._glowData;
    for (let i = 0; i < store.length; i++) {
      const s = store[i] >= 0 && full[store[i]] !== undefined ? strength[i] : 0; const f = s ? full[store[i]] : 0;
      d[i * 4] = 255 * Math.min(1, s * f * 0.8); d[i * 4 + 1] = 255 * Math.min(1, s * (1 - f) * 0.9); d[i * 4 + 3] = 255;
    }
    this.landMat.uniforms.uGlow.value.needsUpdate = true;
  }

  // ------------------------------------------------------------------ places
  _sampleHeightUV(u, v) {
    if (!this._heights) return 0.25;
    const x = fract(u) * MESH_U; const y = clamp(v, 0, 1) * MESH_V; const n = MESH_U + 1;
    const i = Math.min(MESH_U - 1, Math.floor(x)); const j = Math.min(MESH_V - 1, Math.floor(y)); const tx = x - i; const ty = y - j;
    const h = this._heights; const o = j * n + i;
    // the same two triangles as in the mesh
    const a = h[o]; const b = h[o + 1]; const c = h[o + n]; const d = h[o + n + 1];
    return tx + ty < 1 ? a + (b - a) * tx + (c - a) * ty : d + (c - d) * (1 - tx) + (b - d) * (1 - ty);
  }

  // The globe is laid out like three's spheres: u runs round it, v from the north pole (0) to the south pole (1).
  _uvToNormal(u, v, into = new THREE.Vector3()) {
    const ph = u * TAU; const th = clamp(v * Math.PI, 0.001, Math.PI - 0.001); const s = Math.sin(th);
    return into.set(-Math.cos(ph) * s, Math.cos(th), Math.sin(ph) * s);
  }

  _lonLatToVec(lon, lat) {
    return this._uvToNormal(lon / TAU, 0.5 - lat / Math.PI);
  }

  /** The middle of a square of the map, as a place on the globe. */
  gridToUV(gx, gy) {
    const size = Math.max(1, this.worldSize);
    return { u: MAP.u0 + ((gx + 0.5) / size) * (MAP.u1 - MAP.u0), v: MAP.v0 + ((gy + 0.5) / size) * (MAP.v1 - MAP.v0) };
  }

  gridToLonLat(gx, gy) {
    const { u, v } = this.gridToUV(gx, gy);
    return { lon: u * TAU, lat: (0.5 - v) * Math.PI };
  }

  /** The square below a point of the globe, or null outside the map. */
  normalToGrid(n) {
    const len = n.length() || 1;
    let ph = Math.atan2(n.z, -n.x); if (ph < 0) ph += TAU;
    const u = ph / TAU; const v = Math.acos(clamp(n.y / len, -1, 1)) / Math.PI; const size = Math.max(1, this.worldSize);
    const x = Math.floor(((u - MAP.u0) / (MAP.u1 - MAP.u0)) * size); const y = Math.floor(((v - MAP.v0) / (MAP.v1 - MAP.v0)) * size);
    return x >= 0 && y >= 0 && x < size && y < size ? { x, y } : null;
  }

  // ------------------------------------------------------------------ the camera
  slewTo(gx, gy, newAlt = null) {
    const { lon, lat } = this.gridToLonLat(gx, gy);
    this.followed = null;
    this.targetLon = lon;
    this.targetLat = clamp(lat, -1.22, 1.22);
    this.targetPanX = 0;
    this.targetPanY = 0;
    this.autoSpin = false;
    if (newAlt !== null) this.targetAlt = clamp(newAlt, 10, 165);
  }

  diveTo(gx, gy, alt = 22) { this.slewTo(gx, gy, alt); }

  pullToOrbit(alt = 132) { this.targetAlt = alt; this.extraTilt = 0; this.targetPanX = 0; this.targetPanY = 0; }

  isGroundMode() { return this.camAlt < 54; }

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
    this.followed = null;
    const sens = (this.camAlt / PLANET_R) * 0.0042;
    const c = Math.cos(this.camYaw); const s = Math.sin(this.camYaw);
    const dLon = ((-dx * c - dy * s) * sens) / Math.max(0.32, Math.cos(this.camLat));
    const dLat = (dy * c - dx * s) * sens;
    this.camLon = (this.camLon + dLon + TAU) % TAU;
    this.camLat = clamp(this.camLat + dLat, -1.22, 1.22);
  }

  orbitDelta(dx, dy) {
    this.camYaw -= dx * 0.0065;
    this.extraTilt = clamp(this.extraTilt - dy * 0.0045, -0.32, 0.38);
  }

  /** Slide the entire world laterally / up-down in the viewport (1:1 with screen pixels). */
  translateWorldDelta(dx, dy) {
    this.autoSpin = false;
    this.followed = null;
    const h = Math.max(240, this._view?.h || this.canvas?.clientHeight || 800);
    const w = Math.max(320, this._view?.w || this.canvas?.clientWidth || 1280);
    const maxX = 0.85 * (w / h);
    const maxY = 0.85;
    this.viewPanX = clamp(this.viewPanX + dx / h, -maxX, maxX);
    this.viewPanY = clamp(this.viewPanY + dy / h, -maxY, maxY);
    this.targetPanX = this.viewPanX;
    this.targetPanY = this.viewPanY;
  }

  resetViewPan() {
    this.targetPanX = 0;
    this.targetPanY = 0;
  }

  zoomByFactor(factor) { this.targetAlt = clamp(this.targetAlt / factor, 10, 165); }

  addMoveBeacon(gx, gy) {
    if (this.ready) this._beacons.push({ gx, gy, since: performance.now() });
  }

  /** Bring a being or a machine ("program 3") into view where it is at this hour. True if it is there. */
  focusOn(name, alt = null) {
    const m = this.plan?.find(name);
    if (!m) return false;
    if (!m.seen) this._place(m, this.hour ?? 0); // a new day, not drawn yet
    this.followed = null; this.autoSpin = false;
    this.targetLon = m.u * TAU; this.targetLat = clamp((0.5 - m.v) * Math.PI, -1.22, 1.22);
    this.targetPanX = 0; this.targetPanY = 0;
    if (alt !== null) this.targetAlt = clamp(alt, 10, 165);
    return true;
  }

  /** Keep a being or a machine in view while it walks; null, or any drag, lets go of it. */
  follow(name, alt = null) {
    if (!name) { this.followed = null; return true; }
    if (!this.focusOn(name, alt)) return false;
    this.followed = name;
    return true;
  }

  // ------------------------------------------------------------------ the day and its hours
  /** The acts of a day as /api/archive/day gives them, or null for a still picture of the snapshot. */
  setDayActs(day, before = null) { this.dayActs = day || null; this.dayBefore = before; }

  /** The hour to show, from 0 to 24. Everything drawn follows from the acts up to it. */
  setHour(hour) { this.hour = clamp(Number(hour) || 0, 0, 24); }

  syncSnapshot(snapshot) {
    if (!this.ready || !snapshot) return;
    this._syncGround(snapshot.terrain);
    this._syncStores(snapshot.stores || snapshot.terrain?.stores || null);
    const day = this.dayActs && Number(this.dayActs.day) === Number(snapshot.day) ? this.dayActs : null;
    const of = [snapshot.people, snapshot.machines, day, this._groundKey];
    if (this.plan && this._planBefore === this.dayBefore && of.every((x, i) => x === this._planOf[i])) return;
    this._planOf = of; this._planBefore = this.dayBefore;
    const t = performance.now();
    this.plan = planDay(snapshot, day, this.dayBefore);
    this.plan.still = !day;
    this.stats.planMs = Math.round((performance.now() - t) * 10) / 10;
  }

  // Zoom-aware hub fan-out so multi-machine / multi-being tiles spread cleanly up close while staying true from orbit.
  _crowdSpread(kind, gx, gy) {
    const c = this._tileCrowd.get(`${Math.round(gx)},${Math.round(gy)}`);
    if (!c) return { sx: 1, sy: 1, dy: 0, scale: 1 };
    const near = ease((68 - this.camAlt) / 50);
    if (near <= 0.001) return { sx: 1, sy: 1, dy: 0, scale: 1 };
    if (kind === 'machine') {
      if (c.m <= 1) return { sx: 1, sy: 1, dy: 0, scale: 1 };
      const boost = near * Math.min(0.88, 0.42 * (c.m - 1));
      return {
        sx: 1 + boost,
        sy: 1 + boost * 0.92,
        dy: -0.05 * near,
        scale: 1 - near * Math.min(0.18, 0.055 * (c.m - 1)),
      };
    }
    const total = c.p + c.m;
    if (total <= 1) return { sx: 1, sy: 1, dy: 0, scale: 1 };
    const boost = near * Math.min(0.76, 0.22 * (total - 1));
    const push = c.m >= 1 ? (0.17 + Math.min(0.16, 0.055 * (c.m - 1))) * near : 0;
    return { sx: 1 + boost, sy: 1 + boost * 0.72, dy: push, scale: 1 };
  }

  _updateTileCrowd(h) {
    this._tileCrowd.clear();
    if (!this.plan) return;
    const bump = (x, y, field) => {
      const k = `${Math.round(x)},${Math.round(y)}`;
      let c = this._tileCrowd.get(k);
      if (!c) { c = { m: 0, p: 0, x: Math.round(x), y: Math.round(y) }; this._tileCrowd.set(k, c); }
      c[field] += 1;
    };
    for (const m of this.plan.machines.values()) {
      if (h < m.from || h >= m.until) continue;
      let walk = null;
      for (let i = m.walks.length - 1; i >= 0; i--) if (h >= m.walks[i].t0) { walk = m.walks[i]; break; }
      if (walk && h < walk.t1) continue;
      bump(walk ? walk.x1 : m.x, walk ? walk.y1 : m.y, 'm');
    }
    for (const m of this.plan.people.values()) {
      if (h < m.from) continue;
      let dead = false;
      for (const q of m.turns) { if (h < q.t0) break; if (q.sort === 'died' && h >= q.t1) dead = true; }
      if (dead) continue;
      let walk = null;
      for (let i = m.walks.length - 1; i >= 0; i--) if (h >= m.walks[i].t0) { walk = m.walks[i]; break; }
      if (walk && h < walk.t1) continue;
      bump(walk ? walk.x1 : m.x, walk ? walk.y1 : m.y, 'p');
    }
  }

  // Where a mover is at an hour: fills in its place on the globe.
  _place(m, h) {
    const places = m.kind === 'agent' ? PLACES : MACHINE_PLACES;
    let walk = null;
    for (let i = m.walks.length - 1; i >= 0; i--) if (h >= m.walks[i].t0) { walk = m.walks[i]; break; }
    let x = m.x; let y = m.y; let p = places[m.place];
    let ox = p[0]; let oy = p[1];
    m.walking = null;
    let spread = null;
    if (walk) {
      const b = places[walk.p1];
      if (h >= walk.t1) {
        x = walk.x1; y = walk.y1; ox = b[0]; oy = b[1];
        spread = this._crowdSpread(m.kind, x, y);
      } else {
        ({ x, y, ox, oy, dx: m.dx, dy: m.dy, steps: m.steps } = wayAt(walk, h, places));
        m.walking = walk;
        const f = clamp((h - walk.t0) / Math.max(0.01, walk.t1 - walk.t0), 0, 1);
        const s0 = this._crowdSpread(m.kind, walk.x0, walk.y0);
        const s1 = this._crowdSpread(m.kind, walk.x1, walk.y1);
        const edge = f < 0.25 ? 1 - ease(f / 0.25) : f > 0.75 ? ease((f - 0.75) / 0.25) : 0;
        const ref = f < 0.5 ? s0 : s1;
        spread = { sx: 1 + (ref.sx - 1) * edge, sy: 1 + (ref.sy - 1) * edge, dy: ref.dy * edge, scale: 1 };
      }
    } else {
      spread = this._crowdSpread(m.kind, x, y);
    }
    ox = ox * spread.sx;
    oy = oy * spread.sy + spread.dy;
    m.hubScale = spread.scale;
    m.gx = x; m.gy = y;
    const size = this.worldSize;
    m.u = MAP.u0 + ((x + 0.5 + ox) / size) * (MAP.u1 - MAP.u0);
    m.v = MAP.v0 + ((y + 0.5 + oy) / size) * (MAP.v1 - MAP.v0);
    this._uvToNormal(m.u, m.v, m.nrm);
    m.pos.copy(m.nrm).multiplyScalar(PLANET_R + this._sampleHeightUV(m.u, m.v));
  }

  _syncTrailStamps() {
    if (!this.plan || this.plan === this._trailsOf) return;
    this._trailsOf = this.plan;
    this._trailStamps = [];
    const trails = this.plan.trails || [];
    const maxW = Math.max(1, ...trails.map((tr) => tr.w));
    const size = Math.max(1, this.worldSize);
    for (const tr of trails) {
      const dist = Math.hypot(tr.x1 - tr.x0, tr.y1 - tr.y0);
      const steps = clamp(Math.ceil(dist * 2.6), 2, 18);
      const intensity = clamp(Math.sqrt(tr.w / maxW), 0.28, 1);
      for (let i = 0; i <= steps; i++) {
        const f = i / steps;
        const gx = tr.x0 + (tr.x1 - tr.x0) * f;
        const gy = tr.y0 + (tr.y1 - tr.y0) * f;
        const jitter = (hash(`${tr.x0},${tr.y0},${tr.x1},${tr.y1},${i}`) - 0.5) * 0.08;
        const u = MAP.u0 + ((gx + 0.5 + jitter) / size) * (MAP.u1 - MAP.u0);
        const v = MAP.v0 + ((gy + 0.5 - jitter) / size) * (MAP.v1 - MAP.v0);
        const nrm = this._uvToNormal(u, v);
        const pos = nrm.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v));
        this._trailStamps.push({ pos, nrm, intensity, rScale: 0.24 + 0.14 * intensity });
      }
    }
  }

  _drawTrails() {
    if (!this.layers.trails || this.camAlt > 118) return;
    this._syncTrailStamps();
    const fade = ease((118 - this.camAlt) / 48);
    const unit = this._unit;
    for (const st of this._trailStamps) {
      this.onGround.add(st.pos, st.nrm, unit * st.rScale, TRAIL_DUST, (0.06 + 0.12 * st.intensity) * fade, 0.44);
    }
    // Graded compacted-earth work pads beneath active machine hubs so bases sit firmly on the crust
    const padFade = ease((96 - this.camAlt) / 42);
    if (padFade > 0.01) {
      for (const c of this._tileCrowd.values()) {
        if (c.m <= 0) continue;
        const { u, v } = this.gridToUV(c.x, c.y);
        const n = this._uvToNormal(u, v, this._tmp[1]);
        const pos = this._tmp[2].copy(n).multiplyScalar(PLANET_R + this._sampleHeightUV(u, v));
        const rad = unit * (c.m >= 2 ? 0.85 + Math.min(0.55, 0.18 * (c.m - 1)) : 0.60);
        this.onGround.add(pos, n, rad * 1.18, PAD_RIM, 0.15 * padFade, 0.35);
        this.onGround.add(pos, n, rad, PAD_SOIL, (c.m >= 2 ? 0.34 : 0.24) * padFade, 0.62);
      }
    }
  }

  // ------------------------------------------------------------------ one frame
  render(dt, nowSec, snapshot, selection) {
    if (!this.ready) return;
    const rect = this.canvas.getBoundingClientRect();
    const w = Math.max(320, Math.floor(rect.width)); const h = Math.max(240, Math.floor(rect.height));
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (this.canvas.width !== Math.floor(w * dpr) || this.canvas.height !== Math.floor(h * dpr)) {
      this.renderer.setSize(w, h, false);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
    }
    this._view = { w, h, dpr, pixels: (h * 0.5) / Math.tan((this.camera.fov * Math.PI) / 360) };

    this.syncSnapshot(snapshot);
    if (!this.landMesh) { this.renderer.render(this.scene, this.camera); return; }
    const still = !this.plan || this.plan.still;
    const hour = still ? 0 : this.hour ?? 0;
    this._moveCamera(dt, hour);
    this._light(dt, still && this.hour === null ? null : still && !this.dayActs ? null : this.hour);

    const near = ease((88 - this.camAlt) / 66);
    const un = this.landMat.uniforms;
    un.uNear.value = near; un.uTime.value = nowSec; un.uGrid.value = this.layers.grid ? 1 : 0; un.uGlowOn.value = this.layers.aquifers === false ? 0 : 1;
    this.cloudMesh.visible = Boolean(this.layers.clouds) && this.camAlt > 24;
    this.cloudMesh.rotation.y = nowSec * 0.006;
    this.cloudMat.uniforms.uThick.value = 0.34 * clamp((this.camAlt - 24) / 50, 0, 1);

    for (const b of this.batches) b.clear();
    this.ribbons.view.set(w, h);
    this.figures.length = 0;
    // from orbit figures are drawn larger than life, or they could not be seen; their feet stay where they are
    this._unit = this.tile.unit * (1 + 0.75 * ease((this.camAlt - 34) / 90) * clamp(6 / this.tile.unit, 1, 1.6));
    if (this.plan) {
      this._updateTileCrowd(hour);
      this._drawTrails();
      this._drawFigures(hour, nowSec, still);
      if (this.layers.resources) this._drawCrystals(snapshot);
      this._drawRelays(snapshot, nowSec);
      this._drawAnomalies(snapshot, nowSec);
      this._drawHappenings(hour, nowSec);
      if (still && this.layers.arcs) this._drawArcsOfDay(snapshot.arcs || [], nowSec);
    }
    this._drawMarks(selection, nowSec);
    for (const b of this.batches) b.flush();

    this.renderer.render(this.scene, this.camera);
    this._renderOverlayHUD(w, h, dpr, selection, hour);
  }

  _moveCamera(dt, hour) {
    const step = 1 - Math.exp(-dt * 6.8);
    this.camAlt += (this.targetAlt - this.camAlt) * step;
    this.viewPanX += (this.targetPanX - this.viewPanX) * step;
    this.viewPanY += (this.targetPanY - this.viewPanY) * step;
    if (this.followed) {
      const m = this.plan?.find(this.followed);
      // one who is gone, or not there yet, leaves the camera where it is
      if (m) { this._place(m, hour); this.targetLon = m.u * TAU; this.targetLat = clamp((0.5 - m.v) * Math.PI, -1.22, 1.22); }
    }
    if (this.targetLon !== null && this.targetLat !== null) {
      let dLon = this.targetLon - this.camLon;
      while (dLon > Math.PI) dLon -= TAU;
      while (dLon < -Math.PI) dLon += TAU;
      const dLat = this.targetLat - this.camLat;
      this.camLon = (this.camLon + dLon * step + TAU) % TAU;
      this.camLat += dLat * step;
      if (!this.followed && Math.abs(dLon) < 0.003 && Math.abs(dLat) < 0.003) { this.targetLon = null; this.targetLat = null; }
    } else if (this.autoSpin && this.camAlt > 60) {
      // faster over the back of the globe, where nobody lives
      const back = ease((Math.abs(this.camLon - Math.PI) - 2.1) / 0.6);
      this.camLon = (this.camLon + dt * 0.045 * (1 + 2.5 * back)) % TAU;
    }

    let kx = 0; let ky = 0;
    if (this.keys.has('w') || this.keys.has('arrowup')) ky += 1;
    if (this.keys.has('s') || this.keys.has('arrowdown')) ky -= 1;
    if (this.keys.has('a') || this.keys.has('arrowleft')) kx += 1;
    if (this.keys.has('d') || this.keys.has('arrowright')) kx -= 1;
    if (kx || ky) this.panScreenDelta(kx * dt * 210, ky * dt * 210);
    if (this.keys.has('q')) this.camYaw += 1.4 * dt;
    if (this.keys.has('e')) this.camYaw -= 1.4 * dt;

    const u = fract(this.camLon / TAU); const v = 0.5 - this.camLat / Math.PI;
    const up = this._uvToNormal(u, v);
    const focus = up.clone().multiplyScalar(PLANET_R + Math.max(0.08, this._sampleHeightUV(u, v)));
    const east = new THREE.Vector3().crossVectors(WORLD_UP, up).normalize();
    const north = new THREE.Vector3().crossVectors(up, east).normalize();

    // straight down from orbit, aslant near the ground
    const low = ease((74 - this.camAlt) / 48);
    const tilt = clamp(low * (0.84 + 0.12 * ease((20 - this.camAlt) / 10)) + this.extraTilt * low, 0.02, 1.2);
    const back = north.clone().multiplyScalar(-Math.cos(this.camYaw)).addScaledVector(east, Math.sin(this.camYaw)).normalize();
    this.camera.position.copy(focus).addScaledVector(up, this.camAlt * Math.cos(tilt)).addScaledVector(back, this.camAlt * Math.sin(tilt));
    const approxUp = back.clone().multiplyScalar(-1).lerp(up, low * 0.82).normalize();
    // Apply lateral / vertical world shift along the camera plane (1:1 screen-space drag)
    if (Math.abs(this.viewPanX) > 1e-5 || Math.abs(this.viewPanY) > 1e-5) {
      const viewDir = focus.clone().sub(this.camera.position).normalize();
      const camRight = new THREE.Vector3().crossVectors(viewDir, approxUp).normalize();
      const camUp = new THREE.Vector3().crossVectors(camRight, viewDir).normalize();
      const span = 2 * this.camAlt * Math.tan((this.camera.fov * Math.PI) / 360);
      const shift = camRight.multiplyScalar(-this.viewPanX * span).addScaledVector(camUp, this.viewPanY * span);
      this.camera.position.add(shift);
      focus.add(shift);
    }
    // never below a hill
    const cu = this.camera.position.clone().normalize(); const g = this._vecToUV(cu);
    const floor = PLANET_R + this._sampleHeightUV(g.u, g.v) + 1.2;
    if (this.camera.position.length() < floor) this.camera.position.setLength(floor);
    this.camera.up.copy(approxUp);
    this.camera.lookAt(focus);
    this.camera.updateMatrixWorld();
  }

  _vecToUV(n) {
    let ph = Math.atan2(n.z, -n.x); if (ph < 0) ph += TAU;
    return { u: ph / TAU, v: Math.acos(clamp(n.y / (n.length() || 1), -1, 1)) / Math.PI };
  }

  // The sun goes round once a day: at noon it stands over the middle of the map, at midnight over the back of the
  // globe. Without hours it stands still.
  _light(dt, hour) {
    const goal = hour === null ? this._lonLatToVec(Math.PI + 0.55, 0.42) : this._lonLatToVec(Math.PI + ((12 - hour) / 24) * TAU, 0.22);
    if (hour === null || this._sunMoves === false) {
      this.sunDir.lerp(goal, 1 - Math.exp(-dt * 5)).normalize();
      this._sunMoves = hour !== null && this.sunDir.dot(goal) > 0.995;
    } else this.sunDir.copy(goal);
    const noon = hour === null ? 0.7 : 0.5 + 0.5 * Math.cos(((hour - 12) / 24) * TAU);
    this.shared.uNight.value = 1.25 + 0.35 * noon;
    this.shared.uDay.value = 0.14 + 0.86 * ease((noon - 0.06) / 0.36);
  }

  _dark(n) { return 1 - ease((n.dot(this.sunDir) + 0.1) / 0.34); }

  // ------------------------------------------------------------------ beings and machines
  _drawFigures(h, now, still) {
    const unit = this._unit; const t = this._tmp;
    const right = t[0].setFromMatrixColumn(this.camera.matrixWorld, 0).clone();
    const many = this.plan.machines.size > 60; // then the diggers are smaller and shine less, or they would hide the beings

    for (const m of this.plan.machines.values()) {
      m.seen = h >= m.from && h < m.until;
      if (!m.seen) continue;
      this._place(m, h);
      let strong = m.base; let building = 0;
      for (const g of m.grows) {
        const f = clamp((h - g.t0) / (g.t1 - g.t0), 0, 1);
        strong += (g.matter / m.per) * f;
        if (f > 0 && f < 1) building = Math.max(building, Math.sin(f * Math.PI));
      }
      let work = 0;
      if (!m.walking) for (const n of m.nights) work = Math.max(work, under(n, h));
      m.work = work;
      const rise = m.from > 0 ? ease((h - m.from) / 0.8) : 1; const fall = m.leaves !== undefined && h > m.leaves ? ease((h - m.leaves) / 1.2) : 0;
      const grown = 0.58 + 0.27 * Math.log(1 + 1.7 * Math.max(0, strong));
      const size = unit * (many && m.sort === 'dig' ? 0.52 : 0.74) * Math.min(1.5, grown) * (m.hubScale || 1) * (0.35 + 0.65 * rise) * (1 - 0.35 * fall) * (1 + 0.025 * building * Math.sin(h * 40));
      m.size = size; m.height = size * 0.86; m.strong = strong;
      const dark = this._dark(m.nrm);
      let roll = 0; let feet = m.pos;
      if (m.walking) {
        roll = Math.sin(m.steps * Math.PI) * 0.045; feet = t[4].copy(m.pos).addScaledVector(m.nrm, Math.abs(Math.sin(m.steps * Math.PI)) * 0.03 * size);
        if (this.camAlt < 60) this._footDust(m, h, size * 0.8, MACHINE_PLACES);
      }
      this.buildings[m.sort || 'dig'].add(feet, size, size, { roll, gone: Math.max(fall, (1 - rise) * 0.8), bright: 0.5 * work + 0.25 * building });
      this.onGround.add(m.pos, m.nrm, size * 0.50, BLACK, 0.72 * rise * (1 - fall), 1);
      this.onGround.add(this._beside(m, size * 0.13, size * 0.06), m.nrm, size * 0.58, BLACK, 0.42 * rise * (1 - fall), 1);
      const lamp = m.sort === 'fire' ? FLAME : GOLD;
      this.onGround.add(m.pos, m.nrm, size * (0.62 + 0.45 * work), lamp, (many ? 0.3 : 1) * (0.07 + 0.16 * dark + 0.42 * work) * (0.92 + 0.08 * Math.sin(now * 1.3 + m.id)) * (1 - fall) * rise, 0);
      this._workAtNight(m, h, size);
      this.figures.push(m);
    }

    for (const m of this.plan.people.values()) {
      m.seen = h >= m.from;
      if (!m.seen) continue;
      // what has become of it by this hour
      let sleep = m.asleep ? 1 : 0; let dead = 0; let change = 0;
      for (const q of m.turns) {
        if (h < q.t0) break;
        const f = clamp((h - q.t0) / Math.max(0.05, q.t1 - q.t0), 0, 1);
        if (q.sort === 'asleep') sleep = f; else if (q.sort === 'woke') sleep = 1 - f; else if (q.sort === 'died') dead = f; else if (q.sort === 'born') change = 1 - f;
      }
      if (dead >= 1) { this._place(m, h); m.seen = false; continue; }
      this._place(m, h);
      m.sleep = sleep; m.dead = dead;
      const size = unit * 0.43; m.size = size; m.height = size * 0.92;
      let roll = 0; let hop = 0; let flip = 1;
      m.digging = null;
      if (m.walking) {
        const steps = m.steps * Math.PI;
        hop = Math.abs(Math.sin(steps)) * 0.07 * size; roll = Math.sin(steps) * 0.06;
        const way = t[1].set(0, 0, 0).addScaledVector(this._east(m.nrm, t[2]), m.dx * this.tile.w).addScaledVector(this._south(m.nrm, t[3]), m.dy * this.tile.h);
        flip = way.dot(right) > 0 ? -1 : 1;
        this._footDust(m, h, size, PLACES);
      } else {
        for (const d of m.digs) if (h >= d.t0 && h < d.t1) { m.digging = d; break; }
        if (m.digging && sleep < 0.05) { const s = this._stroke(h, m); roll = -0.16 * s.lift + 0.14 * s.hit; hop = 0.03 * size * s.lift; }
        else hop = sleep > 0.5 ? 0 : Math.sin(now * 1.7 + m.place * 2.1) * 0.008 * size;
      }
      const feet = hop ? t[4].copy(m.pos).addScaledVector(m.nrm, hop) : m.pos;
      const standing = 1 - ease(sleep / 0.55); const pod = ease((sleep - 0.45) / 0.55);
      m.height = size * (0.92 - 0.30 * pod); // the name and the mouse follow one who lies down
      const grey = dead > 0 ? { tint: WHITE, stain: dead * 0.9 } : {};
      const batch = this.units[m.faction];
      if (standing > 0.01) {
        batch.add(feet, size * flip * 1.0, size, { roll: roll + (1 - standing) * 1.25 * flip, gone: Math.max(1 - standing > 0.5 ? (0.5 - standing) * 2 : 0, change, dead), bright: m.data.possessed ? 0.25 : 0, ...grey });
      }
      if (pod > 0.01) this.pods.add(m.pos, size * 0.98, size * 0.98, { gone: Math.max(1 - pod, dead), bright: -0.12, ...grey });
      const there = (1 - dead) * (1 - change);
      this.onGround.add(m.pos, m.nrm, size * 0.30, BLACK, 0.75 * there, 1);
      this.onGround.add(this._beside(m, size * 0.10, size * 0.05), m.nrm, size * 0.36, BLACK, 0.40 * there, 1);
      this.onGround.add(m.pos, m.nrm, size * 0.36, sleep > 0.5 ? AMBER : m.color, (sleep > 0.5 ? 0.42 : 0.62) * there, 0, 1, 0.84, 0.05);
      if (m.data.possessed) this.onGround.add(m.pos, m.nrm, size * 0.52, GOLD, 0.8, 0, 2, 0.88, 0.06);
      this.figures.push(m);
    }
  }

  _east(n, into) { return into.set(n.z, 0, -n.x).normalize(); }

  _south(n, into) { const e = this._east(n, this._tmp[7]); return into.crossVectors(e, n); }

  _beside(m, east, south) {
    return this._tmp[5].copy(m.pos).addScaledVector(this._east(m.nrm, this._tmp[6]), east).addScaledVector(this._south(m.nrm, this._tmp[6]), south);
  }

  // A tool's stroke: raised, brought down, and a moment of rest. It follows the hour, like all else.
  _stroke(h, m) {
    const p = (h - m.digging.t0) * 1.5 + hash(m.name) * 0.9; const f = fract(p);
    const lift = f < 0.45 ? ease(f / 0.45) : f < 0.58 ? 1 - ease((f - 0.45) / 0.13) : 0;
    const hit = f < 0.52 ? 0 : Math.max(0, 1 - (f - 0.52) / 0.3);
    return { lift, hit, since: f - 0.55, count: Math.floor(p) };
  }

  _footDust(m, h, size, places) {
    const w = m.walking; const len = w.path ? 1 : w.t1 - w.t0;
    for (let k = 1; k <= 3; k++) {
      const back = h - k * 0.10 * Math.max(0.6, len * 0.35);
      if (back < w.t0) break;
      const at0 = wayAt(w, back, places); const u = MAP.u0 + ((at0.x + 0.5 + at0.ox) / this.worldSize) * (MAP.u1 - MAP.u0);
      const v = MAP.v0 + ((at0.y + 0.5 + at0.oy) / this.worldSize) * (MAP.v1 - MAP.v0);
      const n = this._uvToNormal(u, v, this._tmp[1]); const at = this._tmp[2].copy(n).multiplyScalar(PLANET_R + this._sampleHeightUV(u, v) + size * 0.04 * k);
      this.inAir.add(at, null, size * (0.10 + 0.05 * k), DUST, 0.34 / k, 0.8);
    }
  }

  // ------------------------------------------------------------------ what lies on the ground
  // Map every raw material to its bespoke 3D geological/organic silhouette, aspect ratio, and subtle tint weight.
  _resourceVisual(key, deep) {
    if (key === 'energy') {
      return deep
        ? { sprite: 'deep', sx: 0.48, sy: 0.52, stain: 0.08, glow: 0.22 }
        : { sprite: 'mineral', sx: 0.42, sy: 0.46, stain: 0.12, glow: 0.16 };
    }
    if (key === 'quartz') return { sprite: 'salt', sx: 0.44, sy: 0.50, stain: 0.28, glow: 0.16 };
    if (key === 'salt') return { sprite: 'salt', sx: 0.56, sy: 0.34, stain: 0.14, glow: 0.08 };
    if (key === 'ore') return { sprite: 'ore_rock', sx: 0.54, sy: 0.48, stain: 0.0, glow: 0.06 };
    if (key === 'copper') return { sprite: 'ore_rock', sx: 0.52, sy: 0.44, stain: 0.46, glow: 0.10 };
    if (key === 'stone') return { sprite: 'ore_rock', sx: 0.58, sy: 0.40, stain: 0.42, glow: 0.04 };
    if (key === 'obsidian') return { sprite: 'ore_rock', sx: 0.46, sy: 0.52, stain: 0.56, glow: 0.08 };
    if (key === 'sulfur') return { sprite: 'coal_vent', sx: 0.54, sy: 0.46, stain: 0.0, glow: 0.12 };
    if (key === 'coal') return { sprite: 'coal_vent', sx: 0.56, sy: 0.42, stain: 0.42, glow: 0.05 };
    if (key === 'timber') return { sprite: 'timber_scrub', sx: 0.58, sy: 0.52, stain: 0.0, glow: 0.04 };
    if (key === 'fibre') return { sprite: 'timber_scrub', sx: 0.54, sy: 0.42, stain: 0.32, glow: 0.05 };
    if (key === 'herbs') return { sprite: 'timber_scrub', sx: 0.50, sy: 0.40, stain: 0.44, glow: 0.08 };
    if (key === 'resin') return { sprite: 'timber_scrub', sx: 0.52, sy: 0.48, stain: 0.34, glow: 0.10 };
    if (key === 'clay') return { sprite: 'clay_mesa', sx: 0.60, sy: 0.44, stain: 0.0, glow: 0.05 };
    if (key === 'sand') return { sprite: 'clay_mesa', sx: 0.64, sy: 0.36, stain: 0.46, glow: 0.05 };
    return { sprite: 'ore_rock', sx: 0.50, sy: 0.44, stain: 0.30, glow: 0.06 };
  }

  _drawCrystals(snapshot) {
    const sites = snapshot.terrain?.sites || []; const unit = this._unit;
    if (sites !== this._sitesOf) {
      this._sitesOf = sites;
      this._crystals = sites.filter((s) => (s.left || 0) > 0.1).map((s) => {
        const { u, v } = this.gridToUV(s.x, s.y); const n = this._uvToNormal(u, v);
        const key = materialKey(s.what);
        const deep = (s.deep || 0) > 0;
        const vis = this._resourceVisual(key, deep);
        const h = hash(`${s.x},${s.y}`);
        return {
          x: s.x, y: s.y, n,
          pos: n.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v)),
          color: crystalColor(s.what),
          key, vis,
          full: clamp((s.left || 0) / Math.max(1, s.most || 50), 0.18, 1),
          deep,
          flip: h > 0.5 ? 1 : -1,
          jitter: 0.90 + 0.22 * fract(h * 13.7),
          what: s.what,
        };
      });
    }
    const covered = new Set();
    for (const m of this.plan.machines.values()) if (m.seen && !m.walking) covered.add(`${Math.round(m.gx)},${Math.round(m.gy)}`);
    for (const c of this._crystals) {
      c.shown = !covered.has(`${c.x},${c.y}`);
      if (!c.shown) continue;
      const scale = (0.64 + 0.36 * Math.sqrt(c.full)) * c.jitter;
      const w = unit * c.vis.sx * scale;
      const h = unit * c.vis.sy * scale;
      c.size = Math.max(w, h);
      const batch = this.resSprites[c.vis.sprite] || this.resSprites.ore_rock;
      batch.add(c.pos, w * c.flip, h, c.vis.stain > 0 ? { tint: c.color, stain: c.vis.stain } : {});
      this.onGround.add(c.pos, c.n, w * 0.56, BLACK, 0.58, 1);
      if (c.vis.glow > 0.05 || c.deep) {
        this.onGround.add(c.pos, c.n, w * 0.88, c.color, c.vis.glow + (c.deep ? 0.08 : 0), 0);
      }
    }
  }

  // Fixed multi-region demand Relays (Agentic Economy v2; no-op on v1 worlds without relays).
  _drawRelays(snapshot, now) {
    const raw = snapshot?.relays || snapshot?.terrain?.relays || [];
    this._relays = [];
    if (!raw.length) return;
    const unit = this._unit;
    for (const r of raw) {
      if (!Number.isFinite(r.x) || !Number.isFinite(r.y)) continue;
      const { u, v } = this.gridToUV(r.x, r.y);
      const n = this._uvToNormal(u, v);
      const pos = n.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v));
      const size = unit * 0.88;
      const pulse = 0.92 + 0.08 * Math.sin(now * 2.2 + (r.id || 0));
      this.buildings.mind.add(pos, size, size, { bright: 0.22 });
      this.onGround.add(pos, n, size * 0.58, BLACK, 0.72, 1);
      this.onGround.add(pos, n, size * 0.92 * pulse, RELAY_CYAN, 0.78, 0, 1, 0.90, 0.045);
      this.onGround.add(pos, n, size * 0.68, GOLD, 0.52 * pulse, 0, 2, 0.86, 0.05);
      const top = this._tmp[6].copy(pos).addScaledVector(n, size * 1.45);
      this.ribbons.add(pos, top, RELAY_CYAN, 0.45 * pulse, 0, Math.max(2, size * 0.12 * this._pixelsAt(pos)));
      const needPairs = Object.entries(r.need || {}).map(([k, val]) => `${Number(val) % 1 ? Number(val).toFixed(1) : Math.round(val)} ${k}`);
      this._relays.push({ id: r.id, x: r.x, y: r.y, pos, n, size, height: size * 0.95, reward: r.reward || 0, mix: needPairs.join(', ') });
    }
  }

  // Unlabeled Frontier Anomalies & Posted Steles (Open World v3; no-op on v1/v2 worlds).
  _drawAnomalies(snapshot, now) {
    const raw = snapshot?.anomalies || [];
    const steles = snapshot?.steles || [];
    this._anomalies = [];
    this._steles = [];
    const unit = this._unit;
    if (!this._anomColors) {
      this._anomColors = {
        vitrified_ring: new THREE.Color(0xc47aff),
        pitch_dome: new THREE.Color(0xff8e33),
        grooved_monolith: new THREE.Color(0x6ecbff),
        luminescent_sink: new THREE.Color(0x5cf59e),
      };
      this._anomDefault = new THREE.Color(0xcc8cff);
    }
    for (const a of raw) {
      if (!Number.isFinite(a.x) || !Number.isFinite(a.y)) continue;
      const { u, v } = this.gridToUV(a.x, a.y);
      const n = this._uvToNormal(u, v);
      const pos = n.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v));
      const baseScale = a.active ? 1.24 : 1.06;
      const aspect = a.archetype === 'grooved_monolith' ? [1.02, 1.26]
        : a.archetype === 'luminescent_sink' ? [1.18, 1.02]
          : a.archetype === 'pitch_dome' ? [1.12, 1.02]
            : [1.14, 1.12];
      const w = unit * baseScale * aspect[0];
      const h = unit * baseScale * aspect[1];
      const size = Math.max(w, h);
      const col = this._anomColors[a.archetype] || this._anomDefault;
      const pulse = 0.88 + 0.12 * Math.sin(now * (a.active ? 3.2 : 1.5) + (a.id || 0));
      const batch = this.anomSprites[a.archetype] || this.anomSprites.vitrified_ring;
      batch.add(pos, w, h, { bright: a.active ? 0.28 : 0.04 });
      this.onGround.add(pos, n, w * 0.58, BLACK, 0.72, 1);
      this.onGround.add(pos, n, w * (a.active ? 1.18 : 0.86) * pulse, col, a.active ? 0.78 : 0.42, 0, 1, 0.88, 0.048);
      if (a.active || a.discovered) {
        const top = this._tmp[6].copy(pos).addScaledVector(n, h * (a.active ? 1.9 : 1.05));
        this.ribbons.add(pos, top, col, (a.active ? 0.72 : 0.32) * pulse, 0, Math.max(2, size * 0.12 * this._pixelsAt(pos)));
      }
      this._anomalies.push({ id: a.id, x: a.x, y: a.y, pos, n, size, height: h, title: a.title || `Anomaly #${a.id}`, active: Boolean(a.active), discovered: Boolean(a.discovered), col });
    }
    for (const st of steles) {
      if (!Number.isFinite(st.x) || !Number.isFinite(st.y)) continue;
      const { u, v } = this.gridToUV(st.x, st.y);
      const n = this._uvToNormal(u, v);
      const pos = n.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v));
      const size = unit * 0.52;
      this.onGround.add(pos, n, size * 0.85, GOLD, 0.72, 0, 1, 0.88, 0.055);
      const top = this._tmp[6].copy(pos).addScaledVector(n, size * 1.1);
      this.ribbons.add(pos, top, GOLD, 0.65, 0, Math.max(2, size * 0.14 * this._pixelsAt(pos)));
      this._steles.push({ id: st.id, x: st.x, y: st.y, pos, n, size, height: size * 1.0, signers: st.signers || 1 });
    }
    // Dynamic continental events (dust storms, seismic rifts, harmonic anomaly surges)
    for (const ev of snapshot?.world_events || []) {
      if (!Array.isArray(ev.at) || ev.at.length < 2) continue;
      const { u, v } = this.gridToUV(ev.at[0], ev.at[1]);
      const n = this._uvToNormal(u, v);
      const pos = n.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v));
      const rad = Math.max(2, Number(ev.radius) || 6) * unit * 0.65;
      const pulse = 0.88 + 0.12 * Math.sin(now * 2.1);
      if (ev.event === 'dust_storm') {
        this.onGround.add(pos, n, rad * pulse, AMBER, 0.24, 0, 0);
        this.onGround.add(pos, n, rad * 0.72, DUST, 0.34, 0, 1, 0.90, 0.05);
      } else if (ev.event === 'seismic_rift') {
        this.onGround.add(pos, n, rad * 0.65 * pulse, FLAME, 0.55, 0, 1, 0.86, 0.06);
      } else if (ev.event === 'anomaly_surge') {
        this.onGround.add(pos, n, rad * 0.55 * pulse, RELAY_CYAN, 0.42, 0, 1, 0.90, 0.04);
      } else if (ev.event === 'regional_desiccation') {
        const sev = Math.max(0.2, Number(ev.severity) || 0.5);
        this.onGround.add(pos, n, rad * 0.85, AMBER, 0.14 * sev, 0, 0);
        this.onGround.add(pos, n, rad * 0.85 * pulse, FLAME, 0.42 * sev, 0, 1, 0.92, 0.035);
      } else if (ev.event === 'regional_bloom') {
        const sev = Math.max(0.2, Number(ev.severity) || 0.5);
        this.onGround.add(pos, n, rad * 0.85, SPEECH, 0.14 * sev, 0, 0);
        this.onGround.add(pos, n, rad * 0.85 * pulse, PICKED, 0.44 * sev, 0, 1, 0.92, 0.035);
      }
    }
  }

  // ------------------------------------------------------------------ happenings
  _drawHappenings(h, now) {
    const unit = this._unit; const t = this._tmp;
    for (const e of this.plan.fx) {
      if (e.t0 > h) break;
      if (h >= e.t1) continue;
      const m = this.plan.find(e.who);
      if (!m) continue;
      const p = (h - e.t0) / (e.t1 - e.t0);
      const size = m.size || unit * 0.43;
      if (e.sort === 'sign') {
        if (m.seen) this._sign(m, e.which, h - e.t0, e.t1 - e.t0);
      } else if (e.sort === 'dig') {
        if (m.seen && m.digging === e.dig) this._dig(m, e, h, size);
      } else if (e.sort === 'say') {
        if (this.layers.arcs) this._say(m, e, h - e.t0);
      } else if (e.sort === 'give') {
        if (this.layers.arcs) this._give(m, e, h);
      } else if (e.sort === 'force') {
        this._force(m, e, h - e.t0);
      } else if (e.sort === 'build') {
        this._build(m, e, h);
      } else if (e.sort === 'begun') {
        if (m.seen) this.onGround.add(m.pos, m.nrm, unit * (0.2 + 0.4 * ease(p)), GOLD, 0.7 * (1 - p), 0, 1, 0.93, 0.035);
      } else if (e.sort === 'pickup') {
        const at = t[1].copy(m.pos).addScaledVector(m.nrm, size * (0.1 + 0.5 * ease(p)));
        this.inAir.add(at, null, size * 0.22, e.color, 1 - p * p, 0, 3);
      } else if (e.sort === 'relay') {
        const atXY = Array.isArray(e.at) ? e.at : m?.seen ? [m.gx, m.gy] : null;
        if (atXY) {
          const { u, v } = this.gridToUV(atXY[0], atXY[1]);
          const n = this._uvToNormal(u, v, t[1]);
          const pos = t[2].copy(n).multiplyScalar(PLANET_R + this._sampleHeightUV(u, v));
          this.onGround.add(pos, n, unit * (0.5 + 1.6 * ease(p)), GOLD, 0.92 * (1 - p), 0, 1, 0.90, 0.055);
          this.onGround.add(pos, n, unit * (0.3 + 1.1 * ease(p)), RELAY_CYAN, 0.78 * (1 - p), 0, 1, 0.86, 0.04);
          const top = t[3].copy(pos).addScaledVector(n, unit * (1.2 + 2.4 * ease(p)));
          this.ribbons.add(pos, top, GOLD, 0.85 * (1 - p), 0, Math.max(3, unit * 0.24 * this._pixelsAt(pos)));
        }
      } else if (e.sort === 'asleep') {
        this._sign(m, SIGNS.sleep, h - e.t0, e.t1 - e.t0);
        this.onGround.add(m.pos, m.nrm, size * (1.0 - 0.45 * ease(p)), AMBER, 0.8 * (1 - p), 0, 1, 0.88, 0.06);
      } else if (e.sort === 'woke') {
        this._sign(m, SIGNS.wake, h - e.t0, e.t1 - e.t0);
        this.onGround.add(m.pos, m.nrm, size * (0.3 + 1.1 * ease(p)), SPEECH, 0.8 * (1 - p), 0, 1, 0.9, 0.06);
        this._column(m, size * 1.5, GOLD, 0.5 * (1 - p));
      } else if (e.sort === 'died') {
        const f = clamp((h - e.t0) / Math.max(0.05, e.last), 0, 1);
        this._column(m, size * (1 + 4 * ease(f)), WHITE, 0.75 * Math.sin(Math.min(1, f) * Math.PI));
        this.inAir.add(t[1].copy(m.pos).addScaledVector(m.nrm, size * (0.5 + 4 * f * f)), null, size * 0.35, WHITE, (1 - f) * 0.9, 0, 3);
        this.onGround.add(m.pos, m.nrm, size * 0.7, BLACK, 0.55 * f, 1);
        if (f > 0.4) this.signs.add(m.pos, size * 0.62, size * 0.62, { cell: SIGNS.dead, gone: 1 - ease((f - 0.4) / 0.4) });
      }
    }
  }

  _sign(m, which, age, last) {
    const size = m.size; const f = age / last; const in_ = ease(age / 0.18); const out = ease((1 - f) / 0.35);
    // above the head, and above the name if there is one
    const px = this._pixelsAt(m.pos);
    const at = this._tmp[1].copy(m.pos).addScaledVector(m.nrm, m.height * 1.04 + (m.height * px > 24 ? 22 : 3) / px + size * 0.12 * ease(f));
    const k = size * 0.34 * (0.6 + 0.4 * in_);
    this.signs.add(at, k, k, { cell: which, gone: 1 - in_ * out * 0.96 });
  }

  _column(m, tall, color, alpha) {
    const top = this._tmp[6].copy(m.pos).addScaledVector(m.nrm, tall);
    this.ribbons.add(m.pos, top, color, alpha, 0, Math.max(2, m.size * 0.22 * this._pixelsAt(m.pos)));
  }

  _pixelsAt(pos) { return this._view.pixels / Math.max(1, this._tmp[7].copy(pos).sub(this.camera.position).length()); }

  _dig(m, e, h, size) {
    const s = this._stroke(h, m); const side = m.place % 2 ? 1 : -1; const t = this._tmp;
    const right = t[1].setFromMatrixColumn(this.camera.matrixWorld, 0);
    const spot = t[2].copy(m.pos).addScaledVector(right, side * size * 0.42);
    // the pick, held at the hip
    const hand = t[3].copy(m.pos).addScaledVector(m.nrm, size * 0.34).addScaledVector(right, side * size * 0.14);
    this.signs.add(hand, size * 0.5, size * 0.5, { cell: SIGNS.pick, roll: side * (-1.45 + 1.5 * s.lift) });
    if (s.since > 0) {
      const f = s.since / 0.45; const seed = s.count * 7.3 + m.place * 3.1;
      for (let k = 0; k < 3; k++) {
        const a = fract(seed * 0.37 + k * 0.33) - 0.5;
        const at = t[4].copy(spot).addScaledVector(right, a * size * 0.7 * f).addScaledVector(m.nrm, size * (0.06 + 0.26 * f * (0.6 + 0.4 * k)));
        this.inAir.add(at, null, size * (0.10 + 0.20 * f), this._q.copy(e.color).lerp(DUST, 0.5), 0.55 * (1 - f), 0.85);
      }
      for (let k = 0; k < 5; k++) {
        const a = fract(seed * 0.71 + k * 0.618) * 2 - 1; const up = 0.5 + 0.5 * fract(seed + k * 0.37);
        const at = t[4].copy(spot).addScaledVector(right, a * size * 0.55 * f).addScaledVector(m.nrm, size * Math.max(0.02, up * 1.5 * f * (1.05 - f)));
        this.inAir.add(at, null, size * 0.075, e.color, 1 - f * f, 0.3, 3);
      }
    }
  }

  // The way through the air between two figures, from chest to chest.
  _between(a, b, high) {
    const n1 = a.nrm; const n2 = b.nrm; const ang = Math.acos(clamp(n1.dot(n2), -1, 1));
    const r1 = a.pos.length() + (a.height || 1) * 0.55; const r2 = b.pos.length() + (b.height || 1) * 0.55;
    const gap = Math.hypot(ang * PLANET_R, 0.01); const peak = Math.min(11, high * (0.35 * this._unit * Math.min(1, gap / this._unit + 0.35) + gap * 0.24 * (1 - 0.4 * ease(gap / 90))));
    const sin = Math.sin(ang);
    const point = (f, into) => {
      if (ang > 0.0005) { const c1 = Math.sin((1 - f) * ang) / sin; const c2 = Math.sin(f * ang) / sin; into.set(n1.x * c1 + n2.x * c2, n1.y * c1 + n2.y * c2, n1.z * c1 + n2.z * c2); } else into.copy(n1);
      return into.setLength(r1 + (r2 - r1) * f + Math.sin(Math.PI * f) * peak);
    };
    return { point, pieces: clamp(Math.ceil(gap * 0.8), 8, 30) };
  }

  _trail(way, from, to, color, alphaFrom, alphaTo, px) {
    if (to <= from) return;
    const n = Math.max(2, Math.ceil(way.pieces * (to - from) + 1)); const a = this._tmp[1]; const b = this._tmp[2];
    way.point(from, a);
    for (let i = 1; i <= n; i++) {
      way.point(from + ((to - from) * i) / n, b);
      this.ribbons.add(a, b, color, alphaFrom + ((alphaTo - alphaFrom) * (i - 1)) / n, alphaFrom + ((alphaTo - alphaFrom) * i) / n, px);
      a.copy(b);
    }
  }

  _say(m, e, age) {
    const k = e.near ? 0.5 : 1; const unit = this._unit; const color = e.color || SPEECH;
    const ring = clamp(age / 0.9, 0, 1);
    this.onGround.add(m.pos, m.nrm, m.size * (0.5 + (e.near ? 2.2 : 1.1) * ease(ring)), color, 0.75 * (1 - ring), 0, 1, 0.92, 0.035);
    for (const name of e.to) {
      const q = this.plan.find(name);
      if (!q || !q.seen || q === m) continue;
      const way = this._between(m, q, e.near ? 0.45 : 0.8);
      const head = age / 0.85;
      if (head < 1.35) this._trail(way, clamp(head - 0.38, 0, 1), clamp(head, 0, 1), color, 0, 0.9 * k, e.near ? 1.6 : 2.4);
      if (head > 0.02 && head < 1) this.inAir.add(way.point(head, this._tmp[1]), null, unit * (e.near ? 0.05 : 0.08), color, 0.95 * k, 0, 3);
      const got = (age - 0.85) / 0.6;
      if (got > 0 && got < 1) this.onGround.add(q.pos, q.nrm, q.size * (0.4 + 0.45 * got), color, 0.65 * k * (1 - got), 0, 1, 0.9, 0.06);
    }
  }

  // A blow: a red bolt, and rings that burst where it lands. Seen also when the lines are hidden.
  _force(m, e, age) {
    const q = this.plan.find(e.to);
    if (!q || !q.seen || !m.seen || q === m) return;
    const way = this._between(m, q, 0.5); const unit = this._unit;
    const head = age / 0.35;
    this._trail(way, 0, clamp(head, 0, 1), FORCE, 0.5 * (1 - clamp(age / 1.6, 0, 1)), 1 - clamp(age / 1.2, 0, 1), 4.5);
    for (const k of [0, 1, 2]) {
      const f = (age - 0.3 - 0.25 * k) / 0.9;
      if (f > 0 && f < 1) this.onGround.add(q.pos, q.nrm, unit * (0.25 + 0.95 * ease(f)), FORCE, 0.95 * (1 - f), 0, 1, 0.84, 0.05);
    }
    const flash = (age - 0.3) / 0.5;
    if (flash > 0 && flash < 1) this.inAir.add(this._tmp[3].copy(q.pos).addScaledVector(q.nrm, unit * 0.25), null, unit * 0.9 * (1 - 0.4 * flash), FORCE, 0.9 * (1 - flash), 0);
  }

  // What is handed over: energy is a spark, matter a small crystal; the more, the bigger.
  _parcel(at, what, color, units, alpha = 1) {
    const r = this._unit * (0.030 + 0.019 * Math.cbrt(Math.max(0, units)));
    this.inAir.add(at, null, r * 2.4, color, 0.28 * alpha, 0);
    if (materialKey(what) === 'energy') this.inAir.add(at, null, r * 1.25, color, alpha, 0.3, 3);
    else this.crystals.add(at, r * 2.6, r * 2.6, { tint: this._q.copy(color), stain: 0.85, bright: 0.25 });
  }

  _give(m, e, h) {
    const q = this.plan.find(e.to);
    if (!q || !q.seen || !m.seen || q === m) return;
    const age = h - e.t0; const flight = e.flight || 1.5; const way = this._between(m, q, 1); const f = ease(age / flight);
    const fade = age < flight ? 1 : 1 - (age - flight) / (e.t1 - e.t0 - flight);
    const px = 1.5 + 0.55 * Math.cbrt(e.units);
    this._trail(way, 0, f, e.color, age < flight ? 0.10 : 0.34 * fade, age < flight ? 0.62 : 0.34 * fade, px);
    if (age < flight) { const at = way.point(f, this._tmp[3]); this._parcel(at, e.what, e.color, e.units); e.at = (e.at || new THREE.Vector3()).copy(at); } else e.at = null;
    const got = (age - flight) / 0.7;
    if (got > 0 && got < 1) this.onGround.add(q.pos, q.nrm, q.size * (0.35 + 0.7 * ease(got)), e.color, 0.85 * (1 - got), 0, 1, 0.9, 0.06);
  }

  _build(m, e, h) {
    const q = this.plan.find(e.to);
    if (!q || !q.seen) return;
    const way = this._between(m, q, 1.5); const many = clamp(Math.round(3 + e.units * 0.5), 3, 12); const last = e.done - e.t0; const fly = Math.min(0.55, last * 0.5);
    for (let k = 0; k < many; k++) {
      const t0 = e.t0 + ((last - fly) * k) / Math.max(1, many - 1); const f = (h - t0) / fly;
      if (f <= 0 || f >= 1) continue;
      this._trail(way, clamp(f - 0.3, 0, 1), f, e.color, 0, 0.55, 1.8);
      this._parcel(way.point(f, this._tmp[3]), e.what, e.color, e.units / many);
    }
    const after = (h - e.done) / 0.5;
    if (after > 0 && after < 1) this.onGround.add(q.pos, q.nrm, q.size * (0.5 + 0.35 * after), e.color, 0.8 * (1 - after), 0, 1, 0.92, 0.05);
  }

  // A machine at its work in the night: what it brings up rises out of the ground, more of it when it lifts more.
  _workAtNight(m, h, size) {
    m.lifted = 0; m.liftedWhat = null;
    const t = this._tmp;
    for (const n of m.nights) {
      if (h < n.t0) continue;
      const f = clamp((h - n.t0) / (n.t1 - n.t0), 0, 1);
      if (n.units) { m.lifted += n.units * f; m.liftedWhat = n.what; }
      if (f >= 1 || m.walking) continue;
      const glow = under(n, h); const long = Math.max(1, n.t1 - n.t0); // the sparks keep their pace when the work goes on all day
      if (n.sort === 'gather') {
        const color = materialColor(n.what); const strong = clamp(Math.cbrt(n.units) * 0.55, 0.3, 1.5);
        if (m.sort === 'deep') {
          this.ribbons.add(m.pos, t[6].copy(m.pos).addScaledVector(m.nrm, size * 1.15), color, 0.55 * glow * strong, 0, Math.max(2, size * 0.13 * this._pixelsAt(m.pos)));
          this.onGround.add(m.pos, m.nrm, size * (1.25 - 0.8 * fract(f * long)), color, 0.55 * glow, 0, 1, 0.92, 0.05);
        }
        const many = clamp(Math.round(2 + n.units * 1.5), 2, 9);
        for (let k = 0; k < many; k++) {
          const g = fract(f * 1.4 * long + k / many); const a = (k * 2.4 + m.id) + g * 3.0; const wide = size * (m.sort === 'deep' ? 0.16 : 0.42 * (1 - g * 0.6));
          const at = t[3].copy(m.pos).addScaledVector(this._east(m.nrm, t[4]), Math.cos(a) * wide).addScaledVector(this._south(m.nrm, t[4]), Math.sin(a) * wide)
            .addScaledVector(m.nrm, m.sort === 'deep' ? size * 1.05 * g : size * (1.0 - 0.55 * g));
          this.inAir.add(at, null, size * 0.055 * strong, color, glow * Math.sin(g * Math.PI), 0, 3);
        }
      } else if (n.sort !== 'ran') {
        for (let k = 0; k < 7; k++) {
          const g = fract(f * 2.2 * long + k / 7);
          const at = t[3].copy(m.pos).addScaledVector(this._east(m.nrm, t[4]), size * 0.18 * Math.sin(k * 5 + g * 4)).addScaledVector(m.nrm, size * (0.55 + 0.75 * g));
          this.inAir.add(at, null, size * 0.05, FLAME, glow * (1 - g), 0, 3);
        }
      }
    }
  }

  // Without hours: all that was given and said on the day, at once, with a spark running along each way.
  _drawArcsOfDay(arcs, now) {
    const end = (name, x, y) => {
      const m = this.plan.find(name);
      if (m && m.seen) return m;
      if (!(x >= 0) || !(y >= 0)) return null;
      const { u, v } = this.gridToUV(x, y); const nrm = this._uvToNormal(u, v);
      return { nrm, pos: nrm.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v)), height: this._unit * 0.4 };
    };
    const shown = arcs.slice(-90);
    for (let i = 0; i < shown.length; i++) {
      const a = shown[i]; const p = end(a.from, a.x1, a.y1); const q = end(a.to, a.x2, a.y2);
      if (!p || !q || p === q) continue;
      const give = a.kind === 'give'; const color = give ? materialColor(a.what) : SPEECH; const way = this._between(p, q, give ? 1 : 0.7);
      this._trail(way, 0, 1, color, give ? 0.34 : 0.16, give ? 0.34 : 0.16, give ? 1.6 : 1.1);
      const at = way.point(fract(now * 0.32 + i * 0.19), this._tmp[3]);
      if (give) this._parcel(at, a.what, color, a.units || 0, 0.9); else this.inAir.add(at, null, this._unit * 0.06, color, 0.8, 0, 3);
    }
  }

  _drawMarks(selection, now) {
    const unit = this._unit;
    const mark = (pos, nrm, r) => {
      const beat = 1 + 0.04 * Math.sin(now * 3.2);
      this.onGround.add(pos, nrm, r * beat, PICKED, 0.95, 0, 2, 0.88, 0.055);
      this.onGround.add(pos, nrm, r, PICKED, 0.16, 0);
    };
    if (selection) {
      if (selection.type === 'site') {
        const { u, v } = this.gridToUV(selection.x, selection.y); const n = this._uvToNormal(u, v);
        mark(n.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v)), n, unit * 0.42);
      } else {
        const m = this._chosen(selection);
        if (m && m.seen) mark(m.pos, m.nrm, m.kind === 'agent' ? m.size * 0.55 : m.size * 0.62);
      }
    }
    this._beacons = this._beacons.filter((b) => performance.now() - b.since < 1250);
    for (const b of this._beacons) {
      const f = (performance.now() - b.since) / 1250; const { u, v } = this.gridToUV(b.gx, b.gy); const n = this._uvToNormal(u, v);
      const pos = n.clone().multiplyScalar(PLANET_R + this._sampleHeightUV(u, v));
      this.onGround.add(pos, n, unit * (0.45 - 0.25 * f), PICKED, 1 - f, 0, 1, 0.85, 0.08);
      this.inAir.add(pos.addScaledVector(n, unit * 0.5 * (1 - f)), null, unit * 0.12, PICKED, 1 - f, 0, 3);
    }
  }

  _chosen(selection) {
    if (!selection || !this.plan) return null;
    return selection.type === 'agent' ? this.plan.people.get(selection.id) : selection.type === 'machine' ? this.plan.machines.get(Number(selection.id)) : null;
  }

  // ------------------------------------------------------------------ clicks
  _project(pos, into) {
    const p = this._tmp[7].copy(pos).project(this.camera);
    into.x = (p.x * 0.5 + 0.5) * this._view.w; into.y = (-p.y * 0.5 + 0.5) * this._view.h; into.z = p.z;
    return into;
  }

  _hidden(nrm) { return nrm.dot(this._eye) < this._horizon; }

  /** What is under a point of the window: a being, a machine, a site, a square of the map, or null. */
  pickAt(clientX, clientY) {
    if (!this.ready || !this._view || !this.landMesh) return null;
    const rect = this.canvas.getBoundingClientRect(); const px = clientX - rect.left; const py = clientY - rect.top;
    this._lookFrom();
    let best = null; let nearest = 1; const s = {};
    const test = (pos, nrm, wide, tall, favour, hit) => {
      if (this._hidden(nrm)) return;
      this._project(pos, s); const k = this._pixelsAt(pos);
      const hw = Math.max(7, wide * k * 0.5); const hh = Math.max(8, tall * k * 0.5); const cy = s.y - hh;
      const d = Math.max(Math.abs(px - s.x) / hw, Math.abs(py - cy) / hh);
      if (d < 1 && d * favour < nearest) { nearest = d * favour; best = hit; }
    };
    for (const m of this.figures) {
      if (m.kind === 'agent') test(m.pos, m.nrm, m.size * 0.5, m.size * (m.sleep > 0.5 ? 0.62 : 0.95), 0.45, { type: 'agent', id: m.name });
      else test(m.pos, m.nrm, m.size * 0.7, m.size * 0.9, 0.8, { type: 'machine', id: m.id });
    }
    if (this.layers.resources) for (const c of this._crystals || []) if (c.shown) test(c.pos, c.n, c.size * 0.7, c.size * 0.7, 1, { type: 'site', x: c.x, y: c.y });
    for (const r of this._relays || []) test(r.pos, r.n, r.size * 0.75, r.size * 0.95, 0.75, { type: 'site', x: r.x, y: r.y });
    for (const a of this._anomalies || []) test(a.pos, a.n, a.size * 0.8, a.size * 1.15, 0.72, { type: 'site', x: a.x, y: a.y });
    for (const st of this._steles || []) test(st.pos, st.n, st.size * 0.8, st.size * 1.0, 0.85, { type: 'site', x: st.x, y: st.y });
    if (best) return best;
    const g = this.screenToGrid(clientX, clientY);
    return g ? { type: 'site', x: g.x, y: g.y } : null;
  }

  raycastScreen(clientX, clientY) { return this.pickAt(clientX, clientY); }

  screenToGrid(clientX, clientY) {
    if (!this.ready || !this.landMesh) return null;
    const rect = this.canvas.getBoundingClientRect();
    const dir = new THREE.Vector3(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1, 0.5).unproject(this.camera).sub(this.camera.position).normalize();
    const o = this.camera.position;
    // meet the globe, then go on to the height of the land there
    let r = PLANET_R + 0.4; let hit = null;
    for (let i = 0; i < 5; i++) {
      const b = o.dot(dir); const disc = b * b - o.lengthSq() + r * r;
      if (disc < 0) return hit ? this.normalToGrid(hit) : null;
      hit = o.clone().addScaledVector(dir, -b - Math.sqrt(disc));
      const { u, v } = this._vecToUV(hit); r = PLANET_R + this._sampleHeightUV(u, v);
    }
    return this.normalToGrid(hit);
  }

  _lookFrom() {
    this._eye = (this._eye || new THREE.Vector3()).copy(this.camera.position).normalize();
    // what stands beyond the edge of the globe is hidden, but for its height
    this._horizon = PLANET_R / Math.max(PLANET_R + 0.5, this.camera.position.length()) - 0.02;
  }

  // ------------------------------------------------------------------ names
  _renderOverlayHUD(w, h, dpr, selection, hour) {
    const ctx = this.overlayCtx;
    if (!ctx || !this.overlayCanvas) return;
    if (this.overlayCanvas.width !== Math.floor(w * dpr) || this.overlayCanvas.height !== Math.floor(h * dpr)) {
      this.overlayCanvas.width = Math.floor(w * dpr);
      this.overlayCanvas.height = Math.floor(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    this._lookFrom();
    const chosen = this._chosen(selection);

    // who gets a name, and who comes first
    const wanted = []; const s = {}; const many = (this.plan?.machines.size || 0) > 60;
    for (const m of this.figures) {
      if (this._hidden(m.nrm)) continue;
      this._project(m.pos, s);
      if (s.z > 1 || s.x < -40 || s.x > w + 40 || s.y < -20 || s.y > h + 60) continue;
      const k = this._pixelsAt(m.pos); const tall = m.height * k; const picked = m === chosen;
      let rank; let text; let color; let bold = false;
      if (m.kind === 'machine') {
        // where there are hundreds, a small one has its name only from near
        if (!picked && (!this.layers.labels || (many && tall < (m.data.initial || m.sort !== 'dig' ? 26 : 44)))) continue;
        text = `${callIt(m)} #${m.id}`; color = '#a9ecf7'; bold = true; rank = 50 + Math.min(20, m.strong || 0);
        if (m.lifted > 0.05 && tall > 40 && (!many || picked || tall > 90)) text += `  +${m.lifted.toFixed(1)} ${m.liftedWhat}`;
      } else {
        const possessed = m.data.possessed;
        if (!picked && !possessed && (!this.layers.labels || tall < 24)) continue;
        text = possessed ? `★ ${m.name}` : m.name; color = possessed ? '#ffe066' : m.sleep > 0.5 ? '#ffbf66' : getFactionSkin(m.data.model).color; bold = picked || possessed; rank = possessed ? 90 : 40;
      }
      if (picked) { rank = 100; color = '#8dffb0'; }
      const mid = Math.hypot(s.x - w / 2, s.y - h / 2) / w;
      wanted.push({ m, x: s.x, y: s.y, tall, rank: rank - mid * 8, text, color, bold, picked });
    }
    wanted.sort((a, b) => b.rank - a.rank);
    if (wanted.length > 160) wanted.length = 160;

    const boxes = [];
    const free = (b) => !boxes.some((o) => b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0);
    for (const q of wanted) {
      const font = `${q.bold ? '600 ' : ''}${q.m.kind === 'machine' ? 10 : 11}px "JetBrains Mono", Menlo, monospace`;
      ctx.font = font;
      let tw = this._textWidth.get(font + q.text);
      if (tw === undefined) { tw = ctx.measureText(q.text).width; if (this._textWidth.size > 3000) this._textWidth.clear(); this._textWidth.set(font + q.text, tw); }
      const bar = q.m.kind === 'agent' && (q.tall > 34 || q.picked); const high = bar ? 17 : 13;
      // above the head, below the feet, or beside it: where there is room. The spot of the last frame comes first, so that names do not jump about.
      const spots = [
        [0, -q.tall - 7],
        [0, high + 5],
        [tw / 2 + q.tall * 0.32 + 6, -q.tall * 0.50],
        [-tw / 2 - q.tall * 0.32 - 6, -q.tall * 0.50],
        [0, -q.tall - 8 - high],
        [0, 2 * high + 6],
      ];
      const last = this._labelSpots.get(q.m.name); const order = !last ? [0, 1, 2, 3, 4, 5] : [0, last, ...[1, 2, 3, 4, 5].filter((i) => i !== last)];
      let done = null;
      for (const i of order) {
        const cx = q.x + spots[i][0]; const y1 = q.y + spots[i][1];
        const b = { x0: cx - tw / 2 - 4, x1: cx + tw / 2 + 4, y0: y1 - high - 1, y1: y1 + 1, cx, i };
        if (free(b)) { done = b; break; }
      }
      if (!done && q.picked) done = { x0: q.x - tw / 2 - 4, x1: q.x + tw / 2 + 4, y0: q.y - q.tall - 7 - high, y1: q.y - q.tall - 6, cx: q.x, i: 0 };
      if (!done) { this._labelSpots.delete(q.m.name); continue; }
      this._labelSpots.set(q.m.name, done.i);
      boxes.push(done);
      // subtle hairline leader when a label is shifted aside in a busy hub
      if (done.i >= 2 && q.tall > 22) {
        const ly = (done.y0 + done.y1) * 0.5;
        const lx = done.cx > q.x + 6 ? done.x0 - 1 : done.cx < q.x - 6 ? done.x1 + 1 : done.cx;
        ctx.save();
        ctx.strokeStyle = q.picked ? 'rgba(141,255,176,0.55)' : 'rgba(165,228,245,0.34)';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(q.x, q.y - q.tall * 0.62);
        ctx.lineTo(lx, ly);
        ctx.stroke();
        ctx.restore();
      }
      const base = done.y1 - (bar ? 7 : 3);
      this._write(ctx, q.text, done.cx, base, q.color);
      if (bar) {
        const full = clamp((q.m.data.energy || 0) / 50, 0, 1); const bw = Math.max(22, Math.min(34, tw)); const x = done.cx - bw / 2; const y = done.y1 - 4;
        ctx.fillStyle = 'rgba(5,8,12,0.7)'; ctx.fillRect(x - 1, y - 1, bw + 2, 4);
        ctx.fillStyle = full > 0.5 ? '#58e07f' : full > 0.2 ? '#ffca44' : '#ff6257'; ctx.fillRect(x, y, Math.max(1, bw * full), 2);
      }
    }

    // optional on-globe deal & speech micro-callouts during hour-by-hour playback
    if (this.layers.labels && this._relays?.length) {
      ctx.font = '600 10px "JetBrains Mono", Menlo, monospace';
      for (const r of this._relays) {
        if (this._hidden(r.n)) continue;
        this._project(r.pos, s);
        if (s.z > 1 || s.x < -40 || s.x > w + 40 || s.y < -20 || s.y > h + 60) continue;
        const tall = r.height * this._pixelsAt(r.pos);
        const text = this.camAlt < 58 && r.mix ? `RELAY #${r.id} · ${r.mix} → ${r.reward}E` : `RELAY #${r.id} (${r.reward}E)`;
        const tw = ctx.measureText(text).width;
        const y1 = s.y - tall - 8;
        const b = { x0: s.x - tw / 2 - 4, x1: s.x + tw / 2 + 4, y0: y1 - 14, y1: y1 + 1 };
        if (!free(b)) continue;
        boxes.push(b);
        this._write(ctx, text, s.x, y1 - 2, '#7ef7ff');
      }
    }

    if (this.layers.labels && this._anomalies?.length) {
      ctx.font = '600 10px "JetBrains Mono", Menlo, monospace';
      for (const a of this._anomalies) {
        if (this._hidden(a.n)) continue;
        this._project(a.pos, s);
        if (s.z > 1 || s.x < -40 || s.x > w + 40 || s.y < -20 || s.y > h + 60) continue;
        const tall = a.height * this._pixelsAt(a.pos);
        const text = a.active ? `★ ${a.title.toUpperCase()} #${a.id}` : a.discovered ? `${a.title} #${a.id}` : `ANOMALY #${a.id}`;
        const tw = ctx.measureText(text).width;
        const y1 = s.y - tall - 8;
        const b = { x0: s.x - tw / 2 - 4, x1: s.x + tw / 2 + 4, y0: y1 - 14, y1: y1 + 1 };
        if (!free(b)) continue;
        boxes.push(b);
        this._write(ctx, text, s.x, y1 - 2, a.active ? '#8dffb0' : '#dcb2ff');
      }
    }

    if (this.layers.callouts && this.plan && !this.plan.still && this.camAlt < 112) {
      this._drawCallouts(ctx, w, h, hour, chosen, boxes, free);
    }

    // what is being carried, when one is near enough to read it
    if (this.layers.labels && this.layers.arcs && this.camAlt < 60) {
      ctx.font = '10px "JetBrains Mono", Menlo, monospace';
      for (const e of this.plan?.fx || []) {
        if (e.t0 > hour) break;
        if (e.sort !== 'give' || !e.at || hour >= e.t0 + (e.flight || 1.5)) continue;
        if (this._hidden(this._tmp[1].copy(e.at).normalize())) continue;
        this._project(e.at, s);
        const text = `${e.units} ${e.what}`; const tw = ctx.measureText(text).width; const b = { x0: s.x + 8, x1: s.x + 12 + tw, y0: s.y - 9, y1: s.y + 4 };
        if (!free(b)) continue;
        boxes.push(b);
        this._write(ctx, text, s.x + 9 + tw / 2, s.y + 2, `#${e.color.getHexString()}`);
      }
    }
  }

  _drawCallouts(ctx, w, h, hour, chosen, boxes, free) {
    const byActor = new Map();
    const s = {};
    for (const e of this.plan.fx) {
      if (e.t0 > hour) break;
      const end = e.callEnd || e.t1;
      if (hour >= end) continue;
      if (e.sort === 'say' && !e.text) continue;
      if (e.sort === 'give' && !(e.units > 0)) continue;
      if (e.sort !== 'say' && e.sort !== 'give') continue;
      const m = this.plan.find(e.who);
      if (!m || !m.seen || this._hidden(m.nrm)) continue;
      this._project(m.pos, s);
      if (s.z > 1 || s.x < 40 || s.x > w - 40 || s.y < 36 || s.y > h - 36) continue;
      const prev = byActor.get(e.who);
      if (!prev || e.t0 >= prev.e.t0) {
        const picked = m === chosen || (chosen && (e.to === chosen.name || (Array.isArray(e.to) && e.to.includes(chosen.name))));
        const mid = Math.hypot(s.x - w * 0.5, s.y - h * 0.5) / Math.max(1, w);
        const score = (picked ? 100 : 0) + (e.sort === 'give' ? 14 : 8) - mid * 18 + (hour - e.t0 < 0.8 ? 4 : 0);
        byActor.set(e.who, { e, m, x: s.x, y: s.y, tall: m.height * this._pixelsAt(m.pos), score, end });
      }
    }
    const items = [...byActor.values()].sort((a, b) => b.score - a.score).slice(0, 5);
    for (const it of items) {
      const { e, x, y, tall, end } = it;
      const alpha = ease((hour - e.t0) / 0.16) * ease((end - hour) / 0.42);
      if (alpha <= 0.04) continue;
      const isGive = e.sort === 'give';
      const uVal = Number(e.units);
      const uTxt = uVal < 1 ? uVal.toFixed(2).replace(/\.?0+$/, '') : uVal % 1 ? uVal.toFixed(1) : String(Math.round(uVal));
      const label = isGive
        ? `${uTxt} ${e.what} → ${shortActor(e.to)}`
        : `“${e.text}”`;
      const accent = isGive ? `#${e.color.getHexString()}` : e.isOrder ? '#ffbf54' : '#74f5b4';
      const font = isGive
        ? '600 10.5px "JetBrains Mono", Menlo, monospace'
        : '11.5px "Segoe UI", "Helvetica Neue", Arial, sans-serif';
      ctx.font = font;
      const tw = ctx.measureText(label).width;
      const padX = 8; const pw = Math.min(248, tw + padX * 2 + 4); const ph = 20;
      const tries = [
        [x, y - tall - 29, true],
        [x + pw * 0.5 + 14, y - tall * 0.72 - 12, false],
        [x - pw * 0.5 - 14, y - tall * 0.72 - 12, false],
        [x, y - tall - 52, true],
      ];
      let spot = null;
      for (const [cx, cy, pointer] of tries) {
        const clampedX = clamp(cx, pw * 0.5 + 8, w - pw * 0.5 - 8);
        const b = { x0: clampedX - pw * 0.5 - 2, x1: clampedX + pw * 0.5 + 2, y0: cy - ph - 2, y1: cy + 3, cx: clampedX, cy, pointer };
        if (b.y0 < 38 || b.y1 > h - 64) continue;
        if (free(b)) { spot = b; break; }
      }
      if (!spot) continue;
      boxes.push(spot);
      const rx = spot.cx - pw * 0.5;
      const ry = spot.cy - ph;
      ctx.save();
      ctx.globalAlpha = 0.94 * alpha;
      ctx.fillStyle = 'rgba(6, 14, 21, 0.86)';
      ctx.strokeStyle = 'rgba(116, 186, 212, 0.36)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(rx, ry, pw, ph, 3); else ctx.rect(rx, ry, pw, ph);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = accent;
      ctx.fillRect(rx, ry + 1, 3, ph - 2);
      if (spot.pointer) {
        const tipX = clamp(x, rx + 10, rx + pw - 10);
        ctx.fillStyle = 'rgba(6, 14, 21, 0.86)';
        ctx.beginPath();
        ctx.moveTo(tipX - 4, spot.cy);
        ctx.lineTo(tipX + 4, spot.cy);
        ctx.lineTo(tipX, spot.cy + 5);
        ctx.closePath();
        ctx.fill();
      }
      ctx.font = font;
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = isGive ? accent : '#eaf7ff';
      ctx.fillText(label, rx + padX + 2, ry + ph * 0.5 + 0.5, pw - padX * 2 - 2);
      ctx.restore();
    }
  }

  // Words with a dark edge instead of a dark box, so that the land stays in sight behind them.
  _write(ctx, text, x, y, color) {
    ctx.textAlign = 'center'; ctx.lineJoin = 'round';
    ctx.lineWidth = 3.2; ctx.strokeStyle = 'rgba(4,7,11,0.86)'; ctx.strokeText(text, x, y);
    ctx.fillStyle = color; ctx.fillText(text, x, y);
  }

  /** Give back all memory on the graphics card. */
  dispose() {
    if (!this.ready) return;
    this._dropGround();
    for (const b of this.batches) { b.mesh.material.uniforms?.uMap?.value?.dispose(); b.dispose(); }
    this.detail.value.dispose(); this.slopes.value.dispose();
    this.renderer.dispose();
    this.ready = false;
  }
}
