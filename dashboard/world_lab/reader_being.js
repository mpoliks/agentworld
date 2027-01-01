// WORLD LAB · One being: state, energy over the days, dealings, buildings, latest private note,
// and the doors to their books and conversations. Shown in the left drawer.

import { DASH, amounts, count, esc, foldable, listed, modelColor, num, plural } from './reader_text.js';
import { partners } from './reader.js';
import { crewOf } from './reader_machine.js';

const W = 340;
const H = 74;
const TOP = 6;
const BOTTOM = 58;

export class BeingPanel {
  /** host: { words, frame(), day(), track(name), where(name), goneMachines(), portrait(model), mode(), hasMaterials(), morning(), crew(name), isPast(i), refresh(name) } */
  constructor(host) {
    this.host = host;
    this._asked = '';
  }

  /** What the archive says of this being; asks once and draws again when the answer is here. */
  _archive(name) {
    const w = this.host.words;
    const got = { agents: w.peek('agents'), book: w.peek(`book:${name}`), talk: w.peek(`talk:${name}::::`) };
    const key = `${w.id}:${name}`;
    if ((!got.agents || !got.book || !got.talk) && this._asked !== key) {
      this._asked = key;
      Promise.allSettled([w.agents(), w.book(name), w.talk({ agent: name })]).then(() => {
        if (this._asked === key) this._asked = '';
        this.host.refresh(name);
      });
    }
    return got;
  }

  html(name) {
    const { host } = this;
    const frame = host.frame();
    const day = host.day();
    const p = (frame?.people || []).find((x) => x.name === name);
    if (!p) return `<p class="empty">${esc(name)} is not in this world.</p>`;
    const { agents, book, talk } = this._archive(name);
    const row = agents?.find((a) => a.name === name);
    const track = host.track(name);
    const place = host.where(name);
    return `
      <div class="being-top" style="--c:${modelColor(p.model)}">
        <img src="${esc(host.portrait(p.model))}" alt="">
        <div>
          <div class="being-name">${esc(p.name)}</div>
          <div class="being-model">${esc(p.model)}</div>
          ${this._state(p, track, row, day)}
        </div>
      </div>
      <div class="doors">
        <button type="button" class="xbtn" data-do="books" data-who="${esc(name)}">Both books${row ? ` (${count(Math.max(row.public, row.private))})` : ''}</button>
        <button type="button" class="xbtn" data-do="talk" data-who="${esc(name)}">Conversations${row ? ` (${count(row.say + row.give)})` : ''}</button>
        ${p.alive ? `<button type="button" class="xbtn" data-do="look" data-who="${esc(name)}">Look at them</button>` : ''}
        ${p.alive && host.mode() !== 'live' ? `<button type="button" class="xbtn" data-do="go-along" data-who="${esc(name)}" title="Play, and let the camera stay with them">Go along with them</button>` : ''}
      </div>
      <dl class="facts">
        <dt>Energy</dt><dd>${this._energyToday(p, track, frame, day)}</dd>
        <dt>Materials</dt><dd>${this._materials(p)}</dd>
        <dt>Place</dt><dd>${place ? `${esc(place.x)},${esc(place.y)}` : DASH}</dd>
      </dl>
      ${this._energy(track, day)}
      <h3>Latest private note</h3>
      ${this._note(name, book, day)}
      ${crewOf(name, frame, host.crew(name), day)}
      ${p.orders ? `<h3>Orders for their own body <small>${p.cut ? 'the first steps' : ''}</small></h3><div class="words">${esc(p.orders)}</div>${this._bodyDid(p, day)}` : ''}
      <h3>Dealt with most <small>up to day ${esc(day)}</small></h3>
      ${this._dealings(name, talk, day, agents)}
      <h3>Built</h3>
      ${this._built(name, frame)}`;
  }

