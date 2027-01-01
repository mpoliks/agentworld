// WORLD LAB · One machine: what it is, what it is made of, whom it listens to, its orders step by step, what it
// could not do, and what it got, gave and carried on the day shown. Drawn in the left drawer.

import { DASH, amounts, clock, count, crewRows, esc, foldable, machineNumber, nameTag, num, partyName, plural } from './reader_text.js';

/** "go to 9 8; work 1 hours" as its steps. */
function steps(text) {
  return String(text || '').split(/;|\n/).map((s) => s.trim()).filter(Boolean);
}

export class MachinePanel {
  /** host: { words, frame(), day(), frames(), mode(), model(name), where(id), isPast(i), refresh(id) } */
  constructor(host) {
    this.host = host;
    this._asked = '';
  }

  /** What the archive says of it: who began it, all its orders, and what was built into it on which day. */
  _archive(m) {
    const w = this.host.words;
    const number = Number(m.id);
    const days = [...new Set(this.host.frames().flatMap((f) => (f.day <= this.host.day() && (f.comms || []).some((c) => c.kind === 'build' && Number(c.number) === number) ? [f.day] : [])))];
    const got = { about: w.peek(`machine:${number}`), days: days.map((d) => w.peek(`day:${d}`)) };
    const key = `${w.id}:${number}:${days.length}`;
    if ((got.about === undefined || got.days.includes(undefined)) && this._asked !== key) {
      this._asked = key;
      Promise.allSettled([w.machine(number), ...days.map((d) => w.day(d))]).then(() => this.host.refresh(number));
    }
    return got;
  }

  html(m) {
    const { host } = this;
    const day = host.day();
    const frame = host.frame();
    const { about, days } = this._archive(m);
    const place = host.where(m.id) || m;
    const person = (name) => (machineNumber(name) === null ? nameTag(name, host.model(name)) : this._door(machineNumber(name)));
    const now = host.mode() === 'live' || frame.under_way;
    const does = Object.entries(m.does || {}).map(([k, v]) => `${esc(k)} <b>${num(v, 2)}</b>`).join(', ');
    return `
      <div class="being-top" style="--c:#9ef3ff"><img src="/world_lab/assets/buildings/${esc(m.kind || 'dig')}.png" alt="" style="object-fit:contain">
        <div><div class="being-name">Machine ${esc(m.id)}</div><div class="being-model">at ${esc(place.x)},${esc(place.y)}</div>
          <span class="st-pill ${m.locked ? 'warn' : 'ok'}">${m.locked ? 'Locked' : 'Open'}</span>${m.trouble ? ' <span class="st-pill warn">In trouble</span>' : ''}</div></div>
      <div class="doors"><button type="button" class="xbtn" data-do="look-machine" data-id="${esc(m.id)}">Look at it</button>
        ${m.boss && host.mode() !== 'live' ? `<button type="button" class="xbtn" data-do="go-along-machine" data-id="${esc(m.id)}" title="Play, and let the camera stay with it">Go along with it</button>` : ''}</div>
      ${m.boss ? `<p class="sums"><b>It listens to</b> ${person(m.boss)}</p>` : ''}
      <h3>What it is, in its maker's words</h3>
      <div class="words">${esc(about?.about || m.about) || DASH}</div>
      ${about?.why ? `<div class="dim">The engineer said: ${esc(about.why)}</div>` : ''}
      ${does ? `<p class="sums"><b>It can</b> ${does} <span class="dim">(from 0 to 1)</span></p>` : ''}
      ${about?.weapon ? `<p class="sums"><b>As a weapon</b> it reaches up to <b>${num(about.weapon.reach)}</b> tiles. Against beings <b>${num(about.weapon.beings, 2)}</b>, machines <b>${num(about.weapon.machines, 2)}</b>, guard <b>${num(about.weapon.guard, 2)}</b> <span class="dim">(1 is what it is best against)</span></p>${about.weapon.why ? `<div class="dim">${esc(about.weapon.why)}</div>` : ''}` : ''}
      ${this._orders(m, about, day)}
      ${this._today(m, day, now)}
      <h3>Who built it</h3>
      <div>${[...new Set([m.made_by, m.maker, ...(m.builders || [])])].filter(Boolean).map((b) => `${person(b)}${b === m.made_by ? ' <span class="dim">put it together, by order</span>' : b === m.maker ? ` <span class="dim">${m.made_by ? 'gave that order' : m.initial ? 'had it from the first day' : 'began it'}${about?.day ? `, day ${esc(about.day)}` : ''}</span>` : ''}`).join('<br>') || DASH}</div>
      <h3>What it is made of</h3>
      ${this._made(m, days, now)}
      <h3>${now ? 'Now' : 'At the end of this day'}</h3>
      <dl class="facts"><dt>In store</dt><dd><b>${num(m.energy, 2)}</b> energy</dd><dt>Strength</dt><dd><b>${num(m.strength, 2)}</b></dd>${m.deep_energy || m.kind === 'deep' ? `<dt>Deep energy</dt><dd><b>${num(m.deep_energy, 2)}</b> brought up so far</dd>` : ''}</dl>`;
  }

