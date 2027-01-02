// WORLD LAB · Words and numbers as the page shows them.
// Everything that comes out of a history is a model's output and is treated as plain
// text: it passes through esc() before it reaches the page, never as HTML.

import { getFactionSkin } from './sprites.js';

export const DASH = '–';

const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

export function esc(v) {
  return String(v ?? '').replace(/[&<>"']/g, (c) => ESCAPES[c]);
}

/** A number with fixed decimals, or a dash when the history does not say. */
export function num(v, digits = 1) {
  if (v === null || v === undefined || v === '') return DASH;
  const n = Number(v);
  return Number.isFinite(n) ? n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits }) : DASH;
}

export function count(v) {
  return num(v, 0);
}

export function plural(n, one, many = `${one}s`) {
  return `${count(n)} ${Number(n) === 1 ? one : many}`;
}

/** 7.4 hours is shown as 07:24. The last hour, 24, is the night. */
export function clock(hour) {
  if (!Number.isFinite(hour)) return '';
  if (hour >= 24) return 'night';
  const m = Math.floor(Math.max(0, hour) * 60 + 1e-6);
  return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
}

export function modelColor(model) {
  return getFactionSkin(model).color;
}

/** A being's name, coloured by model, that opens the being when clicked. */
export function nameTag(name, model, extra = '') {
  return `<button type="button" class="who" data-do="being" data-who="${esc(name)}" style="--c:${modelColor(model)}" title="${esc(model ? `${name}, played by ${model}` : name)}">${esc(name)}</button>${extra}`;
}

/** The first part of a long text, ended at a word. Returns null when the text is short enough. */
export function shorten(text, limit = 300) {
  const s = String(text ?? '');
  if (s.length <= limit + 60) return null;
  const cut = s.slice(0, limit);
  const at = Math.max(cut.lastIndexOf(' '), cut.lastIndexOf('\n'));
  return cut.slice(0, at > limit * 0.6 ? at : limit).trimEnd();
}

/** Plain text with the searched words marked. Each piece is escaped by itself. */
export function marked(text, words) {
  const s = String(text ?? '');
  const q = String(words ?? '').trim().toLowerCase();
  if (!q) return esc(s);
  const low = s.toLowerCase();
  if (low.length !== s.length) return esc(s);
  let out = '';
  let from = 0;
  for (let at = low.indexOf(q); at >= 0; at = low.indexOf(q, from)) {
    out += `${esc(s.slice(from, at))}<mark>${esc(s.slice(at, at + q.length))}</mark>`;
    from = at + q.length;
  }
  return out + esc(s.slice(from));
}

// ---------------------------------------------------------------------------
// Acts in plain words
// ---------------------------------------------------------------------------

export function machineNumber(v) {
  const m = /^program (\d+)$/.exec(String(v ?? ''));
  return m ? Number(m[1]) : null;
}

/** "program 9" is called "machine 9" on the page; a being keeps its name. */
export function partyName(v) {
  const n = machineNumber(v);
  return n === null ? String(v ?? '') : `machine ${n}`;
}

/** "machines 3 to 9 and 12" for a list of machines. */
function machineList(numbers) {
  const sorted = [...new Set(numbers)].sort((a, b) => a - b);
  const runs = [];
  for (const n of sorted) {
    const last = runs[runs.length - 1];
    if (last && n === last[1] + 1) last[1] = n;
    else runs.push([n, n]);
  }
  const parts = runs.flatMap(([a, b]) => (b - a > 1 ? [`${a} to ${b}`] : b > a ? [a, b] : [a]));
  return `${sorted.length > 1 ? 'machines' : 'machine'} ${listed(parts)}`;
}

/** "a, b and c" */
export function listed(parts) {
  return parts.length > 1 ? `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}` : String(parts[0] ?? '');
}

