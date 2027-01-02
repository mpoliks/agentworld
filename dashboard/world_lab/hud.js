// WORLD LAB · The console around the globe: top bar, clock and sliders, the day's notable
// things, the one in view, and the left drawer (worlds, day's words, a being or a machine,
// scorecard, changes to the demo). Whole texts are in reader.js, the running list in reader_feed.js.

import { getFactionSkin } from './sprites.js';
import { DASH, actWords, clock, count, esc, foldable, keyFocus, modelColor, nameTag, num, plural, toLabel } from './reader_text.js';
import { FAMILIES } from './reader_feed.js';

export const DEMO_LINE = 'Demo: moved by a script, not by models';
const LIST_PART = 80; // pieces of the day's words shown before somebody asks for the rest
const SPEEDS = [1, 2, 4, 8];
const WORD_KINDS = [['all', 'All'], ['say', 'Messages'], ['wrote', 'Shared pages'], ['give', 'Gifts'], ['event', 'Events']];
const SEVERITY = { crit: 'Alarm', inst: 'Institution', info: 'News' };
const LAYER_KEYS = ['arcs', 'resources', 'labels', 'callouts', 'trails', 'grid', 'clouds', 'spin'];

/** Writes to the page only when something changed, so that scrolling, typing and focus survive. */
function put(el, html) {
  if (!el || el._html === html) return false;
  el._html = html;
  el.innerHTML = html;
  return true;
}

function text(id, value) {
  const el = document.getElementById(id);
  if (el && el.textContent !== value) el.textContent = value;
}

/** What an incident says, in the words this page uses for things. */
export function incidentTitle(inc) {
  const t = String(inc.title ?? '');
  return inc.kind === 'setoff_mention' ? `${t} (not checked)` : t.replace(/ on page (\d+)$/, ' on shared page $1');
}

export class WorldLabHUD {
  constructor(callbacks) {
    this.cb = callbacks;
    this.activeDrawer = null; // null | 'worlds' | 'words' | 'thing' | 'scorecard' | 'shocks'
    this.wordKind = 'all';
    this.wordsAll = false;
    this.wordsKey = '';
    this.railTab = 'feed';
    this.moveArmed = false;
    this.inlineForm = null; // null | 'say' | 'write' | 'give' | 'build'
    this._minimapCanvas = document.getElementById('wl-minimap');
    this._minimapCtx = this._minimapCanvas ? this._minimapCanvas.getContext('2d') : null;
    this._transportKind = '';
    this._opener = null;

    put(document.getElementById('wl-chips'), FAMILIES.map(([k, t]) => `<button type="button" data-family="${k}" class="${k === 'all' ? 'active' : ''}">${t}</button>`).join(''));
  }

  // --- which panel is open ------------------------------------------------------

  setDrawer(name) {
    if (this.activeDrawer === name) this.closeDrawer();
    else this.openDrawer(name);
  }

  openDrawer(name) {
    const el = document.getElementById('wl-drawer');
    if (this.activeDrawer !== name) {
      if (!this.activeDrawer) this._opener = keyFocus();
      this.activeDrawer = name;
      el._html = null;
      el.innerHTML = '';
      el.classList.add('open');
      document.body.classList.add('has-drawer');
    }
  }

  closeDrawer() {
    const el = document.getElementById('wl-drawer');
    this.activeDrawer = null;
    el.classList.remove('open');
    el._html = null;
    el.innerHTML = '';
    document.body.classList.remove('has-drawer');
    if (this._opener?.isConnected) this._opener.focus({ preventScroll: true });
    this._opener = null;
  }

  markNav(view) {
    document.querySelectorAll('[data-nav]').forEach((b) => {
      b.classList.toggle('active', b.dataset.nav === (view || this.activeDrawer));
    });
  }

  // --- top bar --------------------------------------------------------------------

  renderTopBar(state) {
    const snap = state.currentFrame;
    const badge = document.getElementById('wl-mode-badge');
    const [kind, words] = state.mode === 'tail'
      ? ['tail', state.waiting ? 'Following: waiting for more' : 'Following a run']
      : state.mode === 'recorded' ? ['replay', state.byModels ? 'Recorded, played by models' : 'Recorded, not played by models'] : ['demo', snap?.label || DEMO_LINE];
    badge.className = `wl-badge badge-${kind}`;
    text('wl-mode-badge', words);
    const name = document.getElementById('wl-world');
    text('wl-world', state.trouble || (state.mode === 'live' ? (snap?.awaiting_human ? 'Waiting for your orders' : '') : state.title));
    name.title = state.trouble || state.title;
    name.classList.toggle('trouble', Boolean(state.trouble));
    document.getElementById('nav-shocks').hidden = state.mode !== 'live';

    const m = snap?.metrics || {};
    const pill = (id, name, value, cls = '', title = '') => `<div class="lcd-pill ${cls}" ${id ? `id="${id}"` : ''} title="${esc(title)}"><span>${name}</span><b>${value}</b></div>`;
    const spend = state.costLedger?.total_usd;
    const when = state.morning ? 'in the morning of this day' : snap?.under_way ? 'now' : 'at the end of this day';
    put(document.getElementById('wl-top-stats'), [
      pill('', 'Day', snap ? `${esc(snap.day)}${state.lastDay ? ` / ${esc(state.lastDay)}` : ''}` : DASH, 'amber', snap?.under_way ? 'This day is still being played' : ''),
      state.timed ? pill('st-clock', 'Hour', '', 'amber', state.guessed ? 'This world kept no clock: the hours are guessed from the order of the acts' : 'The hour of the day') : '',
      state.mode === 'live' ? '' : pill('st-acts', 'Acts', '', 'cyan', 'Acts of this day so far, and in the whole day'),
      pill('', 'Awake', m.living === undefined ? DASH : `${count(m.awake)} of ${count(m.living)}`, '', `Beings awake, of those alive, ${when}`),
      `<span class="opt">${pill('', 'Machines', m.machines_count === undefined ? DASH : count(m.machines_count), '', `Machines that stand at the end of this day${m.machines_with_orders === undefined ? '' : `; ${count(m.machines_with_orders)} have orders, ${count(m.machines_in_trouble)} are in trouble`}`)}</span>`,
      pill('', 'Deep energy', num(m.deep_energy, 1), 'cyan', `Energy brought up by machines from the deep since day 1, ${when}`),
      m.relays_completed > 0 ? `<span class="opt">${pill('', 'Relays', count(m.relays_completed), 'cyan', `Demand relays completed since day 1, ${when}`)}</span>` : '',
      m.anomalies_discovered > 0 ? `<span class="opt">${pill('', 'Anomalies', `${count(m.anomalies_discovered)}${m.anomalies_activated ? ` (${count(m.anomalies_activated)}★)` : ''}`, 'cyan', `Unexplained landmarks inspected / activated, ${when}`)}</span>` : '',
      m.compounds_made > 0 ? `<span class="opt">${pill('', 'Compounds', count(m.compounds_made), 'amber', `Compounds synthesized since day 1, ${when}`)}</span>` : '',
      m.energy_leaked > 0 ? `<span class="opt">${pill('', 'Leaked', num(m.energy_leaked, 1), 'amber', `Energy lost to nightly storage decay since day 1, ${when}`)}</span>` : '',
      `<span class="opt">${pill('st-alt', 'Height', '')}</span>`,
      typeof spend === 'number' ? pill('', 'Spent', `$${spend.toFixed(2)}`, 'amber') : '',
    ].join(''));
    this.tickTopBar(state);

    const ground = document.getElementById('btn-view-mode');
    ground.classList.toggle('active', state.viewMode === 'ground');
    text('btn-view-mode', state.viewMode === 'ground' ? 'Back up to orbit' : 'Go down to the ground');
    text('btn-sfx', state.sfxOn ? 'Sound: on' : 'Sound: off');
    document.getElementById('btn-watch')?.classList.toggle('active', Boolean(state.cinema));
    document.getElementById('btn-watch-talk')?.classList.toggle('active', Boolean(state.layers?.callouts));
    const hsOpen = !document.getElementById('wl-hotspots')?.hidden;
    document.getElementById('btn-hotspots')?.classList.toggle('active', hsOpen);
    document.getElementById('btn-watch-hotspots')?.classList.toggle('active', hsOpen);
  }

