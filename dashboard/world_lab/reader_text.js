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

export function toLabel(to) {
  const s = Array.isArray(to) ? to.map(partyName).join(', ') : String(to ?? '');
  const near = /^(\d+) near$/.exec(s);
  return near ? `the ${near[1]} near` : partyName(s);
}

const WORDS = new Set(['say', 'wrote']);
const BOOKS = new Set(['book', 'added to book']);
const NEWS = new Set(['died', 'born', 'asleep', 'woke', 'program', 'removed', 'drought']);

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
  const say = (rest, quote = '', secret = '') => ({ who, rest, quote: String(quote ?? ''), secret: String(secret ?? '') });
  switch (a.kind) {
    case 'gather':
      return say(`${machine === null ? 'digs' : 'brings up'} ${stuff}${place(a.at)}`);
    case 'move':
      if (a.till !== undefined && a.till <= a.hour) return say(`stays at ${Array.isArray(a.at) ? a.at.join(',') : 'their place'}`);
      return say(`walks to ${Array.isArray(a.at) ? a.at.join(',') : 'another place'}`);
    case 'give':
      return machineNumber(first) === null ? say(`gives ${actTo(a)} ${stuff}`, a.text) : say(`puts ${stuff} into ${partyName(first)}`, a.text);
    case 'take':
      return say(`takes ${stuff} out of ${first ? partyName(first) : mach}`);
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
    default: {
      const bits = [String(a.kind ?? 'acts'), stuff, first ? `(${actTo(a)})` : '', a.number ? `(${mach})` : ''];
      return say(a.plain ?? bits.filter(Boolean).join(' '), a.plain ? '' : a.text);
    }
  }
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
    out.push({ ...a, amounts: [a.units], n: 1 });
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