/** "24.1 sand and 3.0 energy" out of { sand: 24.1, energy: 3 }, the most first. */
export function amounts(sums, digits = 1) {
  return listed(Object.entries(sums || {}).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${v < 0.5 * 10 ** -digits ? `under ${num(10 ** -digits, digits)}` : num(v, digits)} ${k}`));
}

export function toLabel(to) {
  const numbers = Array.isArray(to) ? to.map(machineNumber) : [];
  if (numbers.length > 1 && numbers.every((n) => n !== null)) return machineList(numbers);
  const s = Array.isArray(to) ? to.map(partyName).join(', ') : String(to ?? '');
  const near = /^(\d+) near$/.exec(s);
  return near ? `the ${near[1]} near` : partyName(s);
}

const WORDS = new Set(['say', 'wrote', 'signal', 'post', 'sign']);
const BOOKS = new Set(['book', 'added to book']);
const NEWS = new Set(['force', 'died', 'born', 'arrival', 'asleep', 'woke', 'program', 'removed', 'broken', 'drought', 'relay', 'anomaly', 'combine', 'world_event', 'co_lock', 'co_lock_transfer', 'co_lock_drop', 'co_lock_pruned', 'sealed_design', 'writing handed', 'writing taken', 'writing destroyed']);

/** The family of an act, used for filters and colours. */
export function actFamily(kind) {
  if (WORDS.has(kind)) return 'words';
  if (BOOKS.has(kind)) return 'books';
  if (kind === 'give') return 'gifts';
  if (NEWS.has(kind)) return 'news';
  return 'work';
}

function place(at) {
  return Array.isArray(at) && at.length === 2 ? ` at ${at[0]},${at[1]}` : '';
}

/** Whom an act was for, in words: "Usk", "machine 9", "the 8 near". */
export function actTo(a) {
  return toLabel(a.to?.length ? a.to : a.label ?? a.to);
}

/**
 * One act as a plain sentence.
 * Returns { who, rest, quote, secret }: who did it (a being, or "machine 9"), what they did, the
 * words that go with it, and what they wrote in their private book at the same time.
 * Nothing is escaped here.
 */
export function actWords(a) {
  const machine = machineNumber(a.by);
  const who = machine === null ? String(a.by || 'Somebody') : `Machine ${machine}`;
  const sums = a.amounts?.length > 1 ? a.amounts.map((u) => num(u, 2)).join(' + ') : num(a.units, 2);
  const stuff = `${a.units === null || a.units === undefined ? '' : `${sums} `}${a.what ?? ''}`.trim();
  const mach = a.number === null || a.number === undefined ? 'a machine' : `machine ${a.number}`;
  const first = Array.isArray(a.to) ? a.to[0] : a.to;
  // Work done by order comes as the sum of the day.
  const often = a.by_orders && a.times > 1 ? `, in ${a.times} times` : '';
  const say = (rest, quote = '', secret = '') => ({ who, rest, quote: String(quote ?? ''), secret: String(secret ?? '') });
  switch (a.kind) {
    case 'gather':
      return say(`${machine === null ? 'digs' : 'brings up'} ${stuff}${a.by_orders ? ` by the order they gave themselves${often}` : place(a.at)}`);
    case 'move':
      if (a.till !== undefined && a.till <= a.hour) return say(`stays at ${Array.isArray(a.at) ? a.at.join(',') : 'their place'}`);
      return say(`walks to ${Array.isArray(a.at) ? a.at.join(',') : 'another place'}`);
    case 'give': {
      const loss = a.lost ? ` (${num(a.lost, 2)} lost on line)` : '';
      return machineNumber(first) === null ? say(`gives ${actTo(a)} ${stuff}${loss}${often}`, a.text) : say(`puts ${stuff} into ${partyName(first)}${loss}${often}`, a.text);
    }
    case 'take': {
      const loss = a.lost ? ` (${num(a.lost, 2)} lost on line)` : '';
      return say(`takes ${stuff} ${first && machineNumber(first) === null ? 'from' : 'out of'} ${first ? partyName(first) : mach}${loss}${often}`);
    }
    case 'say':
      return say(`to ${actTo(a)}`, a.text);
    case 'wrote':
      return say(`writes on shared page ${a.number ?? ''}`.trimEnd(), a.text);
    case 'book':
    case 'added to book': {
      const both = a.text && a.private;
      const verb = a.kind === 'book' ? 'writes in' : 'adds to';
      return say(both ? `${verb} both their books` : `${verb} their ${a.private ? 'private' : 'public'} book`, a.text, a.private);
    }
    case 'orders': {
      const own = first === a.by || a.to === 'their own body' || (!first && !a.number);
      if (!a.text) return say(own ? 'takes back the orders for their own body' : `takes back the orders of ${actTo(a)}`);
      return say(own ? 'gives their own body orders' : `gives ${actTo(a)} orders`, a.text);
    }
    case 'broken':
      return say('falls to pieces');
    case 'force': {
      const whom = first ? partyName(first) : 'somebody';
      if (!a.did) return say(a.plain ?? `uses force against ${whom}`);
      return say(`uses ${num(a.spent, 2)} energy as force against ${whom}${a.far ? `, from ${a.far} tiles away` : ''}${a.with ? `, with ${partyName(a.with)}` : ''}, and ${a.did === 'nothing' ? 'it comes to nothing' : a.did}${a.late && a.did !== 'nothing' ? ' at midnight' : ''}`);
    }
    case 'crew':
      return { who: a.crew.who, rest: crewWords(a.crew), quote: '', secret: '' };
    case 'build':
      return say(`adds ${stuff} to ${mach}`);
    case 'program':
      return say(`begins ${mach}${place(a.at)}`, a.text);
    case 'rewrite':
      return say(`changes the plan of ${mach}`, a.text);
    case 'removed':
      return say(`takes ${mach} down`);
    case 'picked up':
      return say(`picks up ${stuff}`);
    case 'lock':
      return say(a.on === false ? `takes the lock off ${mach}` : `locks ${mach}`);
    case 'co_lock':
      return say(`shares a two-key lock on ${mach}${a.custodians?.length ? ` (${a.custodians.join(', ')})` : ''}`);
    case 'co_lock_transfer':
      return say(`transfers their lock seat on ${mach}${a.target_to ? ` to ${partyName(a.target_to)}` : ''}${a.custodians?.length ? ` (${a.custodians.join(', ')})` : ''}`);
    case 'co_lock_drop':
      return say(`steps down from the joint lock on ${mach}`);
    case 'co_lock_pruned':
      return say(`joint lock on ${mach} updates (${a.custodians?.length ? a.custodians.join(', ') : 'open'})`);
    case 'sealed_design':
      return say(`creates a personal-marked design: ${a.what || 'item'}`);
    case 'writing handed':
      return say(`hands ${a.what || `writing ${a.number ?? ''}`} to ${actTo(a) || 'the ground'}`);
    case 'writing taken':
      return say(`takes ${a.what || `writing ${a.number ?? ''}`} from ${actTo(a)}`);
    case 'writing destroyed':
      return say(`retires ${a.what || `writing ${a.number ?? ''}`}`);
    case 'open':
      return say(a.good === false ? `tries the lock of ${mach}, and the word is wrong` : `opens the lock of ${mach}`);
    case 'ran':
      return say(a.text ? `runs: ${a.text}` : 'runs');
    case 'smelt':
      return say(`smelts ${stuff}${a.got === undefined ? '' : `, and ${num(a.got, 2)} comes out`}`);
    case 'burn':
      return say(`burns ${stuff || 'coal'}${a.got === undefined ? '' : ` for ${num(a.got, 2)} energy`}`);
    case 'asleep':
      return say('falls asleep');
    case 'woke':
      return say('wakes up');
    case 'died':
      return say('dies');
    case 'born':
      return say(first ? `has a child, ${first}` : 'is born');
    case 'arrival':
      return say(`arrives from the frontier${place(a.at)}${a.biome ? ` (${a.biome})` : ''}`);
    case 'relay': {
      const rid = a.id === null || a.id === undefined ? '' : ` #${a.id}`;
      const pay = a.reward ? ` for ${num(a.reward, 1)} energy` : '';
      const team = a.brought && typeof a.brought === 'object' ? Object.keys(a.brought).map(partyName) : [];
      const withWho = team.length >= 2 ? ` (brought by ${team.join(', ')})` : '';
      return say(`completes relay${rid}${pay}${place(a.at)}${withWho}`);
    }
    case 'inspect':
      return say(`inspects ${a.target || 'the ground'}${place(a.at)}`);
    case 'combine':
      return a.outcome && a.outcome !== 'nothing'
        ? say(`synthesizes ${num(a.got, 2)} ${a.outcome}${a.inputs?.length ? ` from ${a.inputs.join(' + ')}` : ''}`)
        : say(`experiments with ${(a.inputs || []).join(' + ')} (nothing formed)`);
    case 'anomaly':
      return say(`activates anomaly #${a.id ?? ''}${a.archetype ? ` (${a.archetype.replace(/_/g, ' ')})` : ''}${place(a.at)}`);
    case 'signal':
      return say(`signals ${actTo(a)}${a.via?.length ? ` via ${a.via.join(' → ')}` : ''}`, a.text);
    case 'post':
      return say(`posts stele #${a.number ?? ''}${place(a.at)}`, a.text);
    case 'sign':
      return say(`signs writing ${a.number ?? ''}${a.signers?.length ? ` (${a.signers.length} hands)` : ''}`, a.text);
    case 'use':
      return say(`drinks ${stuff || 'tonic'}`);
    case 'world_event':
      return { who: 'The land', rest: a.text || String(a.event || 'shifts').replace(/_/g, ' '), quote: '', secret: '' };
    default: {
      const bits = [String(a.kind ?? 'acts'), stuff, first ? `(${actTo(a)})` : '', a.number ? `(${mach})` : ''];
      return say(a.plain ?? bits.filter(Boolean).join(' '), a.plain ? '' : a.text);
    }
  }
}