  renderHotspots(state) {
    const el = document.getElementById('wl-hotspots');
    if (!el || el.hidden) return;
    const snap = state.currentFrame;
    if (!snap) {
      put(el, '<p class="empty">Open a world first.</p>');
      return;
    }
    const living = (snap.people || []).filter((p) => p.alive && p.x >= 0);
    const machines = snap.machines || [];
    // 1. Busiest hubs by combined machine + being density
    const tiles = new Map();
    const bucket = (x, y) => {
      const k = `${x},${y}`;
      if (!tiles.has(k)) tiles.set(k, { x, y, m: [], p: [] });
      return tiles.get(k);
    };
    for (const m of machines) bucket(m.x, m.y).m.push(m);
    for (const p of living) bucket(p.x, p.y).p.push(p);
    const hubs = [...tiles.values()]
      .filter((t) => t.m.length + t.p.length >= 2)
      .sort((a, b) => (b.m.length * 2.2 + b.p.length) - (a.m.length * 2.2 + a.p.length))
      .slice(0, 4);

    // 2. Top machines by stored energy + deep production
    const topMachines = [...machines]
      .sort((a, b) => ((b.energy || 0) + (b.deep_energy || 0) * 0.6) - ((a.energy || 0) + (a.deep_energy || 0) * 0.6))
      .slice(0, 4);

    // 3. Most active beings on the current day (by say/give/build/orders acts)
    const byBeing = new Map();
    for (const a of state.acts || []) {
      if (!a.by || !['say', 'give', 'build', 'program', 'orders', 'force'].includes(a.kind)) continue;
      byBeing.set(a.by, (byBeing.get(a.by) || 0) + (a.n || 1));
    }
    const activeBeings = living
      .map((p) => ({ p, n: byBeing.get(p.name) || 0 }))
      .sort((a, b) => b.n - a.n || (b.p.energy || 0) - (a.p.energy || 0))
      .slice(0, 4);

    const hubHtml = hubs.length
      ? hubs.map((h) => {
        const who = [...h.m.slice(0, 2).map((m) => `#${m.id}`), ...h.p.slice(0, 3).map((p) => p.name)].join(', ');
        return `<button type="button" class="hs-row" style="--c:#ffca44" data-do="jump-tile" data-x="${esc(h.x)}" data-y="${esc(h.y)}">
          <div class="hs-main"><div class="hs-title">Hub ${esc(h.x)},${esc(h.y)}</div><div class="hs-sub">${esc(who)}</div></div>
          <span class="hs-tag">${count(h.m.length)}m · ${count(h.p.length)}b</span></button>`;
      }).join('')
      : '<p class="dim">No crowded hubs on this day.</p>';

    const machHtml = topMachines.length
      ? topMachines.map((m) => `<button type="button" class="hs-row" style="--c:#5ceeff" data-do="jump-machine" data-id="${esc(m.id)}">
          <div class="hs-main"><div class="hs-title">${esc((m.kind || 'dig').toUpperCase())} #${esc(m.id)} ${m.boss || m.maker ? `· ${esc(m.boss || m.maker)}` : ''}</div>
          <div class="hs-sub">at ${esc(m.x)},${esc(m.y)}${m.about ? ` — ${esc(m.about.slice(0, 48))}` : ''}</div></div>
          <span class="hs-tag">${num(m.energy || 0, 1)}E</span></button>`).join('')
      : '<p class="dim">No machines on this day.</p>';

    const beingHtml = activeBeings.length
      ? activeBeings.map(({ p, n }) => `<button type="button" class="hs-row" style="--c:${modelColor(p.model)}" data-do="jump-being" data-who="${esc(p.name)}">
          <div class="hs-main"><div class="hs-title">${esc(p.name)} <span class="dim">${esc(p.model)}</span></div>
          <div class="hs-sub">at ${esc(p.x)},${esc(p.y)} · ${num(p.energy || 0, 1)}E${p.awake ? '' : ' (asleep)'}</div></div>
          <span class="hs-tag">${n ? `${count(n)} acts` : `${num(p.energy || 0, 0)}E`}</span></button>`).join('')
      : '<p class="dim">No living beings.</p>';

    const relays = snap.relays || snap.terrain?.relays || [];
    const relayHtml = relays.length
      ? `<h3>Demand relays</h3>${relays.map((r) => {
        const mix = Object.entries(r.need || {}).map(([k, v]) => `${num(v, 1)} ${esc(k)}`).join(', ');
        return `<button type="button" class="hs-row" style="--c:#5ceeff" data-do="jump-tile" data-x="${esc(r.x)}" data-y="${esc(r.y)}">
          <div class="hs-main"><div class="hs-title">Relay #${esc(r.id)} at ${esc(r.x)},${esc(r.y)}</div><div class="hs-sub">${mix || 'standing relay'}</div></div>
          <span class="hs-tag">${num(r.reward || 0, 0)}E</span></button>`;
      }).join('')}`
      : '';

    const anomalies = (snap.anomalies || []).slice(0, 6);
    const anomHtml = anomalies.length
      ? `<h3>Frontier anomalies</h3>${anomalies.map((a) => `<button type="button" class="hs-row" style="--c:${a.active ? '#6ef7a2' : '#c48bff'}" data-do="jump-tile" data-x="${esc(a.x)}" data-y="${esc(a.y)}">
          <div class="hs-main"><div class="hs-title">${esc(a.title || `Anomaly #${a.id}`)} at ${esc(a.x)},${esc(a.y)}</div><div class="hs-sub">${esc((a.clue || '').slice(0, 56))}</div></div>
          <span class="hs-tag">${a.active ? 'ACTIVE' : a.discovered ? 'seen' : 'unknown'}</span></button>`).join('')}`
      : '';

    put(el, `${anomHtml}${relayHtml}<h3>Busy hubs (day ${esc(snap.day)})</h3>${hubHtml}<h3>Top machines</h3>${machHtml}<h3>Active beings</h3>${beingHtml}`);
  }

  /** The parts that move with the clock. */
  tickTopBar(state) {
    const set = (id, value) => {
      const b = document.querySelector(`#${id} b`);
      if (b && b.textContent !== value) b.textContent = value;
    };
    set('st-clock', clock(state.hour));
    set('st-acts', state.actsTotal === null ? DASH : state.timed ? `${count(state.actsSoFar)} / ${count(state.actsTotal)}` : count(state.actsTotal));
    set('st-alt', state.altitudeLabel || DASH);
  }

  // --- the clock and its sliders ------------------------------------------------------

  renderTransport(state) {
    const el = document.getElementById('wl-transport');
    const kind = state.mode === 'live' ? 'demo' : 'replay';
    if (this._transportKind !== kind) {
      this._transportKind = kind;
      el._html = null;
      if (kind === 'replay') this._buildReplay(el);
    }
    if (kind === 'demo') this._demoTransport(el, state);
    else this._replayTransport(el, state);
  }

  _buildReplay(el) {
    el.innerHTML = `
      <button type="button" class="xbtn" id="tp-prev" title="Day before (,)" aria-label="Day before">◀</button>
      <button type="button" class="xbtn" id="tp-play" title="Play or pause (space)"></button>
      <button type="button" class="xbtn" id="tp-next" title="Next day (.)" aria-label="Next day">▶</button>
      <div class="tp-track"><div class="tp-lab"><b id="tp-day"></b><span id="tp-last"></span></div>
        <div class="tp-well"><svg id="tp-marks" preserveAspectRatio="none"></svg><input type="range" id="tp-days" min="0" step="1" aria-label="Day"></div></div>
      <div class="tp-track hours"><div class="tp-lab"><b id="tp-hour"></b><span id="tp-what"></span></div>
        <div class="tp-well"><svg id="tp-busy" preserveAspectRatio="none" viewBox="0 0 48 20"></svg><input type="range" id="tp-hours" min="0" max="24" step="0.05" aria-label="Hour of the day"></div></div>
      <span class="tp-note" id="tp-plain"></span>
      <span class="seg" role="group" aria-label="Speed">${SPEEDS.map((s) => `<button type="button" class="xbtn" data-spd="${s}" title="A day in ${24 / s} seconds">${s}×</button>`).join('')}</span>
      <button type="button" class="xbtn" id="tp-follow" title="Let the camera go to what happens (F)"></button>
      <button type="button" class="xbtn danger" id="tp-stop">Stop following</button>`;
    const on = (id, ev, f) => el.querySelector(id).addEventListener(ev, f);
    on('#tp-play', 'click', () => this.cb.onTogglePlay());
    on('#tp-prev', 'click', () => this.cb.onReplayStep(-1));
    on('#tp-next', 'click', () => this.cb.onReplayStep(1));
    on('#tp-days', 'input', (e) => this.cb.onReplaySeek(Number(e.target.value)));
    on('#tp-hours', 'input', (e) => this.cb.onHour(Number(e.target.value)));
    on('#tp-follow', 'click', () => this.cb.onFollow());
    on('#tp-stop', 'click', () => this.cb.onStopTail());
    el.querySelectorAll('[data-spd]').forEach((b) => b.addEventListener('click', () => this.cb.onSetSpeed(Number(b.dataset.spd))));
  }