  _state(p, track, row, day) {
    if (!p.alive) return `<span class="st-pill dead">Dead${row?.died ? ` since the night of day ${esc(row.died)}` : ''}</span>`;
    if (p.awake) return '<span class="st-pill ok">Awake</span>';
    let since = null;
    if (track) {
      for (const t of track) {
        if (t.day > (this.host.morning() ? day - 1 : day)) break;
        since = t.alive && !t.awake ? since ?? t.day : null;
      }
    }
    return `<span class="st-pill warn">Asleep${since !== null ? ` since the night of day ${esc(since)}` : p.asleep_days ? `, ${plural(p.asleep_days, 'day')}` : ''}</span>`;
  }

  _energyToday(p, track, frame, day) {
    if (!p.alive) return DASH;
    if (this.host.mode() === 'live' || frame.under_way) return `<b>${num(p.energy, 2)}</b> now`;
    if (!this.host.morning()) return `<b>${num(p.energy, 2)}</b> at the end of day ${esc(day)}`;
    const end = track?.find((t) => t.day === day);
    return `<b>${num(p.energy, 2)}</b> this morning, <b>${end?.alive ? num(end.energy, 2) : DASH}</b> at the end of day ${esc(day)}`;
  }

  _materials(p) {
    if (!p.alive) return DASH;
    const inv = Object.entries(p.inv || {});
    if (inv.length) return inv.map(([k, v]) => `<span class="inv-chip">${esc(k)} <b>${num(v, 2)}</b></span>`).join(' ');
    return this.host.hasMaterials() ? 'none' : `${DASH} <span class="dim">(this recording does not say)</span>`;
  }

  _energy(track, day) {
    if (!track || track.length < 2) return '';
    const pts = track.filter((t) => t.alive);
    if (!pts.length) return '';
    const d0 = track[0].day;
    const d1 = track[track.length - 1].day;
    const max = Math.max(1, ...pts.map((t) => t.energy));
    const x = (d) => 4 + ((d - d0) / Math.max(1, d1 - d0)) * (W - 8);
    const y = (e) => BOTTOM - (e / max) * (BOTTOM - TOP);
    const line = pts.map((t, k) => `${k ? 'L' : 'M'}${x(t.day).toFixed(1)},${y(t.energy).toFixed(1)}`).join('');
    const half = (W - 8) / Math.max(1, d1 - d0) / 2;
    const naps = pts.filter((t) => !t.awake).map((t) => `<rect x="${(x(t.day) - half).toFixed(1)}" y="${TOP}" width="${(half * 2).toFixed(1)}" height="${BOTTOM - TOP}" class="nap"/>`).join('');
    const now = pts.find((t) => t.day === day);
    const here = day >= d0 && day <= d1 ? `<line x1="${x(day)}" x2="${x(day)}" y1="${TOP}" y2="${BOTTOM}" class="at"/>${now ? `<circle cx="${x(day)}" cy="${y(now.energy)}" r="4" class="dot"/>` : ''}` : '';
    return `<h3>Energy at the end of each day <small>${naps ? 'shaded: asleep' : ''}</small></h3>
      <div class="energy" data-do="energy" data-d0="${d0}" data-d1="${d1}">
        <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(`Energy from day ${d0} to day ${d1}, highest ${num(max, 1)}`)}">
          ${naps}<line x1="4" x2="${W - 4}" y1="${BOTTOM}" y2="${BOTTOM}" class="base"/><path d="${line}" class="run"/>${here}
          <text x="4" y="${H - 3}">day ${d0}</text><text x="${W - 4}" y="${H - 3}" text-anchor="end">day ${d1}</text>
        </svg>
        <div class="energy-tip" data-max="${max}">highest ${num(max, 1)}</div>
      </div>`;
  }

  _note(name, book, day) {
    if (!book) return '<p class="dim">Reading…</p>';
    const e = book.entries.filter((x) => x.private && (x.day < day || (x.day === day && this.host.isPast(x.i)))).pop();
    if (!e) return `<p class="dim">${book.entries.some((x) => x.private) ? 'None yet by this hour.' : 'They wrote nothing in a private book.'}</p>`;
    return `<div class="note prv-box"><div class="note-head">Private book, day ${esc(e.day)}</div>${foldable(e.private, 320)}
      <button type="button" class="link" data-do="books" data-who="${esc(name)}" data-i="${e.i}">Open the books here</button></div>`;
  }