const trouble = (c) => (c.trouble ? `${c.trouble === c.size ? (c.size === 1 ? 'it' : 'all') : count(c.trouble)} ${c.trouble === 1 ? 'is' : 'are'} in trouble` : '');

/** What the machines of one being did on a day, in few words. The panel of the being says all of it. */
function crewWords(c) {
  const did = [];
  if (amounts(c.brought)) did.push(`brought them ${amounts(c.brought)}`);
  const others = [...c.others.entries()].sort((a, b) => sumOf(b[1]) - sumOf(a[1]));
  if (others.length) did.push(`gave ${partyName(others[0][0])} ${amounts(others[0][1])}${others.length > 1 ? ` and something to ${plural(others.length - 1, 'other')}` : ''}`);
  if (c.built > 0.05) did.push(`built with ${num(c.built, 1)} of material`);
  if (!did.length && amounts(c.got)) did.push(`got ${amounts(c.got)} from the land`);
  const cost = did.length && amounts(c.used) ? ` for ${amounts(c.used)} of theirs` : '';
  return `${did.length ? listed(did) : 'got nothing done'}${cost}${trouble(c) ? `; ${trouble(c)}` : ''}${amounts(c.own) ? `. ${c.boss} dug ${amounts(c.own)}` : ''}`;
}