  _replayTransport(el, state) {
    const n = Math.max(1, state.frames.length);
    const days = el.querySelector('#tp-days');
    if (days.max !== String(n - 1)) days.max = String(n - 1);
    if (days.value !== String(state.replayIdx)) days.value = String(state.replayIdx);
    days.setAttribute('aria-valuetext', `Day ${state.currentFrame?.day}`);
    text('tp-day', `Day ${state.currentFrame?.day ?? DASH}`);
    text('tp-last', state.lastDay ? `of ${state.lastDay}` : '');
    text('tp-play', state.replayPlaying ? '❚❚ Pause' : '▶ Play');
    el.querySelector('#tp-play').classList.toggle('active', state.replayPlaying);
    el.querySelectorAll('[data-spd]').forEach((b) => b.classList.toggle('active', Number(b.dataset.spd) === state.speed));
    const follow = el.querySelector('#tp-follow');
    follow.classList.toggle('active', state.follow);
    text('tp-follow', !state.follow ? 'Camera: yours' : state.selection?.type === 'agent' ? `Camera: ${state.selection.id}` : state.selection?.type === 'machine' ? `Camera: machine ${state.selection.id}` : 'Camera: events');
    el.querySelector('#tp-stop').hidden = state.mode !== 'tail';
    el.querySelector('.hours').hidden = !state.timed;
    text('tp-plain', state.timed ? '' : 'This day is shown as a whole');
    text('tp-what', state.guessed ? 'hours are guessed' : 'acts by the hour');
    const marks = state.frames.map((f, k) => {
      const dead = (f.incidents || []).filter((i) => i.kind === 'agent_died').length;
      return dead ? `<rect class="mark-died" x="${k + 0.3}" y="0" width="0.4" height="5"/>` : '';
    }).join('');
    const svg = el.querySelector('#tp-marks');
    svg.setAttribute('viewBox', `0 0 ${n} 20`);
    put(svg, marks);
    const busy = new Array(48).fill(0);
    for (const a of state.acts || []) busy[Math.min(47, Math.floor((a.hour || 0) * 2))] += a.n;
    const most = Math.max(1, ...busy.slice(0, 47)); // the night, with all machines at once, would dwarf the day
    put(el.querySelector('#tp-busy'), busy.map((b, k) => {
      const h = Math.min(20, (20 * b) / most).toFixed(1);
      return b ? `<rect x="${k + 0.1}" y="${(20 - h).toFixed(1)}" width="0.8" height="${h}"/>` : '';
    }).join(''));
    this.tickTransport(state);
  }

  tickTransport(state) {
    if (this._transportKind !== 'replay' || !state.timed) return;
    const s = document.getElementById('tp-hours');
    const h = Math.min(24, state.hour).toFixed(2);
    if (document.activeElement !== s || state.replayPlaying) s.value = h;
    s.setAttribute('aria-valuetext', clock(state.hour));
    text('tp-hour', clock(state.hour));
  }

  _demoTransport(el, state) {
    const snap = state.currentFrame;
    const gate = Boolean(snap?.pause_for_human);
    const waiting = Boolean(snap?.awaiting_human);
    const changed = put(el, `
      <button type="button" class="xbtn ${state.playing ? 'active' : ''}" id="tp-play">${state.playing ? '❚❚ Pause' : '▶ Play'}</button>
      <button type="button" class="xbtn" id="tp-step">One day more</button>
      <span class="seg" role="group" aria-label="Speed">${[1, 2, 4].map((s) => `<button type="button" class="xbtn ${state.speed === s ? 'active' : ''}" data-spd="${s}">${s}×</button>`).join('')}</span>
      <span class="tp-note"><b>${esc(snap?.label || DEMO_LINE)}.</b> <span class="opt-col">Recorded worlds are under Worlds.</span></span>
      <span class="gap"></span>
      <button type="button" class="xbtn ${gate ? 'active' : ''}" id="tp-gate" title="Stop every morning until you have given orders to the beings you command">Wait for my orders: ${gate ? 'yes' : 'no'}</button>
      ${gate ? `<button type="button" class="xbtn amber ${waiting ? 'pulse' : ''}" id="tp-end">End my turn ▶</button>` : ''}`);
    if (!changed) return;
    el.querySelector('#tp-play').addEventListener('click', () => this.cb.onTogglePlay());
    el.querySelector('#tp-step').addEventListener('click', () => this.cb.onStepDay());
    el.querySelector('#tp-gate').addEventListener('click', () => this.cb.onToggleTurnGate(!gate));
    el.querySelector('#tp-end')?.addEventListener('click', () => this.cb.onEndTurn());
    el.querySelectorAll('[data-spd]').forEach((b) => b.addEventListener('click', () => this.cb.onSetSpeed(Number(b.dataset.spd))));
  }

  // --- right rail ----------------------------------------------------------------------

  setRailTab(tab) {
    this.railTab = tab;
    document.querySelectorAll('[data-rail]').forEach((b) => b.classList.toggle('active', b.dataset.rail === tab));
    document.getElementById('wl-feed').hidden = tab !== 'feed';
    document.getElementById('wl-chips').hidden = tab !== 'feed';
    document.querySelector('.feed-now').hidden = tab !== 'feed';
    document.getElementById('wl-incidents').hidden = tab !== 'notable';
  }

  renderRightRail(state) {
    const layers = state.layers || {};
    for (const k of LAYER_KEYS) {
      const btn = document.querySelector(`[data-layer="${k}"]`);
      if (k !== 'spin' && !(k in layers)) btn.hidden = true;
      btn.classList.toggle('active', k === 'spin' ? Boolean(state.autoSpin) : Boolean(layers[k]));
    }
    const allChip = document.querySelector('[data-family="all"]');
    const allName = state.feedBusy ? 'All but work' : 'All';
    if (allChip.textContent !== allName) allChip.textContent = allName;
    const incs = state.currentFrame?.incidents || [];
    const tab = document.querySelector('[data-rail="notable"]');
    const all = Math.max(incs.length, state.currentFrame?.incidents_total || 0);
    const name = `Notable (${count(all)})`;
    if (tab.textContent !== name) tab.textContent = name;
    put(document.getElementById('wl-incidents'), incs.map((inc, k) => `
      <button type="button" class="inc-row sev-${esc(inc.severity)}" data-do="incident" data-k="${k}">
        <span class="inc-tag">${SEVERITY[inc.severity] || 'News'}, ${inc.day !== state.currentFrame.day ? 'since ' : ''}day ${esc(inc.day)}</span>
        <div class="inc-title">${esc(incidentTitle(inc))}</div>
        <div class="inc-sub">${esc(inc.sub)}</div>
      </button>`).join('') + (all > incs.length ? `<p class="empty">The ${count(incs.length)} most serious of ${count(all)}.</p>` : '') || '<p class="empty">Nothing of note on this day.</p>');
  }

  // --- the one in view --------------------------------------------------------------------