  _door(number) {
    return `<button type="button" class="link" data-do="machine" data-id="${esc(number)}">Machine ${esc(number)}</button>`;
  }

  _orders(m, about, day) {
    const given = (about?.orders || []).filter((o) => o.day < day || (o.day === day && this.host.isPast(o.i)));
    const last = given[given.length - 1];
    if (!last && !m.orders) return m.boss ? '<h3>Its orders</h3><p class="dim">None yet by this hour.</p>' : '';
    const list = steps(last ? last.text : m.orders);
    // "step 5, if energy < 1: ..." names the step at which it stood still; it holds for the evening of the day shown
    const stuck = m.trouble && (!last || last.text.startsWith(String(m.orders || '').slice(0, 40))) ? Number(/^step (\d+)/.exec(m.trouble)?.[1]) : 0;
    const older = given.slice(0, -1).reverse();
    const trouble = (about?.trouble || []).filter((t) => t.day < day).reverse();
    return `<h3>Its orders <small>${last ? `from ${esc(last.by)}, day ${esc(last.day)}` : ''}</small></h3>
      ${list.length ? `<ol class="steps">${list.map((s, k) => `<li${k + 1 === stuck ? ' class="stuck"' : ''}>${esc(s)}</li>`).join('')}</ol><div class="dim">It goes through them again and again.${!last && m.cut ? ' More steps follow.' : ''}</div>` : '<p class="dim">They were taken away again.</p>'}
      ${m.trouble ? `<div class="note trouble-box"><div class="note-head">What it could not do when day ${esc(day)} ended</div><div class="words">${esc(about?.trouble?.find((t) => t.day === day)?.text || m.trouble)}</div></div>` : ''}
      ${older.length ? `<details><summary>${plural(older.length, 'earlier order')}</summary>${older.map((o) => `<div class="built"><span class="dim">Day ${esc(o.day)}, from ${esc(o.by)}</span>${o.text ? foldable(o.text, 200) : '<div class="dim">taken away</div>'}</div>`).join('')}</details>` : ''}
      ${trouble.length ? `<details><summary>In trouble on ${plural(trouble.length, 'earlier day')}</summary>${trouble.map((t) => `<div class="built"><span class="dim">Day ${esc(t.day)}</span><div class="words">${esc(t.text)}</div></div>`).join('')}</details>` : ''}`;
  }