/** The same, whole, as rows [what, how much] for the panel of the being. */
export function crewRows(c) {
  const rows = [['Got from the land', amounts(c.got, 2)], ['Brought them', amounts(c.brought, 2)]];
  for (const [name, what] of [...c.others.entries()].sort((a, b) => sumOf(b[1]) - sumOf(a[1]))) rows.push([`Gave ${partyName(name)}`, amounts(what, 2)]);
  rows.push(['Took from them', amounts(c.used, 2)], ['Built in', c.built > 0.005 ? `${num(c.built, 2)} of material` : '']);
  return rows.filter((r) => r[1]);
}

const sumOf = (o) => Object.values(o).reduce((a, v) => a + v, 0);

/**
 * In a world in which machines take orders their work of a day is hundreds of sums. Here it becomes one line for each
 * being they listen to. It stands at the hour at which the last of them was done, for only then is it true.
 * bossOf(number) tells whom a machine listens to, troubles is { "program 3": "step 2, ..." } of that day.
 */
export function sumUpCrews(acts, bossOf, troubles = {}) {
  const crews = new Map();
  const team = (number) => {
    const boss = bossOf(number) || '';
    if (!crews.has(boss)) crews.set(boss, { boss, brought: {}, others: new Map(), got: {}, used: {}, own: {}, built: 0, ids: new Set(), trouble: 0, till: 0, n: 0, i: null });
    const c = crews.get(boss);
    c.ids.add(number);
    return c;
  };
  const add = (sums, a) => { sums[a.what ?? 'things'] = (sums[a.what ?? 'things'] || 0) + (Number(a.units) || 0); };
  const rest = [];
  const own = [];
  for (const a of acts) {
    const number = a.by_orders ? machineNumber(a.by) : null;
    if (number === null) {
      if (a.by_orders && a.kind === 'gather') own.push(a);
      else rest.push(a.by_orders && a.till ? { ...a, hour: Math.min(24, a.till) } : a);
      continue;
    }
    const c = team(number);
    const other = a.to?.[0];
    if (a.kind === 'give' && other === c.boss) add(c.brought, a);
    else if (a.kind === 'give' && other) {
      if (!c.others.has(other)) c.others.set(other, {});
      add(c.others.get(other), a);
    } else if (a.kind === 'take' && other === c.boss) add(c.used, a);
    else if (a.kind === 'gather') add(c.got, a);
    else if (a.kind === 'build') c.built += Number(a.units) || 0;
    c.till = Math.max(c.till, a.till ?? a.hour);
    c.i ??= a.i;
    c.n += 1;
  }
  for (const name of Object.keys(troubles)) {
    const number = machineNumber(name);
    if (number !== null) team(number).trouble += 1;
  }
  for (const a of own) {
    const c = crews.get(a.by);
    if (!c) rest.push({ ...a, hour: Math.min(24, a.till ?? a.hour) });
    else {
      add(c.own, a);
      c.n += 1;
      c.till = Math.max(c.till, a.till ?? a.hour);
    }
  }
  let none = -2;
  for (const c of crews.values()) {
    c.size = Math.max(c.ids.size, bossOf.size?.(c.boss) || 0);
    c.who = c.boss ? `${c.boss}'s ${c.size === 1 ? 'machine' : `${count(c.size)} machines`}` : c.size === 1 ? 'One machine without orders' : `${count(c.size)} machines without orders`;
    rest.push({ i: c.i ?? (none -= 1), hour: Math.min(24, c.till || 24), kind: 'crew', by: c.boss, to: [], crew: c, sums: c.n });
  }
  return rest;
}