  renderCommandBridge(state, sprites) {
    const snap = state.currentFrame;
    const sel = state.selection || state.shown;
    const box = document.getElementById('wl-portrait-box');
    const info = document.getElementById('wl-unit-info');
    const agent = sel?.type === 'agent' ? (snap?.people || []).find((p) => p.name === sel.id) : null;
    const machine = sel?.type === 'machine' ? (snap?.machines || []).find((m) => Number(m.id) === Number(sel.id)) : null;
    const site = sel?.type === 'site'
      ? (snap?.terrain?.sites || []).find((s) => s.x === sel.x && s.y === sel.y) || { x: sel.x, y: sel.y, bare: true }
      : null;
    const tag = (words, color) => `<div class="crt-scan"></div><div class="crt-tag" style="color:${color}">${esc(words)}</div>`;

    if (agent) {
      const color = modelColor(agent.model);
      put(box, `<img class="crt-img" src="${esc(sprites.getPortraitUrl(agent.model))}" alt="">${tag(agent.model, color)}`);
      const pct = Math.max(0, Math.min(100, ((agent.energy || 0) / 50) * 100));
      const pill = !agent.alive ? '<span class="st-pill dead">Dead</span>'
        : agent.possessed ? '<span class="st-pill human">Under your command</span>'
          : agent.awake ? '<span class="st-pill ok">Awake</span>' : '<span class="st-pill warn">Asleep</span>';
      const last = state.lastAct(agent.name);
      const w = last && actWords(last);
      const inv = Object.entries(agent.inv || {}).map(([k, v]) => `${num(v, 1)} ${esc(k)}`).join(', ');
      put(info, `
        <div class="unit-head"><span class="unit-name">${esc(agent.name)}</span><span class="unit-model">${esc(agent.model)}</span>${pill}</div>
        <div class="unit-line"><div class="ebar-wrap" title="The bar is full at 50 energy"><div class="ebar-fill ${pct < 28 ? 'low' : pct < 55 ? 'mid' : ''}" style="width:${pct.toFixed(0)}%"></div></div><span><b>${agent.alive ? num(agent.energy, 2) : DASH}</b> energy${!agent.alive ? '' : state.mode === 'live' || state.currentFrame.under_way ? '' : state.morning ? ' this morning' : ' at the day\'s end'}${state.mode === 'live' ? `, <b>${esc(agent.works ?? 0)}</b> pieces of work left` : ''}</span>${inv ? `<span class="unit-model">${inv}</span>` : ''}</div>
        ${last ? `<button type="button" class="unit-say" data-do="acti" data-i="${esc(last.i)}">${state.timed ? `<span class="dim">${clock(last.hour)}</span> ` : ''}${esc(`${w.rest}${w.quote ? `: “${w.quote}”` : ''}${w.secret ? ` (private) “${w.secret}”` : ''}`)}</button>`
    : `<div class="unit-help">${state.mode === 'live' ? 'Take command of them, or press a key of an order. Right click on the globe sends them there.' : agent.alive ? 'They have done nothing yet today.' : 'They died before this day. Their books and words remain.'}</div>`}`);
    } else if (machine) {
      const weak = (machine.strength || 0) < 0.4;
      const joint = (machine.custodians || []).length >= 2 ? `<span class="st-pill inst">Joint lock: ${esc(machine.custodians.join(', '))}</span>` : '';
      const scrolls = (machine.held_writings || []).length ? `<span class="unit-model">Vault scrolls: ${esc(machine.held_writings.map((id) => `writing ${id}`).join(', '))}</span>` : '';
      put(box, `<div class="crt-bldg-wrap"><img class="crt-bldg" src="/world_lab/assets/buildings/${esc(machine.kind || 'dig')}.png" alt=""></div>${tag(`machine ${machine.id}`, weak ? '#ff9c9c' : '#9ef3ff')}`);
      put(info, `
        <div class="unit-head"><span class="unit-name">Machine ${esc(machine.id)}</span><span class="unit-model">${machine.boss ? `listens to ${esc(machine.boss)}` : machine.maker ? `begun by ${esc(machine.maker)}` : ''}</span><span class="st-pill ${machine.locked ? 'warn' : 'ok'}">${machine.locked ? 'Locked' : 'Open'}</span>${joint}</div>
        <div class="unit-line">${machine.boss && !machine.deep_energy ? '' : `<span><b>${num(machine.deep_energy, 1)}</b> deep energy so far</span>`}<span><b>${num(machine.energy, 1)}</b> energy in store</span><span class="opt-col">strength <b>${num(machine.strength, 2)}</b></span>${scrolls}</div>
        <button type="button" class="unit-say" data-do="machine" data-id="${esc(machine.id)}">${esc(machine.orders ? `Orders: ${machine.orders}` : machine.about)}</button>`);
    } else if (site) {
      const store = (snap?.stores || snap?.terrain?.stores || []).find((st) => st.x === site.x && st.y === site.y);
      const relay = (snap?.relays || snap?.terrain?.relays || []).find((r) => r.x === site.x && r.y === site.y);
      const anom = (snap?.anomalies || []).find((a) => a.x === site.x && a.y === site.y);
      const stele = (snap?.steles || []).find((st) => st.x === site.x && st.y === site.y);
      const anomPic = {
        vitrified_ring: 'resources/anom_ring',
        pitch_dome: 'resources/anom_dome',
        grooved_monolith: 'resources/anom_monolith',
        luminescent_sink: 'resources/anom_sink',
      };
      const wLow = String(site.what || '').toLowerCase();
      const resPic = (site.deep || 0) > 20 ? 'resources/deep'
        : /energy/.test(wLow) ? 'resources/mineral'
          : /salt|quartz/.test(wLow) ? 'resources/salt'
            : /coal|sulfur/.test(wLow) ? 'resources/coal_vent'
              : /timber|fibre|fiber|herb|resin|wood/.test(wLow) ? 'resources/timber_scrub'
                : /clay|sand/.test(wLow) ? 'resources/clay_mesa'
                  : /ore|copper|stone|obsidian|iron/.test(wLow) ? 'resources/ore_rock'
                    : 'resources/mineral';
      const picPath = anom ? (anomPic[anom.archetype] || 'resources/anom_ring') : relay ? 'buildings/mind' : resPic;
      put(box, `<div class="crt-bldg-wrap"><img class="crt-bldg" src="/world_lab/assets/${picPath}.png" alt=""></div>${tag(anom ? `anomaly ${anom.id}` : relay ? `relay ${relay.id}` : stele ? `stele ${stele.id}` : `${site.x},${site.y}`, anom ? '#d7a8ff' : '#7ff2ff')}`);
      const here = (snap?.people || []).filter((p) => p.alive && p.x === site.x && p.y === site.y);
      const relayNeed = relay ? Object.entries(relay.need || {}).map(([k, v]) => `<b>${num(v, 1)}</b> ${esc(k)}`).join(', ') : '';
      const relayStore = relay ? Object.entries(relay.store || {}).filter(([, v]) => Number(v) > 0).map(([k, v]) => `${num(v, 1)} ${esc(k)}`).join(', ') : '';
      const anomStore = anom ? Object.entries(anom.store || {}).filter(([, v]) => Number(v) > 0).map(([k, v]) => `${num(v, 1)} ${esc(k)}`).join(', ') : '';
      const bGrid = snap?.terrain?.biomes || state.recording?.terrain?.biomes;
      const bName = bGrid?.cells?.length
        ? (bGrid.legend || [])[bGrid.cells[Math.min(bGrid.cells.length - 1, Math.max(0, Math.floor(site.y / bGrid.step)))]?.[Math.min(bGrid.cells[0].length - 1, Math.max(0, Math.floor(site.x / bGrid.step)))]] || ''
        : '';
      const biomeTag = bName ? ` · ${bName}` : '';
      put(info, `
        <div class="unit-head"><span class="unit-name">${anom ? `${esc(anom.title)} #${esc(anom.id)} (${esc(site.x)},${esc(site.y)})` : relay ? `Relay #${esc(relay.id)} (${esc(site.x)},${esc(site.y)})` : stele ? `Stele #${esc(stele.id)} (${esc(site.x)},${esc(site.y)})` : `Place ${esc(site.x)},${esc(site.y)}`}</span><span class="unit-model">${anom ? (anom.active ? `active through day ${anom.active_until}` : anom.discovered ? 'inspected · dormant' : 'unexplained landmark') : relay ? `pays ${num(relay.reward || 0, 1)} energy` : stele ? `${count(stele.signers || 1)} hands` : site.bare ? `bare ground${biomeTag}` : `${esc(site.what)}${biomeTag}`}</span></div>
        ${anom ? `<div class="unit-line"><span>${esc(anom.clue)}</span>${anomStore ? `<span class="unit-model">inside: ${anomStore}</span>` : ''}</div>` : ''}
        ${stele ? `<div class="unit-line"><span>${esc(stele.begins || '')}</span></div>` : ''}
        ${relay ? `<div class="unit-line"><span>Takes: ${relayNeed || 'none'}</span>${relayStore ? `<span class="unit-model">in store: ${relayStore}</span>` : ''}</div>` : ''}
        ${site.bare ? '' : `<div class="unit-line"><span>At the start <b>${num(site.left, 1)}</b> ${esc(site.what)} to dig, of at most ${num(site.most, 1)}</span>${site.deep ? `<span><b>${num(site.deep, 1)}</b> deep down</span>` : ''}</div>`}
        ${store ? `<div class="unit-line"><span>Deep store: <b>${num(store.left, 1)}</b> of ${num(store.most, 1)} left</span></div>` : ''}
        <div class="unit-line">${here.length ? `Here: ${here.slice(0, 12).map((p) => nameTag(p.name, p.model)).join(' ')}` : '<span class="unit-model">Nobody is here.</span>'}</div>`);
    } else {
      put(box, '<div class="crt-bldg-wrap"></div>');
      put(info, `
        <div class="unit-head"><span class="unit-name">Nobody chosen</span></div>
        <div class="unit-help">Click a figure on the globe, or a name anywhere, to see who it is and to read their books. Drag turns the globe, the wheel goes nearer.</div>`);
    }

    const card = document.getElementById('wl-cmd-card');
    const live = state.mode === 'live';
    card.className = live ? 'orders' : 'doors-card';
    if (live) {
      const can = Boolean(sel?.type === 'agent' && agent?.alive);
      const cmds = [
        ['possess', 'P', agent?.possessed ? 'Let go' : 'Command', agent?.possessed], ['move', 'M', 'Move', this.moveArmed], ['gather', 'G', 'Dig'],
        ['say', 'S', 'Say', this.inlineForm === 'say'], ['write', 'W', 'Write', this.inlineForm === 'write'], ['give', 'T', 'Give', this.inlineForm === 'give'],
        ['build', 'B', 'Build', this.inlineForm === 'build'], ['work', 'K', 'Use'], ['center', 'L', 'Look at'],
      ];
      put(card, cmds.map(([id, key, label, on]) => `<button type="button" class="xbtn cmd-btn ${on ? 'active' : ''}" data-do="order" data-cmd="${id}" ${can || (id === 'center' && sel) ? '' : 'disabled title="Choose a living being first"'}><span class="cmd-key">${key}</span> ${label}</button>`).join(''));
    } else if (agent) {
      const who = esc(agent.name);
      put(card, `<button type="button" class="xbtn" data-do="being" data-who="${who}">All about ${who}</button><button type="button" class="xbtn" data-do="books" data-who="${who}">Their books</button><button type="button" class="xbtn" data-do="talk" data-who="${who}">Conversations</button>`);
    } else if (machine) {
      put(card, `<button type="button" class="xbtn" data-do="machine" data-id="${esc(machine.id)}">All about it</button>${machine.boss ? `<button type="button" class="xbtn" data-do="being" data-who="${esc(machine.boss)}">Whom it listens to</button>` : machine.maker ? `<button type="button" class="xbtn" data-do="being" data-who="${esc(machine.maker)}">Who began it</button>` : ''}`);
    } else {
      put(card, '<button type="button" class="xbtn" data-do="nav" data-to="beings">List of beings</button><button type="button" class="xbtn" data-do="nav" data-to="books">Read the books</button><button type="button" class="xbtn" data-do="nav" data-to="search">Search all words</button>');
    }
  }

  // --- orders to a being of the demo ------------------------------------------------------

  renderInlineOrderBar(state) {
    const bar = document.getElementById('wl-order-bar');
    const snap = state.currentFrame;
    const agent = this.inlineForm && state.selection?.type === 'agent' ? (snap?.people || []).find((p) => p.name === state.selection.id) : null;
    bar.classList.toggle('open', Boolean(agent));
    if (!agent) {
      bar.innerHTML = '';
      return;
    }
    const near = (p) => Math.max(Math.abs(p.x - agent.x), Math.abs(p.y - agent.y));
    const others = (snap.people || []).filter((p) => p.alive && p.name !== agent.name).sort((a, b) => near(a) - near(b));
    const here = (snap.machines || []).find((m) => m.x === agent.x && m.y === agent.y);
    const option = (value, label) => `<option value="${esc(value)}">${esc(label)}</option>`;
    const forms = {
      say: ['says', `<select id="ob-to" class="wl-input sm" aria-label="To whom">${option('all', 'to all near')}${others.map((o) => option(o.name, `to ${o.name}`)).join('')}</select>
        <input id="ob-text" class="wl-input grow" placeholder="The message" maxlength="1200">`, 'Send'],
      write: ['writes', `<select id="ob-to" class="wl-input sm" aria-label="Page">${option('new', 'on a new shared page')}${(snap.writings || []).map((b) => option(`writing ${b.id}`, `on shared page ${b.id} (${b.total_lines} lines)`)).join('')}</select>
        <input id="ob-text" class="wl-input grow" placeholder="The line" maxlength="1200">`, 'Write'],
      give: ['gives', `<select id="ob-to" class="wl-input sm" aria-label="To whom">${others.map((o) => option(o.name, `${o.name}, at ${o.x},${o.y}`)).join('')}</select>
        <select id="ob-what" class="wl-input xs" aria-label="What">${['energy', ...Object.keys(agent.inv || {})].map((m) => option(m, m)).join('')}</select>
        <input id="ob-units" type="number" class="wl-input xs" value="3" min="0.5" max="100" step="0.5" aria-label="How much">`, 'Give'],
      build: ['builds', `<select id="ob-to" class="wl-input sm" aria-label="Which machine">${here ? option(here.name, `on machine ${here.id}`) : ''}${option('new', 'a new machine')}</select>
        <input id="ob-parts" class="wl-input sm" value="${esc(Object.entries(agent.inv || {}).filter(([, v]) => Number(v) >= 0.5).map(([k, v]) => `${k} ${Math.min(2, Number(v)).toFixed(1)}`).join(', '))}" placeholder="ore 2, copper 1" aria-label="Materials">
        <input id="ob-text" class="wl-input grow" placeholder="For a new machine: what it is" maxlength="600">`, 'Build'],
    };
    const [verb, fields, go] = forms[this.inlineForm];
    bar.innerHTML = `<span class="ob-title">${esc(agent.name)} ${verb}</span>${fields}<button type="button" class="xbtn active" id="ob-send">${go}</button><button type="button" class="xbtn" id="ob-cancel">Cancel</button>`;
    const val = (id) => bar.querySelector(id)?.value.trim() ?? '';
    const close = () => {
      this.inlineForm = null;
      this.renderInlineOrderBar(state);
    };
    const send = () => {
      const form = this.inlineForm;
      const said = val('#ob-text');
      if ((form === 'say' || form === 'write') && !said) return;
      const order = form === 'give' ? { do: 'give', to: val('#ob-to'), what: val('#ob-what'), units: Number(val('#ob-units')) || 1, text: '' }
        : form === 'build' ? { do: 'build', to: val('#ob-to'), what: val('#ob-parts'), units: 0, text: val('#ob-to') === 'new' ? said || 'deep well pump with iron pipe and copper lift' : '' }
          : { do: form, to: val('#ob-to'), what: '', units: 0, text: said };
      this.cb.onSubmitAction(agent.name, order);
      close();
    };
    bar.querySelector('#ob-send').addEventListener('click', send);
    bar.querySelector('#ob-cancel').addEventListener('click', close);
    bar.querySelector('#ob-text')?.addEventListener('keydown', (e) => { if (e.key === 'Enter') send(); });
    (bar.querySelector('#ob-text') || bar.querySelector('#ob-to')).focus();
  }

  // --- left drawer ---------------------------------------------------------------------------

  renderDrawer(state) {
    if (!this.activeDrawer) return;
    const el = document.getElementById('wl-drawer');
    const draw = {
      worlds: () => this._worlds(state),
      words: () => this._words(state),
      thing: () => this._thing(state),
      scorecard: () => this._scorecard(state),
      shocks: () => this._shocks(state),
    }[this.activeDrawer];
    const { title, tools = '', body, key = '' } = draw();
    if (!el.querySelector('.drw-body')) {
      el.innerHTML = `<div class="drw-head"><h2></h2><button type="button" class="xbtn" data-do="close-drawer" title="Close (Esc)" aria-label="Close">✕</button></div><div class="drw-tools"></div><div class="drw-body" tabindex="0"></div>`;
    }
    const h = el.querySelector('h2');
    if (h.textContent !== title) h.textContent = title;
    put(el.querySelector('.drw-tools'), tools);
    const b = el.querySelector('.drw-body');
    const top = b.scrollTop;
    if (put(b, body)) {
      b.scrollTop = this._drawerKey === key ? top : 0;
      this._drawerKey = key;
    }
  }

  _worlds(state) {
    const rows = [...(state.recordings || [])].sort((a, b) => (b.id === state.worldId) - (a.id === state.worldId));
    const row = (r) => {
      const running = r.running === true;
      const bits = [
        Number.isFinite(r.days) && plural(r.days, 'day'),
        Number.isFinite(r.beings) && plural(r.beings, 'being'),
        r.books === true ? 'books' : r.books === false ? 'no books' : false,
        r.pages === true ? 'shared pages' : r.pages === false ? 'no shared pages' : false,
        r.models === false && 'not played by models',
      ].filter(Boolean);
      const here = state.worldId === r.id;
      return `<div class="rec-row ${here ? 'here' : ''}"><div class="rec-info">
          <div class="rec-name">${esc(r.label || r.name || r.id)}</div>
          <div class="rec-meta">${running ? '<span class="run">running now</span>, ' : ''}${esc(bits.join(', '))}${here ? ', open now' : ''}</div>${r.about ? `<div class="rec-about">${esc(r.about)}.</div>` : ''}</div>
        ${running ? `<button type="button" class="xbtn amber" data-do="follow-run" data-id="${esc(r.id)}" title="Stay with its newest day">Follow</button>` : ''}
        <button type="button" class="xbtn ${here ? 'active' : ''}" data-do="world" data-id="${esc(r.id)}" title="From day 1">Watch</button></div>`;
    };
    return {
      title: 'Worlds',
      body: `
        <p class="explain">Worlds played by language models. Each one is watched from its first day.</p>
        ${rows.map(row).join('') || '<p class="empty">No recorded world was found under outputs/native/whole.</p>'}
        <h3>Follow a run by its file</h3>
        <div class="btn-row"><input id="m-tail-path" class="wl-input grow" placeholder="path to a game.json" aria-label="Path to a game.json"><button type="button" class="xbtn amber" data-do="follow-path" style="flex:0 0 auto">Follow</button></div>
        <h3>Demo</h3>
        <p class="explain"><b>${DEMO_LINE}.</b> In it you can command a being and change the world. Nothing in it is a result.</p>
        <div class="form-grid">
          <label>World<select id="m-kind" class="wl-input">${Object.entries(state.worldKinds || { bare_hands: 'Bare hands', free_words: 'Free words' }).map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join('')}</select></label>
          <label>Seed<input id="m-seed" type="number" class="wl-input" placeholder="as it is"></label>
          <label>Beings<select id="m-people" class="wl-input"><option>50</option><option>100</option><option>200</option></select></label>
          <label>Map<select id="m-size" class="wl-input"><option value="">Natural size</option><option value="20">20 by 20</option><option value="64">64 by 64</option><option value="200">200 by 200</option></select></label>
        </div>
        <div class="btn-row"><button type="button" class="xbtn" data-do="demo">Open the demo as it stands</button><button type="button" class="xbtn amber" data-do="new-demo">Start a new demo</button></div>`,
    };
  }

  /** The words, gifts and events of the day shown. */
  _words(state) {
    const w = state.dayWords || { items: [], total: 0 };
    const key = `${state.worldId}:${w.label}:${this.wordKind}`;
    if (this.wordsKey !== key) {
      this.wordsKey = key;
      this.wordsAll = false;
    }
    const family = (t) => (['say', 'wrote', 'give'].includes(t.kind) ? t.kind : 'event');
    const n = { all: w.items.length };
    for (const t of w.items) n[family(t)] = (n[family(t)] || 0) + 1;
    const fits = this.wordKind === 'all' ? w.items : w.items.filter((t) => family(t) === this.wordKind);
    const total = this.wordKind === 'all' ? Math.max(w.total || 0, fits.length) : fits.length;
    const shown = this.wordsAll ? fits : fits.slice(0, LIST_PART);
    const rest = total - shown.length;
    const note = rest > 0 ? `${count(shown.length)} of ${count(total)} shown` : plural(total, 'piece');
    return {
      title: `Words of day ${w.label ?? DASH}`,
      key,
      tools: `<div class="seg">${WORD_KINDS.map(([k, t]) => `<button type="button" class="xbtn ${this.wordKind === k ? 'active' : ''}" data-do="word-kind" data-kind="${k}">${t}${w.whole ? ` ${count(n[k] || 0)}` : ''}</button>`).join('')}</div>
        <div class="dim">${w.whole ? note : `${note}. Reading the rest…`}</div>`,
      body: shown.map((t) => this._piece(t)).join('') + (rest > 0 && w.whole ? `<button type="button" class="xbtn wide" data-do="all-words">Show the other ${count(rest)}</button>` : '')
        || `<p class="empty">${this.wordKind === 'all' ? 'Nobody said or wrote anything on this day.' : 'Nothing of this kind on this day.'}</p>`,
    };
  }

  _piece(t) {
    const hour = t.hour === undefined || t.hour === null ? '' : clock(t.hour);
    const time = `<span class="msg-day">${hour || `day ${esc(t.day)}`}</span>`;
    if (!['say', 'wrote', 'give'].includes(t.kind)) {
      const w = actWords(t);
      return `<div class="comm-row k-event" data-do="piece" data-i="${esc(t.i)}" style="--c:${modelColor(t.model)}"><div class="msg-head">${/^Machine/.test(w.who) || !t.model ? `<b>${esc(w.who)}</b>` : nameTag(t.by, t.model)}<span>${esc(w.rest)}</span>${time}</div>${w.quote ? foldable(w.quote, 260) : ''}</div>`;
    }
    const to = t.to?.length ? toLabel(t.to) : toLabel(t.label);
    const what = t.kind === 'give' ? `gives ${esc(to)} <b class="amount ${t.what === 'energy' ? 'en' : 'mat'}">${num(t.units, 2)} ${esc(t.what)}</b>`
      : t.kind === 'wrote' ? `on shared page ${esc(t.page ?? t.number)}` : `to ${esc(to)}`;
    const door = t.kind === 'wrote' ? 'Open the page' : t.to?.length === 1 ? 'Open their conversation' : `All that ${esc(t.by)} said`;
    return `<div class="comm-row k-${esc(t.kind)}" data-do="piece" data-i="${esc(t.i)}" style="--c:${modelColor(t.model)}">
      <div class="msg-head">${nameTag(t.by, t.model)}<span>${what}</span>${time}</div>
      ${t.text ? foldable(t.text + (t.cut ? ' …' : ''), 260) : ''}
      <button type="button" class="link" data-do="piece" data-i="${esc(t.i)}">${door}</button></div>`;
  }

  /** A being or a machine. */
  _thing(state) {
    const sel = state.selection;
    if (sel?.type === 'agent') return { title: 'Being', key: `being:${sel.id}`, body: state.beingHtml(sel.id) };
    const m = sel?.type === 'machine' ? (state.currentFrame?.machines || []).find((x) => Number(x.id) === Number(sel.id)) : null;
    if (m) return { title: 'Machine', key: `machine:${m.id}`, body: state.machineHtml(m) };
    if (sel?.type === 'machine') return { title: 'Machine', body: `<p class="empty">Machine ${esc(sel.id)} does not stand on this day.</p>` };
    return { title: 'Nobody chosen', body: '<p class="empty">Click a figure on the globe, or a name in any list.</p>' };
  }

  // --- scorecard -------------------------------------------------------------------------------

  _scorecard(state) {
    const sc = state.mode === 'live' ? state.liveScorecard : state.recording?.scorecard || state.longScorecard;
    const byModel = Object.entries(state.currentFrame?.metrics?.by_model || {});
    return {
      title: 'Scorecard',
      key: 'scorecard',
      tools: state.mode === 'live' ? `<button type="button" class="xbtn active" data-do="count-now">${state.loadingScorecard ? 'Counting…' : 'Count the demo now'}</button>` : '',
      body: `
        ${this._renderScorecardBlock(sc, state)}
        <h3>Models <small>${state.morning ? 'in the morning of' : 'at the end of'} day ${esc(state.currentFrame?.day ?? DASH)}</small></h3>
        <table class="nums models"><tr><th>Model</th><th>awake</th><th>alive</th><th>energy each</th></tr>${byModel.map(([model, st]) => `<tr><td><i style="--c:${getFactionSkin(model).color}"></i>${esc(model)}</td><td>${count(st.awake)}</td><td>${count(st.alive)} of ${count(st.seats)}</td><td>${num(st.mean_energy, 1)}</td></tr>`).join('')}</table>`,
    };
  }

  /** Shows what the scorecard holds. A key that is missing gives a dash, never a zero. */
  _renderScorecardBlock(sc, state) {
    if (!sc) return `<p class="empty">${state.mode === 'live' ? 'Nothing has been counted yet.' : state.loadingScorecard ? 'Counting. This is a long history and takes some seconds…' : 'This recording has no scorecard.'}</p>`;
    const used = new Set();
    const get = (path) => {
      used.add(path);
      return path.split('.').reduce((o, k) => (o === null || o === undefined ? undefined : o[k]), sc);
    };
    const row = (label, path, digits = 0) => `<tr><td>${label}</td><td>${num(get(path), digits)}</td></tr>`;
    const share = (label, path) => {
      const v = get(path);
      return `<tr><td>${label}</td><td>${Number.isFinite(v) ? `${num(100 * v, 1)}%` : DASH}</td></tr>`;
    };
    const table = (...rows) => `<table class="nums">${rows.join('')}</table>`;
    const bars = (data, digits, unit = () => '', keepOrder = false) => {
      const list = Object.entries(data || {}).filter(([, v]) => Number.isFinite(Number(v)));
      if (!keepOrder) list.sort((a, b) => b[1] - a[1]);
      if (!list.length) return `<p class="dim">${DASH} not counted in this scorecard</p>`;
      const sum = list.reduce((a, [, v]) => a + Number(v), 0);
      const most = Math.max(...list.map(([, v]) => Number(v)), 1e-9);
      return `<div class="bars sources">${list.map(([k, v]) => `<div class="bar-row"><span class="bar-name">${esc(k.replace(/_/g, ' '))}</span><span class="bar-track"><i style="width:${Math.max(0, (100 * v) / most).toFixed(1)}%"></i></span><span class="bar-n">${num(v, digits)}${unit(k)}${digits && sum > 0 ? ` (${num((100 * v) / sum, 1)}%)` : ''}</span></div>`).join('')}</div>`;
    };
    const sources = get('overview.energy_by_source');
    const first = (...paths) => paths.find((p) => get(p) !== undefined) || paths[0];
    const tested = get('continuity.eligible_10d_window');
    const reading = get('continuity.strict_rule.reading');
    const prices = Object.entries(get('firms.price_dispersion_by_matter') || {}).filter(([, v]) => v?.n_swaps).sort((x, y) => y[1].n_swaps - x[1].n_swaps);
    const days = get('overview.days_completed') ?? get('overview.days_in_log');
    const thinkScale = state.recording?.think_scale;
    const machineEnergy = get('overview.energy_in_machines_end');
    const windows = get('overview.matter_built_by_10d_window');
    const lastWinDays = get('overview.days_in_last_window');
    const partners = get('firms.partner_split_machines');
    const funded = get('firms.co_funded_machines');
    const utilities = get('firms.active_utility_machines');
    const screenNote = get('firms.screen_note');
    const modelAct = get('crews.by_model_activity');
    const kinds = get('lift.counts_by_category');
    const different = get('lift.distinct_by_category') || {};
    const leads = [...(get('credit.setoff_and_deposit_candidates') || []), ...(get('lift.candidates') || [])];
    const mLinks = (list) => (list?.length ? ` (${list.map((x) => `<button type="button" class="link" style="margin:0" data-do="machine" data-id="${esc(x.machine)}">#${esc(x.machine)}</button>`).join(', ')})` : '');
    const winMap = Array.isArray(windows) && windows.length
      ? Object.fromEntries(windows.map((v, idx) => {
        const start = idx * 10 + 1;
        const end = idx === windows.length - 1 && lastWinDays ? start + lastWinDays - 1 : start + 9;
        return [`days ${start}–${end}`, v];
      }))
      : null;
    const actRows = modelAct && typeof modelAct === 'object'
      ? Object.entries(modelAct).sort((a, b) => (b[1].builds || 0) - (a[1].builds || 0) || (b[1].orders || 0) - (a[1].orders || 0))
      : [];
    const body = `
      <p class="explain">Counted over the whole history${Number.isFinite(days) ? ` (${plural(days, 'day')})` : ''}, not for the day shown.${thinkScale && thinkScale !== 1 ? ` <b>Thinking cost arm: ${num(thinkScale, 2)}×.</b>` : ''}</p>
      <h3>Where the energy came from</h3>${bars(sources, 1)}
      <h3>The end</h3>${table(
    `<tr><td>Beings alive</td><td>${num(get('overview.living_end'), 0)} of ${num(get(first('overview.beings_ever', 'overview.beings_start')), 0)}</td></tr>`,
    row('Awake', 'overview.awake_end'), row('Deaths', 'overview.deaths'),
    row('Energy held by all', 'overview.energy_held_end', 1),
    machineEnergy === undefined ? '' : `<tr><td>Energy held in machines</td><td>${num(machineEnergy, 1)}</td></tr>`,
    share('Held by the richest tenth', 'overview.richest_tenth_energy_share_end'),
    share('Held by the ten richest', 'overview.top10_energy_share_end'), row('Inequality of energy (Gini, 0 to 1)', 'overview.energy_gini_end', 2),
  )}
      <h3>Machines</h3>${table(
    row('New machines begun', 'firms.new_machines_begun'), row('New machines that gave something', 'firms.new_machines_productive'),
    row('Machines built by several', 'firms.multi_builder_machines_count'), row('New machines whose lock was shared', first('firms.lock_shared_new_machines_count', 'firms.lock_shared_machines_count')),
    partners === undefined ? '' : `<tr><td>Partner split candidates</td><td>${count(partners.length)}${mLinks(partners)}</td></tr>`,
    funded === undefined ? '' : `<tr><td>Co-funded candidates</td><td>${count(funded.length)}${mLinks(funded)}</td></tr>`,
    utilities === undefined ? '' : `<tr><td>Active utility machines (grow/live/guard)</td><td>${count(utilities.length)}${mLinks(utilities)}</td></tr>`,
    row('New deep wells that gave energy', 'continuity.productive_new_deep_wells'), row('Of these, built by several', 'continuity.multi_builder_deep_wells'),
    row('Wells that lost a builder and could be watched for 10 more days', 'continuity.eligible_10d_window'),
    `<tr><td>Of these, wells that went on giving energy</td><td>${tested ? num(get('continuity.persisted_production_10d'), 0) : DASH}</td></tr>`,
  )}${screenNote ? `<p class="explain">${esc(screenNote)}</p>` : ''}${reading ? `<p class="explain">${esc(String(reading).replace(/^(.)/, (c) => c.toUpperCase()))}.</p>` : ''}${winMap ? `<p class="explain">Matter built into machines by 10-day window:</p>${bars(winMap, 1, () => '', true)}` : ''}
      <h3>Trade</h3>${table(
    row('Swaps', 'firms.total_swaps'), row('Of these, material for energy', 'firms.matter_for_energy_swaps'), row('Beings who swapped', 'firms.beings_who_swapped'),
    row('Pairs that traded again and again', 'firms.recurring_supplier_pairs_count'), row('Owners whose new machine gave something and who bought material', 'firms.enterprise_hubs_count'),
    row('Goods handed on by one who had none of their own', 'firms.goods_handed_on.times_without_a_source_of_their_own'),
  )}${prices.length ? `<table class="nums models"><tr><th>Energy for one unit</th><th>swaps</th><th>lowest</th><th>highest</th><th>middle</th></tr>${prices.map(([k, v]) => `<tr><td>${esc(k)}</td><td>${num(v.n_swaps, 0)}</td><td>${v.min > 0 && v.min < 0.005 ? 'under 0.01' : num(v.min, 2)}</td><td>${num(v.max, 2)}</td><td>${num(v.median, 2)}</td></tr>`).join('')}</table>` : ''}
      ${get('crews.orders_given') === undefined ? '' : `<h3>Machines under orders</h3>${table(
    row('Orders given', 'crews.orders_given'), row('Of these, for their own body', 'crews.orders_for_their_own_body'), row('Beings who gave orders', 'crews.beings_who_gave_orders'),
    row('Machines that got orders', 'crews.machines_that_got_orders'), row('Machines built by machines', 'crews.machines_built_by_machines'),
    row('Things done by machines under orders', 'crews.things_done_under_orders.by machines'), row('Things done by bodies of beings under orders', 'crews.things_done_under_orders.by the bodies of beings'),
  )}<p class="explain">What machines brought to those they listen to:</p>${bars(get('crews.handed_over_by_machines_to.whose_orders_they_follow'), 1)}${actRows.length ? `<p class="explain">Activity by model across completed days:</p><table class="nums models"><tr><th>Model</th><th>looks</th><th>orders</th><th>builds</th><th>refused</th></tr>${actRows.map(([model, st]) => `<tr><td><i style="--c:${getFactionSkin(model).color}"></i>${esc(model)}</td><td>${count(st.looks)}</td><td>${count(st.orders)}</td><td>${count(st.builds)}</td><td>${count(st.refused)}</td></tr>`).join('')}</table>` : ''}`}
      <h3>Mentions <small>leads to read, no proof</small></h3>
      <p class="explain">These count words that beings said or wrote. A person has to read them: they do not show that such a thing existed.</p>
      ${table(
    row('Mentions of set-off or deposit', 'credit.setoff_and_deposit_candidates_count'), row('Of these, different ones', 'credit.setoff_and_deposit_distinct'),
    row('Lines that speak of a debt on shared pages', 'credit.written_debt_lines'),
    row('Pairs of beings where one spoke of a debt', 'credit.debt_pairs_total'), row('Of these, material went one way and energy came back later', 'credit.pairs_with_matter_then_energy'),
    row('Gifts that the giver called the payment of a debt', 'credit.handovers_by_what_the_giver_called_them.payment_of_a_debt.handovers'),
    row('Gifts that the giver called a loan', 'credit.handovers_by_what_the_giver_called_them.loan.handovers'),
    row('Mentions of shares, claims, later delivery or go-betweens', 'lift.total_candidate_mentions'),
  )}${kinds ? bars(kinds, 0, (k) => (different[k] === undefined ? ' mentions' : ` (${num(different[k], 0)} different)`)) : ''}
      ${leads.length ? `<details class="leads"><summary>Read ${plural(leads.length, 'of these', 'of these')}</summary>${leads.map((l) => `<button type="button" class="lead" data-do="lead" data-i="${esc(l.event)}" data-who="${esc(l.by)}" data-kind="${esc(l.kind)}"><span class="dim">${esc(String(l.category ?? '').replace('setoff', 'set-off').replace(/_/g, ' '))}, day ${esc(l.day)}</span><b>${esc(l.by)}</b> “… ${esc(l.excerpt)} …”</button>`).join('')}</details>` : ''}`;
    used.add('schema_version').add('overview.name').add('overview.seed').add('panel_diagnostics');
    const more = [];
    const walk = (o, path, depth) => {
      for (const [k, v] of Object.entries(o || {})) {
        const p = path ? `${path}.${k}` : k;
        if (used.has(p)) continue;
        if (v === null || ['number', 'boolean'].includes(typeof v) || (typeof v === 'string' && v.length < 160)) {
          const shownValue = typeof v === 'number' ? (Number.isInteger(v) ? count(v) : num(v, 3)) : v === null ? DASH : typeof v === 'boolean' ? (v ? 'yes' : 'no') : esc(v);
          more.push(`<tr><td>${esc(p.replace(/_/g, ' ').replace(/\./g, ': '))}</td><td style="white-space:normal">${shownValue}</td></tr>`);
        } else if (typeof v === 'object' && !Array.isArray(v) && depth < 3) walk(v, p, depth + 1);
      }
    };
    walk(sc, '', 0);
    return `${body}${more.length ? `<details><summary>All other numbers in it (${count(more.length)})</summary><table class="nums">${more.join('')}</table></details>` : ''}`;
  }

  _shocks(state) {
    const snap = state.currentFrame;
    const stores = snap?.stores || snap?.terrain?.stores || [];
    if (state.mode !== 'live') return { title: 'Change the demo', body: '<p class="empty">A recorded world cannot be changed. Open the demo under Worlds.</p>' };
    const btn = (label, kind, params, cls = '') => `<button type="button" class="xbtn ${cls}" data-do="shock" data-kind="${kind}" data-params="${esc(JSON.stringify(params))}">${label}</button>`;
    return {
      title: 'Change the demo',
      key: 'shocks',
      body: `<p class="explain"><b>${esc(snap?.label || DEMO_LINE)}.</b></p>
        <h3>Digging by hand <small>now ${num(100 * (snap?.by_hand ?? 1), 0)}%</small></h3>
        <div class="btn-row">${btn('100%', 'set_by_hand', { by_hand: 1 })}${btn('60%', 'set_by_hand', { by_hand: 0.6 })}${btn('25%', 'set_by_hand', { by_hand: 0.25 }, 'danger')}</div>
        <h3>Deep stores <small>${plural(stores.length, 'store')}</small></h3>
        ${stores.map((st) => `<div class="btn-row"><span class="explain" style="flex:1">Store ${esc(st.id)}: ${num(st.pct, 0)}% left</span>${btn('Take 50%', 'store_shock', { store_id: st.id, delta_pct: -50 }, 'danger')}${btn('Add 50%', 'store_shock', { store_id: st.id, delta_pct: 50 })}</div>`).join('')}
        <h3>Energy for everybody</h3>
        <div class="btn-row">${btn('Give 10', 'energy_grant', { amount: 10, target: 'all' })}${btn('Take 6', 'energy_grant', { amount: -6, target: 'all' }, 'danger')}</div>
        <h3>Keep this demo</h3>
        <button type="button" class="xbtn" data-do="export">Save it under outputs/</button>
        <p class="explain">${esc(state.lastExportMsg || '')}</p>`,
    };
  }

  // The map of the beings from edge to edge, with the same ground as the globe. Its full width is the width of the
  // map; above and below it a little of the barren land is seen, as on the globe.
  renderMinimap(planet, snap, nowSec) {
    const ctx = this._minimapCtx;
    const canvas = this._minimapCanvas;
    if (!ctx || !canvas) return;
    const w = canvas.width;
    const h = canvas.height;
    const ground = planet.minimapAlbedo;
    if (ground && ground.complete && ground.naturalWidth > 0) {
      ctx.drawImage(ground, 0, 0, w, h);
      ctx.fillStyle = 'rgba(4, 10, 16, 0.22)';
    } else {
      ctx.fillStyle = '#15120f';
    }
    ctx.fillRect(0, 0, w, h);

    // the map's own corners on the globe, so that both always agree
    const size = Math.max(1, planet.worldSize || 200);
    const a = planet.gridToUV(-0.5, -0.5);
    const b = planet.gridToUV(size - 0.5, size - 0.5);
    const px = (u) => ((u - a.u) / (b.u - a.u)) * w;
    ctx.strokeStyle = 'rgba(150, 220, 235, 0.35)';
    ctx.lineWidth = 1;
    ctx.strokeRect(0.5, a.v * h, w - 1, (b.v - a.v) * h);

    if (snap) {
      // where everybody is at this hour, as on the globe
      const s = Math.max(1, w / 128);
      for (const m of planet.figures || []) {
        if (m.kind !== 'machine') continue;
        ctx.fillStyle = '#05080c';
        ctx.fillRect(px(m.u) - 2.3 * s, m.v * h - 2.3 * s, 4.6 * s, 4.6 * s);
        ctx.fillStyle = m.work > 0.1 ? '#ffe9a0' : '#8fe6f5';
        ctx.fillRect(px(m.u) - 1.5 * s, m.v * h - 1.5 * s, 3 * s, 3 * s);
      }
      for (const p of planet.figures || []) {
        if (p.kind !== 'agent') continue;
        ctx.fillStyle = p.data.possessed ? '#ffe066' : p.sleep > 0.5 ? '#ff9f43' : getFactionSkin(p.data.model).color;
        ctx.fillRect(px(p.u) - 1.1 * s, p.v * h - 1.1 * s, 2.2 * s, 2.2 * s);
      }
    }

    // what the camera sees
    const cx = px((((planet.camLon / (Math.PI * 2)) % 1) + 1) % 1);
    const cy = (0.5 - planet.camLat / Math.PI) * h;
    const boxH = Math.max(7, Math.min(0.62, planet.camAlt / 215) * h);
    const boxW = boxH * 1.2;
    ctx.strokeStyle = '#6eff9a';
    ctx.lineWidth = 1.3;
    ctx.strokeRect(cx - boxW * 0.5, cy - boxH * 0.5, boxW, boxH);
  }
}