  /** What it did on the day shown: out of the acts of the day, which name the others, or else out of the frame. */
  _today(m, day, now) {
    const name = `program ${m.id}`;
    const acts = (this.host.words.peek(`day:${day}`)?.acts || []).filter((a) => a.by === name && a.by_orders);
    const did = m.did || {};
    const whom = (a) => (a.to?.[0] ? (machineNumber(a.to[0]) === null ? nameTag(a.to[0], this.host.model(a.to[0])) : this._door(machineNumber(a.to[0]))) : 'the ground');
    const span = (a) => `<span class="dim">${a.times > 1 ? `${count(a.times)} times, ` : ''}${clock(a.hour)}${a.till > a.hour ? ` to ${a.till >= 24 ? 'midnight' : clock(a.till)}` : ''}</span>`;
    const verb = { gather: 'Got', give: 'Gave', take: 'Took', build: 'Built in' };
    const rows = acts.filter((a) => verb[a.kind]).map((a) => `<tr><td>${verb[a.kind]}</td><td><b>${num(a.units, 2)}</b> ${esc(a.what)}${a.kind === 'gather' ? '' : a.kind === 'give' ? ` to ${whom(a)}` : a.kind === 'take' ? ` from ${whom(a)}` : ` ${esc(partyName(a.to?.[0]))}`}<br>${span(a)}</td></tr>`);
    if (!rows.length) {
      for (const [k, words] of [['got', 'Got'], ['gave', 'Gave'], ['took', 'Took']]) if (amounts(did[k], 2)) rows.push(`<tr><td>${words}</td><td>${esc(amounts(did[k], 2))}</td></tr>`);
      if (did.built) rows.push(`<tr><td>Built in</td><td><b>${num(did.built, 2)}</b> of material</td></tr>`);
    }
    if (did.tiles) rows.push(`<tr><td>Went</td><td><b>${count(did.tiles)}</b> ${Number(did.tiles) === 1 ? 'square' : 'squares'}</td></tr>`);
    if (!rows.length && !m.boss) return '';
    return `<h3>What it did <small>${this.host.mode() === 'live' ? 'on the day before' : now ? 'so far' : `on the whole of day ${esc(day)}`}</small></h3>
      ${rows.length ? `<table class="did">${rows.join('')}</table>` : '<p class="dim">Nothing that the history tells of.</p>'}`;
  }

  _made(m, days, now) {
    const put = {};
    for (const d of days) for (const a of d?.acts || []) if (a.kind === 'build' && Number(a.number) === Number(m.id) && a.what) put[a.what] = (put[a.what] || 0) + (Number(a.units) || 0);
    const sum = Object.values(put).reduce((a, v) => a + v, 0);
    const list = Object.entries(put).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<span class="inv-chip">${esc(k)} <b>${num(v, 2)}</b></span>`).join(' ');
    const all = Number(m.matter_total) || 0;
    const weighs = `<div class="dim">${now ? 'Now it weighs' : 'At the end of this day it weighs'} <b>${num(m.matter_total, 1)}</b>${list ? (all > sum + 0.15 ? `, so ${num(all - sum, 1)} came in another way` : all < sum - 0.15 ? `; ${num(sum - all, 1)} has worn away since` : '') : ''}.</div>`;
    return `${list ? `<div>Put into it by beings: ${list}</div>` : m.initial ? '<div>It stood there whole on the first day.</div>' : ''}${weighs}`;
  }
}

/** The machines that listen to one being, for the being's panel. */
export function crewOf(name, frame, sums, day) {
  const own = (frame?.machines || []).filter((m) => m.boss === name);
  if (!own.length) return '';
  const stuck = own.filter((m) => m.trouble);
  const row = (m) => `<button type="button" class="crew-row" data-do="machine" data-id="${esc(m.id)}"><b>Machine ${esc(m.id)}</b><span>${esc(steps(m.orders)[0] || 'no orders')}${steps(m.orders).length > 1 ? ` and ${plural(steps(m.orders).length - 1, 'more step')}` : ''}</span>${m.trouble ? '<i>in trouble</i>' : ''}</button>`;
  const list = [...stuck, ...own.filter((m) => !m.trouble)];
  return `<h3 id="crew">Machines that listen to them <small>${count(own.length)}${stuck.length ? `, ${count(stuck.length)} in trouble` : ''}</small></h3>
    ${sums && crewRows(sums).length ? `<table class="did">${crewRows(sums).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('')}</table><div class="dim">All of them together, on the whole of day ${esc(day)}.</div>` : ''}
    ${list.slice(0, 8).map(row).join('')}${list.length > 8 ? `<details><summary>The other ${count(list.length - 8)}</summary>${list.slice(8).map(row).join('')}</details>` : ''}`;
}