/** Acts of one being in one moment that differ only in amount become one line that keeps every amount. */
export function groupActs(acts) {
  const out = [];
  for (const a of acts) {
    const last = out[out.length - 1];
    if (last && a.kind === 'gather' && last.kind === 'gather' && last.by === a.by && last.what === a.what && last.hour === a.hour && String(last.at) === String(a.at)) {
      last.amounts.push(a.units);
      last.n += 1;
      continue;
    }
    if (last && a.kind === 'ran' && !a.text && last.by === a.by && last.hour === a.hour) {
      last.n += 1; // what the machine did in its night is said already
      continue;
    }
    out.push({ ...a, amounts: [a.units], n: a.sums ?? 1 });
  }
  return out;
}

/**
 * A text that is shown short first and opens whole on a click. Both forms are in the page,
 * so opening it needs nothing but the button (data-do="whole", handled in app.js).
 */
export function foldable(text, limit = 300, words = '') {
  const s = String(text ?? '');
  const short = shorten(s, limit);
  if (short === null) return `<div class="words">${marked(s, words)}</div>`;
  return `<div class="words fold"><span class="fold-short">${marked(short, words)} …</span><span class="fold-full" hidden>${marked(s, words)}</span><button type="button" class="link" data-do="whole">Show the whole text (${count(s.length)} characters)</button></div>`;
}

/** The element that has the focus by the keyboard. After a click with the mouse there is none to go back to. */
export function keyFocus() {
  return document.activeElement?.matches?.(':focus-visible') ? document.activeElement : null;
}