  _dealings(name, talk, day, agents) {
    if (!talk) return '<p class="dim">Reading…</p>';
    const top = partners(name, talk, day).slice(0, 6);
    if (!top.length) return '<p class="dim">Nobody yet.</p>';
    const most = top[0][1].say + top[0][1].give;
    const models = Object.fromEntries((agents || []).map((a) => [a.name, a.model]));
    const sums = { gave: new Map(), got: new Map() };
    for (const t of talk) {
      if (t.kind !== 'give' || t.day > day || !t.to.length) continue;
      const m = t.by === name ? sums.gave : sums.got;
      m.set(t.what, (m.get(t.what) || 0) + t.units);
    }
    const list = (m) => [...m.entries()].sort((a, b) => b[1] - a[1]).map(([k, v]) => `${num(v, 2)} ${esc(k)}`).join(', ') || 'nothing';
    return `<div class="bars">${top.map(([other, p]) => `
        <button type="button" class="bar-row" data-do="talk" data-who="${esc(name)}" data-other="${esc(other)}" style="--c:${modelColor(models[other])}" title="Open their conversation">
          <span class="bar-name">${esc(other)}</span><span class="bar-track"><i style="width:${((100 * (p.say + p.give)) / most).toFixed(1)}%"></i></span>
          <span class="bar-n">${plural(p.say, 'message')}, ${plural(p.give, 'gift')}</span>
        </button>`).join('')}</div>
      <p class="sums"><b>Gave other beings</b> ${list(sums.gave)}.<br><b>Got from them</b> ${list(sums.got)}.</p>`;
  }

  /** What their own body did by those orders, out of the frame of the day. */
  _bodyDid(p, day) {
    const d = p.did || {};
    const bits = [amounts(d.got, 2) && `got ${amounts(d.got, 2)}`, amounts(d.gave, 2) && `gave ${amounts(d.gave, 2)}`, amounts(d.took, 2) && `took ${amounts(d.took, 2)}`, d.tiles && `went ${plural(d.tiles, 'square')}`].filter(Boolean);
    return bits.length ? `<p class="sums"><b>On the whole of day ${esc(day)}</b> their body ${esc(listed(bits))}.</p>` : '';
  }

  _built(name, frame) {
    const mine = (m) => m.maker === name || (m.builders || []).includes(name);
    const own = (frame?.machines || []).filter(mine);
    const gone = this.host.goneMachines().filter(mine);
    const fallen = gone.length ? `<p class="dim">No longer standing: ${gone.slice(0, 12).map((m) => `machine ${esc(m.id)} (last seen on day ${esc(m.day)})`).join(', ')}${gone.length > 12 ? ` and ${count(gone.length - 12)} more` : ''}.</p>` : '';
    if (!own.length) return fallen || '<p class="dim">No machine so far.</p>';
    const row = (m) => `<div class="built">
      <button type="button" class="link" data-do="machine" data-id="${esc(m.id)}">Machine ${esc(m.id)}</button>
      <span class="dim">${m.maker === name ? (m.initial ? 'theirs from the first day' : 'begun by them') : `helped to build, begun by ${esc(m.maker)}`}${m.deep_energy ? `, ${num(m.deep_energy, 1)} deep energy so far` : ''}</span>
      ${foldable(m.about, 130)}</div>`;
    return own.slice(0, 6).map(row).join('') + (own.length > 6 ? `<details><summary>The other ${count(own.length - 6)}</summary>${own.slice(6).map(row).join('')}</details>` : '') + fallen;
  }

  /** The value under the pointer, for the energy line. */
  hover(box, clientX) {
    const r = box.getBoundingClientRect();
    const d0 = Number(box.dataset.d0);
    const d1 = Number(box.dataset.d1);
    const f = Math.max(0, Math.min(1, ((clientX - r.left) / r.width * W - 4) / (W - 8)));
    return Math.round(d0 + f * (d1 - d0));
  }
}
