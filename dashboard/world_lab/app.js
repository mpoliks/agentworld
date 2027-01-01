// WORLD LAB · The controller: which world is open, the clock that plays its days hour by hour,
// the camera that goes to what happens, clicks and keys, and the link that keeps the moment.

import { sprites } from './sprites.js';
import { UnifiedPlanetEngine } from './sc2_planet.js';
import { DEMO_LINE, WorldLabHUD } from './hud.js';
import { WorldWords } from './reader_data.js';
import { Reader } from './reader.js';
import { BeingPanel } from './reader_being.js';
import { MachinePanel } from './reader_machine.js';
import { Feed, timeActs } from './reader_feed.js';
import { actWords, clock, esc, machineNumber, modelColor, num, sumUpCrews } from './reader_text.js';
import { sfx } from './sfx.js';

const FIRST_CHOICE = 'free-live-shared-1600'; // when the server names no default
const SECONDS_A_DAY = 24; // at 1x: one hour a second
const SECONDS_A_DAY_WHOLE = 5; // at 1x, for a day that comes without hours
const DAY_END = 24.6; // the evening is held for a moment before the next day begins
const SHOT = 5; // seconds the camera stays with one act

async function apiJson(url, opts = {}) {
  const res = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `The server answered ${res.status}`);
  return data;
}

const post = (url, body = {}) => apiJson(url, { method: 'POST', body: JSON.stringify(body) });

class WorldLabApp {
  constructor() {
    this.canvas = document.getElementById('wl-canvas');
    this.planet = new UnifiedPlanetEngine(document.getElementById('wl-sc2'), this.canvas);

    this.state = {
      mode: 'recorded', // 'recorded' | 'tail' (a run being followed) | 'live' (the demo)
      worldId: null,
      title: '',
      recordings: [],
      // the demo
      liveSnap: null,
      playing: false,
      liveScorecard: null,
      loadingScorecard: false,
      lastExportMsg: '',
      // a recording, or the run being followed
      recording: null,
      frames: [],
      replayIdx: 0,
      hour: 0,
      replayPlaying: false,
      waiting: false,
      costLedger: null,
      byModels: true,
      longScorecard: null,
      trouble: '', // what went wrong with the demo or the followed run
      // the day shown
      acts: [],
      timed: false,
      guessed: false,
      dayWords: null,
      // both
      speed: 1,
      follow: true,
      cinema: false,
      selection: null, // { type: 'agent'|'machine'|'site', id?, x?, y? }
      shown: null, // what the camera shows when nobody was chosen
    };

    this.words = new WorldWords();
    this.feed = new Feed(document.getElementById('wl-feed'), (name) => this._models.get(name));
    this._models = new Map();
    this._tracks = new Map();
    this.reader = new Reader({
      words: this.words,
      frame: () => this.currentFrame,
      day: () => this.currentFrame?.day ?? 1,
      onView: (view) => this._onReader(view),
    });
    this.machine = new MachinePanel({
      words: this.words,
      frame: () => this.currentFrame,
      frames: () => this.state.frames,
      day: () => this.currentFrame?.day ?? 1,
      mode: () => this.state.mode,
      model: (name) => this._models.get(name),
      where: (id) => this._where({ type: 'machine', id }),
      isPast: (i) => this._isPast(i),
      refresh: (id) => { if (this.state.selection?.type === 'machine' && Number(this.state.selection.id) === Number(id)) this.hud.renderDrawer(this.hudState); },
    });
    this.being = new BeingPanel({
      words: this.words,
      frame: () => this.currentFrame,
      day: () => this.currentFrame?.day ?? 1,
      mode: () => this.state.mode,
      track: (name) => this._track(name),
      where: (name) => this._where({ type: 'agent', id: name }),
      goneMachines: () => this._goneMachines(),
      portrait: (model) => sprites.getPortraitUrl(model),
      hasMaterials: () => this.state.mode === 'live' || (this._materials ??= this.state.frames.some((f) => (f.people || []).some((p) => Object.keys(p.inv || {}).length))),
      morning: () => this._morning,
      crew: (name) => this.state.acts.find((a) => a.kind === 'crew' && a.by === name)?.crew,
      isPast: (i) => this._isPast(i),
      refresh: (name) => { if (this.state.selection?.id === name) this.hud.renderDrawer(this.hudState); },
    });

    this.hud = new WorldLabHUD({
      onTogglePlay: () => this.togglePlay(),
      onStepDay: () => this.stepDay(),
      onSetSpeed: (spd) => this.setSpeed(spd),
      onToggleTurnGate: (on) => this.setTurnGate(on),
      onEndTurn: () => this.endTurn(),
      onReplayStep: (delta) => this.replayStep(delta),
      onReplaySeek: (idx) => this.goTo(idx, 0),
      onHour: (h) => this.setHour(h),
      onFollow: () => this.setFollow(!this.state.follow),
      onStopTail: () => this.stopTail(),
      onSubmitAction: (agent, action) => this.submitAgentAction(agent, action),
    });

    this._seen = new Set();
    this._recentShots = [];
    this._nextShot = 0;
    this._loading = true;
    this._turn = 0;
  }

  // --- the day that is shown ------------------------------------------------------------

  get currentFrame() {
    const s = this.state;
    if (s.mode === 'live') return s.liveSnap;
    const f = s.frames[s.replayIdx];
    if (!f) return null;
    const morning = this._morning;
    if (this._frameOf !== f || this._frameMorning !== morning) {
      this._frameOf = f;
      this._frameMorning = morning;
      this._frame = { ...f, ...(morning ? this._asInTheMorning(f, s.frames[s.replayIdx - 1]) : {}), mode: s.mode, seed: s.recording?.seed, terrain: s.recording?.terrain };
    }
    return this._frame;
  }

  /**
   * The frame for the globe, which works out the hours of a day by itself from its evening and its acts.
   * As long as the acts are not here it shows the evening before, which is how the day begins.
   */
  get _globeFrame() {
    const s = this.state;
    if (s.mode === 'live') return s.liveSnap;
    const f = s.frames[this._loading && !this.words.noActs ? Math.max(0, s.replayIdx - 1) : s.replayIdx];
    if (!f) return null;
    if (this._globeOf !== f) {
      this._globeOf = f;
      this._globe = { ...f, mode: s.mode, seed: s.recording?.seed, terrain: s.recording?.terrain };
    }
    return this._globe;
  }

  /** A frame tells how things stood when its day was over. Until the night, the evening before still holds. */
  get _morning() {
    const s = this.state;
    return s.mode !== 'live' && (s.timed || (this._loading && !this.words.noActs)) && s.hour < 24 && s.replayIdx > 0;
  }

  _asInTheMorning(f, before) {
    const was = new Map((before.people || []).map((p) => [p.name, p]));
    const now = (p, w) => (w ? { ...p, energy: w.energy, awake: w.awake, alive: w.alive, asleep_days: w.asleep_days, inv: w.inv } : p);
    const { machines_count: machines } = f.metrics || {};
    return { people: (f.people || []).map((p) => now(p, was.get(p.name))), metrics: { ...before.metrics, machines_count: machines } };
  }

  get hudState() {
    const s = this.state;
    return {
      ...s,
      currentFrame: this.currentFrame,
      lastDay: s.mode === 'live' ? null : s.frames[s.frames.length - 1]?.day,
      morning: this._morning,
      trouble: s.trouble || (s.mode === 'live' ? s.liveSnap?.error : '') || '',
      viewMode: this.planet.isGroundMode() ? 'ground' : 'orbit',
      altitudeLabel: this.planet.getAltitudeLabel(),
      autoSpin: this.planet.autoSpin,
      layers: this.planet.layers,
      sfxOn: sfx.enabled,
      actsSoFar: this.feed.count(s.hour),
      feedBusy: this.feed.busy,
      actsTotal: this._loading ? null : this.feed.total,
      lastAct: (name) => this._lastAct(name),
      beingHtml: (name) => this.being.html(name),
      machineHtml: (m) => this.machine.html(m),
    };
  }

  /** Whether something of the day shown has happened by the hour shown. */
  _isPast(i) {
    return !this.state.timed || (this.state.acts.find((a) => a.i === i)?.t ?? 0) <= this.state.hour;
  }

  /** The last thing a being did by now, words before the rest when both came together. */
  _lastAct(name) {
    let last = null;
    for (const a of this.state.acts) {
      if (this.state.timed && a.t > this.state.hour) break;
      if (a.by === name && a.kind !== 'crew') last = a;
    }
    return last;
  }

  /** How a being stood on every day of the recording. */
  _track(name) {
    if (this.state.mode === 'live') return null;
    if (!this._tracks.size) {
      for (const f of this.state.frames) {
        for (const p of f.people || []) {
          if (!this._tracks.has(p.name)) this._tracks.set(p.name, []);
          this._tracks.get(p.name).push({ day: f.day, energy: p.energy, awake: p.awake, alive: p.alive });
        }
      }
    }
    return this._tracks.get(name) || null;
  }

  /** Machines that stood on an earlier day and are not there on the day shown. */
  _goneMachines() {
    const gone = new Map();
    for (const f of this.state.mode === 'live' ? [] : this.state.frames.slice(0, this.state.replayIdx)) for (const m of f.machines || []) gone.set(m.id, { ...m, day: f.day });
    for (const m of this.currentFrame?.machines || []) gone.delete(m.id);
    return [...gone.values()];
  }

  // --- opening a world ----------------------------------------------------------------------

  async init() {
    sprites.loadAll(() => {});
    this._bindPage();
    this._bindCanvas();
    this._bindMinimap();
    this._bindKeys();
    this._connectSSE();
    this._startLoop();
    try {
      const res = await apiJson('/api/recordings');
      this.state.recordings = res.recordings || [];
      this.state.worldKinds = res.worlds;
      this._default = res.default || this.state.recordings.find((r) => r.id === FIRST_CHOICE)?.id || this.state.recordings[0]?.id || null;
    } catch (err) {
      this.toast(`The list of worlds could not be read: ${err.message}`, 'warn');
    }
    await this._openLink();
    window.addEventListener('hashchange', () => this._openLink());
  }

  /** Opens what the address asks for: #world=…&day=…&hour=…&being=…&view=… */
  async _openLink() {
    const q = new URLSearchParams(location.hash.slice(1));
    const world = q.get('world') || this._default;
    const at = { day: q.has('day') ? Number(q.get('day')) : undefined, hour: Number(q.get('hour')) || 0, being: q.get('being') || undefined };
    if (!world || world === 'demo') await this.openDemo();
    else if (q.get('follow')) await this.startTail(world.includes('/') ? { path: world } : { id: world });
    else if (this.state.mode === 'recorded' && this.state.worldId === world) {
      if (at.day !== undefined) this.goToDay(at.day, at.hour);
      if (at.being) this.showBeing(at.being);
    } else await this.openWorld(world, { ...at, play: at.day === undefined });
    const view = q.get('view');
    if (view && this.state.worldId === world) {
      const n = (k) => (q.has(k) ? Number(q.get(k)) : undefined);
      this.reader.open({ v: view, who: at.being, other: q.get('with') || undefined, page: n('page'), i: n('i'), q: q.get('q') || undefined });
    }
  }

  /** The address always names the moment that is shown, so that it can be sent to somebody. */
  _writeLink() {
    const s = this.state;
    const q = new URLSearchParams();
    if (s.mode === 'live') q.set('world', 'demo');
    else {
      if (!s.worldId) return;
      q.set('world', s.worldId);
      if (s.mode === 'tail') q.set('follow', '1');
      else q.set('day', String(this.currentFrame?.day ?? ''));
      if (s.mode === 'recorded' && s.timed && !s.replayPlaying && s.hour > 0.05) q.set('hour', s.hour.toFixed(1));
    }
    const v = this.reader.view;
    const being = v?.who || (s.selection?.type === 'agent' ? s.selection.id : '');
    if (being) q.set('being', being);
    if (v) {
      q.set('view', v.v);
      if (v.other) q.set('with', v.other);
      for (const k of ['page', 'i', 'q']) if (v[k] !== undefined) q.set(k, v[k]);
    }
    const hash = `#${q}`;
    if (hash !== location.hash) history.replaceState(null, '', hash);
  }

  _newWorld(mode, id) {
    const s = this.state;
    this.reader.reset();
    this.hud.closeDrawer();
    this.hud.markNav();
    document.body.classList.toggle('demo', mode === 'live');
    if (mode === 'live') s.speed = Math.min(4, s.speed);
    this._loading = mode !== 'live';
    this._lookLater = null;
    Object.assign(s, { mode, worldId: id, selection: null, shown: null, recording: null, frames: [], replayIdx: 0, hour: 0, replayPlaying: false, playing: false, waiting: false, costLedger: null, longScorecard: null, trouble: '', byModels: this.state.recordings.find((r) => r.id === id)?.models !== false, acts: [], timed: false, guessed: false, dayWords: null });
    this.words.open(mode === 'live' ? '' : mode === 'tail' ? 'tail' : id);
    this._tracks.clear();
    this._materials = undefined;
    this._seen.clear();
    this._frameOf = null;
    this._globeOf = null;
    this.planet.setDayActs(null);
    this.planet.follow(null);
    this.feed.setDay([], false);
    this._hideCaption();
  }

  async openWorld(id, { day, hour = 0, being, play = true } = {}) {
    const turn = ++this._turn;
    this.toast('Opening the world. A long one takes some seconds…', 'info', true);
    try {
      await post('/api/live/pause').catch(() => {});
      await post('/api/tail/stop').catch(() => {});
      const rec = await apiJson(`/api/recording?id=${encodeURIComponent(id)}`);
      if (turn !== this._turn) return;
      if (!rec.frames?.length) throw new Error('it has no days');
      this._newWorld('recorded', id);
      this.state.recording = rec;
      this.state.title = this.state.recordings.find((r) => r.id === id)?.label || rec.label || rec.name || id;
      const { frames } = rec;
      this.state.frames = frames;
      for (const f of frames) this._learnModels(f.people); // children come later
      this.goTo(day === undefined ? 0 : this._indexOf(day), hour);
      if (being) this.showBeing(being);
      this.state.replayPlaying = play;
      if (play && this.planet.camAlt > 90) this.planet.targetAlt = 78;
      this.refresh();
      this.toast(play ? `${this.state.title}: day ${this.currentFrame.day} of ${frames[frames.length - 1].day}` : `${this.state.title}, day ${this.currentFrame.day}. Space plays on.`, 'ok');
    } catch (err) {
      if (turn === this._turn) this.toast(`This world could not be opened: ${err.message}`, 'warn');
    }
  }

  _learnModels(people) {
    for (const p of people || []) this._models.set(p.name, p.model);
  }

  async openDemo(cfg = null) {
    const turn = ++this._turn;
    try {
      await post('/api/tail/stop').catch(() => {});
      const snap = cfg ? await post('/api/live/start', cfg) : await apiJson('/api/live/state');
      if (turn !== this._turn) return;
      this._newWorld('live', 'demo');
      this.state.title = snap.label || DEMO_LINE;
      this.state.liveScorecard = null;
      this._applyLive(snap);
      this._writeLink();
      this.toast(`${snap.label || DEMO_LINE}.`, 'warn');
    } catch (err) {
      this.toast(`The demo could not be opened: ${err.message}`, 'warn');
    }
  }

  async startTail(opts) {
    const turn = ++this._turn;
    try {
      await post('/api/live/pause').catch(() => {});
      this._newWorld('tail', opts.id || opts.path);
      this.state.title = this.state.recordings.find((r) => r.id === opts.id)?.label || opts.id || opts.path;
      this.refresh();
      const res = await post('/api/tail/start', opts);
      if (turn !== this._turn) return;
      this.state.costLedger = res.cost_ledger || null;
      this.toast(`Following it. Its newest day is ${res.day}.`, 'ok');
    } catch (err) {
      if (turn === this._turn) this.toast(`This run cannot be followed: ${err.message}`, 'warn');
    }
  }

  /** The run that is being followed has grown. */
  _onTail(payload) {
    if (this.state.mode !== 'tail') return;
    const s = this.state;
    const fresh = !s.frames.length;
    const atEnd = s.replayIdx >= s.frames.length - 1;
    const given = payload.frames?.length ? payload.frames : payload.latest_frame ? [...s.frames.filter((f) => f.day < payload.latest_frame.day), payload.latest_frame] : [];
    if (!given.length) return;
    this.words.forget();
    const day = this.currentFrame?.day;
    s.recording = payload;
    s.frames = given;
    s.trouble = '';
    s.costLedger = payload.cost_ledger || s.costLedger;
    this._tracks.clear();
    for (const f of given) this._learnModels(f.people); // children come later
    if (fresh) {
      this.goTo(given.length - 1, 0);
      s.replayPlaying = true;
    } else this.goTo(this._indexOf(day), s.hour);
    s.waiting = false;
    if (atEnd) sfx.comms();
    this.refresh();
  }

  async stopTail() {
    sfx.click();
    const id = this.state.worldId;
    const known = this.state.recordings.some((r) => r.id === id);
    await post('/api/tail/stop').catch(() => {});
    if (known) await this.openWorld(id, { day: this.currentFrame?.day, play: false });
    else await this.openWorld(this._default);
  }

  _connectSSE() {
    const es = new EventSource('/api/events');
    es.addEventListener('state', (ev) => {
      const snap = JSON.parse(ev.data);
      if (this.state.mode === 'live') this._applyLive(snap);
    });
    es.addEventListener('tail', (ev) => this._onTail(JSON.parse(ev.data)));
    const trouble = (mode) => (ev) => {
      if (this.state.mode !== mode) return;
      this.state.trouble = String(JSON.parse(ev.data).error || 'Something went wrong');
      if (mode === 'live') this.state.playing = false;
      this.toast(this.state.trouble, 'warn');
      this.refresh();
    };
    es.addEventListener('demo_error', trouble('live'));
    es.addEventListener('tail_error', trouble('tail'));
  }

  _applyLive(snap) {
    if (!snap?.terrain || this.state.mode !== 'live') return;
    const s = this.state;
    const newDay = s.liveSnap?.day !== snap.day;
    const first = s.liveSnap === null;
    s.liveSnap = snap;
    s.playing = Boolean(snap.playing);
    s.trouble = '';
    this._learnModels(snap.people);
    if (newDay || first) this.words.forget();
    this._ping(snap.incidents, first);
    this._liveActs(snap);
    this.refresh();
  }

  /** The demo is shown a day at a time: the list holds the acts of its last whole day. */
  async _liveActs(snap) {
    const day = Math.max(1, snap.day - 1);
    const got = await this.words.day(day);
    if (this.state.liveSnap !== snap || this.state.mode !== 'live') return;
    const acts = got?.acts.length ? this._inShort(got) : this._actsOfFrame(snap);
    this.state.acts = timeActs(acts);
    this.feed.setDay(this.state.acts, false);
    this.feed.show(Infinity);
    this._loadDayWords();
    if (this.hud.activeDrawer) this.hud.renderDrawer(this.hudState);
  }

  _ping(incidents, quiet = false) {
    let sound = '';
    for (const inc of incidents || []) {
      if (this._seen.has(inc.id)) continue;
      this._seen.add(inc.id);
      if (inc.severity === 'crit') sound = 'alert';
      else if (inc.severity === 'inst' && !sound) sound = 'institution';
    }
    if (sound && !quiet) sfx[sound]();
  }

  // --- moving through the days ------------------------------------------------------------------

  _indexOf(day) {
    const frames = this.state.frames;
    let at = 0;
    for (let k = 0; k < frames.length; k += 1) if (frames[k].day <= day) at = k;
    return at;
  }

  goToDay(day, hour = 0) {
    if (this.state.mode === 'live') {
      this.toast('The demo cannot go back to an earlier day.', 'warn');
      return;
    }
    this.goTo(this._indexOf(Number(day)), hour);
  }

  goTo(idx, hour = 0) {
    const s = this.state;
    if (!s.frames.length) return;
    s.replayIdx = Math.max(0, Math.min(s.frames.length - 1, idx));
    s.hour = hour;
    s.waiting = false;
    this._wholeDay = 0;
    this._nextShot = 0;
    s.shown = null;
    this._hideCaption();
    const day = this.currentFrame.day;
    const had = this.words.peek(`day:${day}`);
    if (had) this._setActs(day, had);
    else {
      // The clock stands still until the acts of the day are here.
      this._loading = true;
      this.words.day(day).then((got) => { if (this.currentFrame?.day === day) this._setActs(day, got); });
    }
    for (let k = 1; k <= (s.speed >= 4 ? 3 : 1); k += 1) {
      const next = s.frames[s.replayIdx + k];
      if (next) this.words.day(next.day);
    }
    this._ping(this.currentFrame.incidents, hour > 0);
    this.reader.onDay();
    this._loadDayWords();
    this.refresh();
  }

  _setActs(day, got) {
    const s = this.state;
    this._loading = false;
    s.timed = Boolean(got);
    s.guessed = got?.hours === 'guessed';
    this.planet.setDayActs(got?.start ? got : null, s.frames[s.replayIdx - 1] || null);
    s.acts = got ? timeActs(this._inShort(got), this._nightOnTheGlobe(got.acts)) : timeActs(this._actsOfFrame(this.currentFrame));
    this.feed.setDay(s.acts, s.timed);
    this.feed.show(s.hour);
    this._dayLast = s.acts.length ? s.acts[s.acts.length - 1].t : 0;
    this._dayEnd = DAY_END;
    s.hour = Math.min(s.hour, this._dayEnd);
    this.refresh();
  }

  /** The acts of a day for the list. What machines did by order is one line for each being they listen to. */
  _inShort(got) {
    if (!got.acts.some((a) => a.by_orders)) return got.acts;
    const frames = [this.state.frames[this.state.replayIdx - 1], this.currentFrame];
    const bosses = new Map();
    for (const f of frames) for (const m of f?.machines || []) bosses.set(Number(m.id), m.boss || '');
    for (const a of got.acts) if (a.kind === 'orders') for (const n of a.to || []) if (machineNumber(n) !== null && !bosses.has(machineNumber(n))) bosses.set(machineNumber(n), a.by);
    const size = new Map();
    for (const m of this.currentFrame?.machines || []) size.set(m.boss || '', (size.get(m.boss || '') || 0) + 1);
    return sumUpCrews(got.acts, Object.assign((n) => bosses.get(n), { size: (boss) => size.get(boss) }), got.trouble || {});
  }

  /** At what hour the globe shows each act of the night, so that the list says it in the same moment. */
  _nightOnTheGlobe(acts) {
    this.planet.syncSnapshot(this._globeFrame); // makes the plan of the day now and not with the next picture
    const { plan } = this.planet;
    if (!plan || plan.still) return undefined;
    const at = new Map();
    const done = new Map();
    for (const a of [...acts].sort((x, y) => x.hour - y.hour || x.i - y.i)) {
      const mover = plan.find(a.by);
      const list = ['asleep', 'woke', 'died'].includes(a.kind) ? mover?.turns : ['gather', 'ran', 'smelt', 'burn'].includes(a.kind) ? mover?.nights : null;
      if (!list) continue;
      const k = done.get(a.by) || 0;
      done.set(a.by, k + 1);
      if (a.hour >= 24 && list[k]) at.set(a.i, list[k].t0);
    }
    return { dusk: plan.dusk, at };
  }

  /** For a server that does not play days by the hour: what the day's frame holds, without hours. */
  _actsOfFrame(f) {
    const at = new Map((f.people || []).map((p) => [p.name, [p.x, p.y]]));
    const acts = [];
    for (const c of [...(f.comms || [])].reverse()) {
      const a = { i: c.i ?? -1, hour: 0, kind: c.kind, by: c.by, at: at.get(c.by), to: [], label: c.to, text: c.text, cut: c.cut };
      if (c.kind === 'say') a.to = String(c.to ?? '').split(', ').filter((n) => at.has(n));
      else if (c.kind === 'wrote') a.number = c.number;
      else if (c.kind === 'build' || c.kind === 'put down' || c.kind === 'force') a.plain = c.text;
      acts.push(a);
    }
    for (const r of f.arcs || []) {
      if (r.kind === 'give') acts.push({ i: r.i ?? -1, hour: 0, kind: 'give', by: r.from, at: [r.x1, r.y1], to: [r.to], label: r.to, what: r.what, units: r.units, text: r.text });
    }
    return acts;
  }

  /** The words, gifts and events of the day shown, whole, for the left drawer. */
  async _loadDayWords() {
    const f = this.currentFrame;
    if (!f) return;
    const s = this.state;
    const day = s.mode === 'live' ? Math.max(1, f.day - 1) : f.day;
    const model = (by) => this._models.get(by);
    // What the frame has is there at once; the archive adds the gifts and everything that was cut.
    const early = this._actsOfFrame(f).filter((a) => a.kind !== 'give').map((a) => ({ ...a, hour: null, day: f.day, model: model(a.by), page: a.number }));
    s.dayWords = { label: day, items: early, total: f.comms_total ?? early.length, whole: false };
    if (this.hud.activeDrawer !== 'words') return;
    const mine = s.dayWords;
    try {
      const [talk, acts] = await Promise.all([this.words.talk({ day }), this.words.day(day)]);
      if (s.dayWords !== mine) return;
      const hours = new Map((acts?.acts || []).map((a) => [a.i, a.hour]));
      const events = acts?.acts.length ? acts.acts.map((a) => ({ ...a, day, model: model(a.by) })) : early;
      const items = [
        ...talk.map((t) => ({ ...t, hour: hours.get(t.i) })),
        ...events.filter((a) => ['program', 'removed', 'put down', 'asleep', 'woke', 'died', 'born', 'orders', 'force', 'broken'].includes(a.kind) || (!acts?.acts.length && a.kind === 'build')),
      ].sort((a, b) => (a.hour ?? 0) - (b.hour ?? 0) || a.i - b.i);
      s.dayWords = { label: day, items, total: items.length, whole: true };
    } catch (err) {
      s.dayWords = { ...mine, whole: true };
      this.toast(`The words of this day could not be read whole: ${err.message}`, 'warn');
    }
    this.hud.renderDrawer(this.hudState);
  }

  replayStep(delta) {
    sfx.click();
    this.goTo(this.state.replayIdx + delta, 0);
  }

  setHour(h) {
    const s = this.state;
    s.hour = Math.max(0, Math.min(h >= 24 ? this._dayEnd ?? 24 : h, this._dayEnd ?? 24));
    this._nextShot = 0;
    this._showHour();
    this.hud.renderCommandBridge(this.hudState, sprites);
    if (this.hud.activeDrawer === 'thing') this.hud.renderDrawer(this.hudState);
    if (!s.replayPlaying) this._writeLinkSoon();
  }

  _writeLinkSoon() {
    clearTimeout(this._linkTimer);
    this._linkTimer = setTimeout(() => this._writeLink(), 250);
  }

  _showHour() {
    if (this.state.timed) this.feed.show(this.state.hour);
    if (this._shownMorning !== this._morning) {
      this._shownMorning = this._morning;
      this.refresh();
      if (this.reader.view?.v === 'beings') this.reader.onDay();
    }
    const hs = this.hudState;
    this.hud.tickTopBar(hs);
    this.hud.tickTransport(hs);
  }

  /** One step of the clock. dt is real time in seconds, however slowly the globe is drawn. */
  _tickClock(dt) {
    const s = this.state;
    if (!s.replayPlaying || s.mode === 'live' || this._loading || !s.frames.length) return;
    const isLast = s.replayIdx >= s.frames.length - 1;
    if (!s.timed) {
      this._wholeDay += (dt * s.speed) / SECONDS_A_DAY_WHOLE;
      if (this._wholeDay < 1) return;
    } else {
      const end = s.mode === 'tail' && this.currentFrame.under_way ? Math.min(this._dayEnd, this._dayLast + 0.05) : this._dayEnd;
      s.hour = Math.min(end, s.hour + (dt * s.speed * 24) / SECONDS_A_DAY);
      this._showHour();
      if (s.hour < end) return;
      // However slowly the globe is drawn, it has to show midnight before the next day: nobody may jump.
      if (!isLast && !this.reader.isOpen && this._midnightOf !== this.currentFrame.day) return;
    }
    if (!isLast) this.goTo(s.replayIdx + 1, 0);
    else if (s.mode === 'tail') {
      if (!s.waiting) {
        s.waiting = true;
        this.hud.renderTopBar(this.hudState);
      }
    } else {
      s.replayPlaying = false;
      this.toast('This is the end of the recording. Play starts again from day 1.');
      this.refresh();
      this._writeLink();
    }
  }

  // --- the camera ----------------------------------------------------------------------------------

  _worth(a) {
    const base = { died: 100, force: 96, born: 90, program: 62, removed: 45, asleep: 44, broken: 42, woke: 34, orders: 12, rewrite: 30, build: 30, give: 30, open: 18, wrote: 20, say: 16, take: 14, lock: 14, smelt: 12, burn: 12, book: 8 }[a.kind] ?? 2;
    const names = a.to || [];
    let v = base + Math.min(14, (a.text || '').length / 50);
    if (a.kind === 'give') v += names.some((n) => machineNumber(n) === null) ? Math.min(20, a.units || 0) : -14;
    if (machineNumber(a.by) !== null && a.kind === 'gather') v = 12 + Math.min(12, a.units || 0);
    for (const r of this._recentShots) {
      if (r.by === a.by) v -= 16;
      if (r.kind === a.kind) v -= 7;
    }
    return v;
  }

  /** Every few seconds the camera goes to the act most worth seeing among those that come next. */
  _direct(nowSec) {
    const s = this.state;
    // The camera leaves for an act a little before its hour; what is said there is shown at its hour.
    if (this._coming && (!s.timed || s.hour >= this._coming.t)) {
      this._caption(this._coming);
      this._coming = null;
    }
    if (!s.follow || !s.replayPlaying || this._loading || this.reader.isOpen || nowSec < this._nextShot || !s.acts.length) return;
    const only = s.selection?.type === 'agent' ? s.selection.id : s.selection?.type === 'machine' ? `program ${s.selection.id}` : null;
    let pool;
    if (s.timed) {
      const ahead = s.hour + s.speed;
      pool = s.acts.filter((a) => a.t > s.hour - 0.2 && a.t <= ahead);
    } else {
      if (this._wholeDay > 0.1 && this._shotDay === s.replayIdx) return;
      this._shotDay = s.replayIdx;
      pool = s.acts;
    }
    if (only) pool = pool.filter((a) => a.by === only || (a.to || []).includes(only));
    let best = null;
    let most = -Infinity;
    for (const a of pool) {
      if (!Array.isArray(a.at)) continue;
      const v = this._worth(a);
      if (v > most) {
        most = v;
        best = a;
      }
    }
    if (only) this.planet.follow(only); // also while they only walk
    if (!best) return;
    this._nextShot = nowSec + SHOT;
    this._recentShots = [best, ...this._recentShots].slice(0, 4);
    if (!only && !this.planet.follow(best.by)) this.planet.slewTo(best.at[0], best.at[1]);
    const m = machineNumber(best.by);
    s.shown = m === null ? { type: 'agent', id: best.by } : { type: 'machine', id: m };
    this._hideCaption(); // it spoke of the one the camera leaves
    this._coming = best;
    this.hud.renderCommandBridge(this.hudState, sprites);
  }

  _caption(a) {
    const el = document.getElementById('wl-caption');
    const w = actWords(a);
    const model = this._models.get(a.by);
    const quote = w.secret || w.quote;
    el.className = `show f-${a.family} k-${String(a.kind).replace(/\W/g, '-')}`;
    el.dataset.i = a.i;
    this._captionAct = a;
    el.innerHTML = `${model ? `<img src="${esc(sprites.getPortraitUrl(model))}" alt="">` : ''}<span><span class="cap-line">${this.state.timed ? `<span class="dim">${clock(a.hour)}</span> ` : ''}<b style="color:${modelColor(model)}">${esc(w.who)}</b> ${esc(w.rest)}</span>${quote ? `<span class="cap-quote">“${esc(quote.replace(/\s+/g, ' ').trim())}”</span>` : ''}</span>`;
    clearTimeout(this._captionTimer);
    this._captionTimer = setTimeout(() => { if (this.state.replayPlaying) el.classList.remove('show'); }, 7000);
  }

  _hideCaption() {
    this._coming = null;
    document.getElementById('wl-caption').classList.remove('show');
  }

  setFollow(on) {
    if (this.state.follow === on) return;
    this.state.follow = on;
    this._nextShot = 0;
    if (!on) {
      this.planet.follow(null);
      this.state.shown = null;
      this._hideCaption();
    }
    this.hud.renderTransport(this.hudState);
    this.hud.renderCommandBridge(this.hudState, sprites);
  }

  _userMovedCamera() {
    if (this.state.mode === 'live' || !this.state.follow) return;
    this.setFollow(false);
    if (!this._toldCamera) this.toast('The camera is yours now. F lets it follow the events again.');
    this._toldCamera = true;
  }

  // --- choosing and opening ---------------------------------------------------------------------------

  refresh() {
    const hs = this.hudState;
    this.hud.renderTopBar(hs);
    this.hud.renderHotspots(hs);
    this.hud.renderTransport(hs);
    this.hud.renderRightRail(hs);
    this.hud.renderCommandBridge(hs, sprites);
    this.hud.renderDrawer(hs);
    this._writeLink();
  }

  toast(msg, tone = 'info', stays = false) {
    const el = document.getElementById('wl-toast');
    el.textContent = msg;
    el.className = `wl-toast show tone-${tone}`;
    clearTimeout(this._toastTimer);
    if (!stays) this._toastTimer = setTimeout(() => el.classList.remove('show'), 4000);
  }

  select(sel, look = false) {
    this.state.selection = sel;
    if (!sel && this.hud.activeDrawer === 'thing') this.hud.closeDrawer();
    this.hud.moveArmed = false;
    this.hud.inlineForm = null;
    this.hud.renderInlineOrderBar(this.hudState);
    this._nextShot = 0;
    sfx.select();
    if (look) this._lookAt(sel);
    this.refresh();
  }

  /** Chooses a being and opens what there is to know about them. */
  showBeing(name, look = true) {
    if (!(this.currentFrame?.people || []).some((p) => p.name === name)) {
      this.toast(`There is no being called ${name} in this world.`, 'warn');
      return;
    }
    this.reader.close();
    this.hud.openDrawer('thing');
    this.select({ type: 'agent', id: name }, look);
    this.hud.markNav('thing');
  }

  showMachine(id, look = true) {
    this.reader.close();
    this.hud.openDrawer('thing');
    this.select({ type: 'machine', id: Number(id) }, look);
    this.hud.markNav('thing');
  }

  _where(sel) {
    const f = this.currentFrame;
    if (!sel || !f) return null;
    if (sel.type === 'site') return sel;
    // In a world by the hour the ways tell it, for beings and machines.
    if (this.state.timed && this.words.peek(`day:${f.day}`)?.ways) {
      const m = this.planet.plan?.find(sel.type === 'machine' ? `program ${sel.id}` : sel.id);
      if (m?.placed && this.planet.plan.still === false) {
        const [x, y] = m.squareAt(Math.min(24, this.state.hour));
        if (sel.type === 'machine' || (f.people || []).find((p) => p.name === sel.id)?.alive) return { x, y };
      }
    }
    if (sel.type === 'machine') return (f.machines || []).find((m) => Number(m.id) === Number(sel.id));
    const p = (f.people || []).find((x) => x.name === sel.id);
    if (!p?.alive) return null;
    // By the hour shown they may have walked on.
    let at = null;
    for (const a of this.state.timed ? this.state.acts : []) {
      if (a.t > this.state.hour) break;
      if (a.by === sel.id && Array.isArray(a.at) && a.kind !== 'move') at = a.at;
    }
    const start = this.words.peek(`day:${f.day}`)?.start?.[sel.id];
    const here = at || (this.state.timed && start) || [p.x, p.y];
    return { x: here[0], y: here[1] };
  }

  _lookAt(sel, alt = null) {
    if (this._loading) {
      this._lookLater = [sel, alt]; // the globe does not know this world or this day yet
      return;
    }
    if (sel && sel.type !== 'site' && this.planet.focusOn(sel.type === 'machine' ? `program ${sel.id}` : sel.id, alt)) return;
    const at = this._where(sel);
    if (at && alt !== null) this.planet.diveTo(at.x, at.y, alt);
    else if (at) this.planet.slewTo(at.x, at.y);
    else if (sel?.type === 'agent') this.toast(`${sel.id} is dead on this day.`, 'warn');
  }

  /** Opens the whole text behind an act, and chooses the being who did it. */
  openAct(a) {
    if (!a) return;
    const name = a.by;
    const isBeing = this._models.has(name);
    if (a.kind === 'crew' && !isBeing) {
      this.toast('Nobody gave these machines orders. They work where they stand. A click on one opens it.');
      return;
    }
    if (a.kind === 'crew') {
      this.showBeing(name);
      document.getElementById('crew')?.scrollIntoView({ block: 'start' });
      return;
    }
    if (isBeing) this.select({ type: 'agent', id: name }, true);
    const others = (a.to || []).filter((n) => n !== name);
    if (a.kind === 'say' || a.kind === 'give') {
      this.reader.open({ v: 'talk', who: name, other: others.length === 1 ? others[0] : undefined, i: a.i, day: a.day });
    } else if (a.kind === 'wrote') this.reader.open({ v: 'pages', page: a.page ?? a.number, i: a.i });
    else if (a.kind === 'book' || a.kind === 'added to book') this.reader.open({ v: 'books', who: name, i: a.i });
    else {
      const m = machineNumber(name) ?? machineNumber(others[0]) ?? (a.number || null);
      if (m !== null && !['ran'].includes(a.kind) && !isBeing) this.showMachine(m);
      else if (m !== null && a.kind !== 'move' && a.kind !== 'gather') this.showMachine(m);
      else if (isBeing) this.showBeing(name);
    }
  }

  openIncident(inc) {
    if (!inc) return;
    const act = ['board_post', 'setoff_mention'].includes(inc.kind) ? this.state.acts.find((a) => a.i === inc.i) : null;
    if (act) this.openAct(act);
    else if (inc.target_type === 'agent') this.showBeing(String(inc.target_id));
    else if (inc.target_type === 'machine') this.showMachine(inc.target_id);
    else {
      const f = this.currentFrame;
      const st = (f.stores || f.terrain?.stores || []).find((x) => Number(x.id) === Number(inc.target_id));
      if (st) this.select({ type: 'site', x: st.x, y: st.y }, true);
    }
  }

  /** Opens the text that the scorecard points to, by its place in the history. */
  async openLead({ i, who, kind }) {
    if (kind === 'book' || kind === 'added to book') {
      this.reader.open({ v: 'books', who, i });
      return;
    }
    try {
      const t = (await this.words.talk({ agent: who })).find((x) => x.i === i);
      if (t) this.openAct(t);
      else this.toast('This text is not in the archive.', 'warn');
    } catch (err) {
      this.toast(`The text could not be read: ${err.message}`, 'warn');
    }
  }

  /** The scorecard of a long history takes the server some seconds, so it is asked for only when somebody looks. */
  async _longScorecard() {
    const s = this.state;
    if (s.mode === 'live' || s.recording?.scorecard || s.longScorecard || s.loadingScorecard) return;
    const id = s.mode === 'tail' ? 'tail' : s.worldId;
    s.loadingScorecard = true;
    try {
      const sc = await apiJson(`/api/scorecard?id=${encodeURIComponent(id)}`);
      if (id === (s.mode === 'tail' ? 'tail' : s.worldId)) s.longScorecard = sc;
    } catch (err) {
      this.toast(`The scorecard could not be counted: ${err.message}`, 'warn');
    }
    s.loadingScorecard = false;
    this.refresh();
  }

  /** While somebody reads, the replay waits, unless they let it run. */
  _onReader(view) {
    const s = this.state;
    if (view && !this._reading) {
      this._resume = s.replayPlaying;
      if (s.replayPlaying) {
        s.replayPlaying = false;
        this.toast('The replay waits while you read. Space lets it run.');
      }
    } else if (!view && this._reading) {
      if (this._resume && s.mode !== 'live') s.replayPlaying = true;
      this._resume = false;
    }
    this._reading = Boolean(view);
    this.hud.markNav(view?.v);
    this.hud.renderTransport(this.hudState);
    this._writeLink();
  }

  nav(to) {
    sfx.click();
    if (this.state.cinema) this.setCinema(false);
    const who = this.state.selection?.type === 'agent' ? this.state.selection.id : undefined;
    if (['worlds', 'words', 'scorecard', 'shocks'].includes(to)) {
      this.reader.close();
      this.hud.setDrawer(to);
      if (to === 'words' && this.hud.activeDrawer) this._loadDayWords();
      if (to === 'scorecard' && this.hud.activeDrawer) this._longScorecard();
      this.refresh();
      this.hud.markNav();
    } else if (this.reader.view?.v === to) this.reader.close();
    else if (to === 'books') this.reader.open({ v: 'books', who: who || this.currentFrame?.people?.[0]?.name });
    else if (to === 'talk') this.reader.open({ v: 'talk', who });
    else this.reader.open({ v: to });
  }

  // --- clicks on the page ---------------------------------------------------------------------------------

  setCinema(on) {
    const next = Boolean(on);
    if (this.state.cinema === next) return;
    this.state.cinema = next;
    document.body.classList.toggle('cinema', next);
    if (next) {
      this.reader.close();
      this.hud.closeDrawer();
      this.hud.markNav();
    }
    this.refresh();
  }

  _bindPage() {
    const acts = {
      nav: (d) => this.nav(d.to),
      being: (d) => this.showBeing(d.who),
      machine: (d) => this.showMachine(d.id),
      look: (d) => this._lookAt({ type: 'agent', id: d.who }),
      'go-along': (d) => {
        this._lookAt({ type: 'agent', id: d.who }, 40);
        this.setFollow(true);
        if (!this.state.replayPlaying) this.togglePlay();
        this.toast(`The camera goes along with ${d.who}. A drag lets go of them.`);
      },
      'go-along-machine': (d) => {
        this._lookAt({ type: 'machine', id: d.id }, 30);
        this.setFollow(true);
        if (!this.state.replayPlaying) this.togglePlay();
        this.toast(`The camera goes along with machine ${d.id}. A drag lets go of it.`);
      },
      'look-machine': (d) => this._lookAt({ type: 'machine', id: d.id }),
      books: (d) => this.reader.open({ v: 'books', who: d.who, ...(d.i ? { i: Number(d.i) } : {}), ...(d.day ? { day: Number(d.day) } : {}) }),
      talk: (d) => this.reader.open({ v: 'talk', who: d.who, other: d.other || undefined, ...(d.i ? { i: Number(d.i) } : {}) }),
      page: (d) => this.reader.open({ v: 'pages', page: Number(d.page), ...(d.i ? { i: Number(d.i) } : {}) }),
      day: (d) => {
        const who = this.reader.view?.who;
        this.reader.close();
        this.goToDay(d.day);
        if (who) this.select({ type: 'agent', id: who }, true); // whose words were read is who is looked at
        this.toast(`The replay stands on day ${this.currentFrame?.day}.`);
      },
      act: (d) => this.openAct(this.feed.act(Number(d.k))),
      acti: (d) => this.openAct(this.state.acts.find((a) => a.i === Number(d.i))),
      caption: () => this.openAct(this._captionAct),
      piece: (d) => { if (!String(getSelection())) this.openAct(this.state.dayWords?.items.find((t) => t.i === Number(d.i))); },
      incident: (d) => this.openIncident(this.currentFrame?.incidents?.[Number(d.k)]),
      lead: (d) => this.openLead({ i: Number(d.i), who: d.who, kind: d.kind }),
      whole: (d, el) => {
        const box = el.closest('.fold');
        const full = box.querySelector('.fold-full');
        el.dataset.more ??= el.textContent;
        full.hidden = !full.hidden;
        box.querySelector('.fold-short').hidden = !full.hidden;
        el.textContent = full.hidden ? el.dataset.more : 'Show less';
      },
      energy: (d, el, e) => this.goToDay(this.being.hover(el, e.clientX)),
      earlier: () => this.feed.showEarlier(),
      'feed-now': () => this.feed.toNow(),
      'word-kind': (d) => { this.hud.wordKind = d.kind; this.hud.renderDrawer(this.hudState); },
      'all-words': () => { this.hud.wordsAll = true; this.hud.renderDrawer(this.hudState); },
      'close-drawer': () => { this.hud.closeDrawer(); this.hud.markNav(this.reader.view?.v); },
      world: (d) => { this.hud.closeDrawer(); this.hud.markNav(); this.openWorld(d.id); },
      'follow-run': (d) => { this.hud.closeDrawer(); this.hud.markNav(); this.startTail({ id: d.id }); },
      'follow-path': () => {
        const path = document.getElementById('m-tail-path').value.trim();
        if (path) this.startTail({ path });
      },
      demo: () => this.openDemo(),
      'new-demo': () => {
        const v = (id) => document.getElementById(id).value;
        // Without a size the map has the width such a world has by itself.
        this.openDemo({ world_kind: v('m-kind'), people: Number(v('m-people')), ...(v('m-seed') ? { seed: Number(v('m-seed')) } : {}), ...(v('m-size') ? { size: Number(v('m-size')) } : {}) });
      },
      order: (d) => this.handleCommand(d.cmd),
      shock: (d) => this.applyWorldShock(d.kind, JSON.parse(d.params)),
      export: () => this.exportSnapshot(),
      'count-now': () => this.fetchLiveScorecard(),
      pick: (d) => { this._closeChooser(); if (d.kind === 'machine') this.showMachine(d.id, false); else this.showBeing(d.id, false); },
      'jump-tile': (d) => {
        this._toggleHotspots(false);
        this.setFollow(false);
        this.select({ type: 'site', x: Number(d.x), y: Number(d.y) }, false);
        this.planet.diveTo(Number(d.x), Number(d.y), 24);
      },
      'jump-machine': (d) => {
        this._toggleHotspots(false);
        this.select({ type: 'machine', id: Number(d.id) }, false);
        this._lookAt({ type: 'machine', id: Number(d.id) }, 24);
      },
      'jump-being': (d) => {
        this._toggleHotspots(false);
        this.select({ type: 'agent', id: d.who }, false);
        this._lookAt({ type: 'agent', id: d.who }, 24);
      },
    };
    document.addEventListener('click', (e) => {
      const el = e.target.closest?.('[data-do]');
      if (!e.target.closest?.('#wl-chooser')) this._closeChooser();
      if (!e.target.closest?.('#wl-hotspots, #btn-hotspots, #btn-watch-hotspots')) this._toggleHotspots(false);
      if (el && acts[el.dataset.do]) acts[el.dataset.do](el.dataset, el, e);
      // A click with the mouse leaves no focus on the console, so that the space bar stays with play.
      const b = e.target.closest?.('#wl-top button, #wl-rail button, #wl-transport button, #wl-bridge button, #wl-caption');
      if (b && e.detail > 0) b.blur();
    });
    document.addEventListener('pointermove', (e) => {
      const box = e.target.closest?.('.energy');
      if (!box) return;
      const day = this.being.hover(box, e.clientX);
      const t = this._track(this.state.selection?.id)?.find((x) => x.day === day);
      box.querySelector('.energy-tip').textContent = t ? `day ${day}: ${t.alive ? `${num(t.energy, 2)}${t.awake ? '' : ', asleep'}` : 'dead'}` : `day ${day}`;
    });

    document.querySelectorAll('[data-nav]').forEach((b) => b.addEventListener('click', () => this.nav(b.dataset.nav)));
    document.querySelectorAll('[data-rail]').forEach((b) => b.addEventListener('click', () => this.hud.setRailTab(b.dataset.rail)));
    document.getElementById('wl-chips').addEventListener('click', (e) => {
      const family = e.target.dataset.family;
      if (!family) return;
      document.querySelectorAll('[data-family]').forEach((b) => b.classList.toggle('active', b === e.target));
      this.feed.setFamily(family);
    });
    document.querySelectorAll('[data-layer]').forEach((btn) => btn.addEventListener('click', () => {
      sfx.click();
      const k = btn.dataset.layer;
      if (k === 'spin') {
        this.planet.autoSpin = !this.planet.autoSpin;
        if (this.planet.autoSpin && this.state.follow) this.setFollow(false);
      } else this.planet.layers[k] = !this.planet.layers[k];
      this.hud.renderRightRail(this.hudState);
      this.hud.renderTopBar(this.hudState);
    }));

    const on = (id, f) => document.getElementById(id).addEventListener('click', () => { sfx.click(); f(); this.hud.renderTopBar(this.hudState); });
    on('btn-hotspots', () => this._toggleHotspots());
    on('btn-watch-hotspots', () => this._toggleHotspots());
    on('btn-watch', () => this.setCinema(!this.state.cinema));
    on('btn-watch-exit', () => this.setCinema(false));
    on('btn-watch-talk', () => {
      this.planet.layers.callouts = !this.planet.layers.callouts;
      this.hud.renderRightRail(this.hudState);
    });
    on('btn-view-mode', () => this._toggleGround());
    on('btn-zoom-in', () => this.planet.zoomByFactor(1.38));
    on('btn-zoom-out', () => this.planet.zoomByFactor(1 / 1.38));
    on('btn-zoom-reset', () => {
      this.planet.pullToOrbit(128);
      this.planet.camYaw = 0;
      this.planet.extraTilt = 0;
      this.planet.resetViewPan();
    });
    on('btn-sfx', () => sfx.toggle());
    on('btn-help', () => this._help());
    on('btn-share', async () => {
      this._writeLink();
      try {
        await navigator.clipboard.writeText(location.href);
        this.toast('The link to this moment is copied.', 'ok');
      } catch {
        this.toast('The address of this page is the link to this moment. Copy it from the address bar.');
      }
    });
  }

  _toggleHotspots(show = document.getElementById('wl-hotspots').hidden) {
    const el = document.getElementById('wl-hotspots');
    if (!el || el.hidden === !show) return;
    el.hidden = !show;
    if (show) this.hud.renderHotspots(this.hudState);
    this.hud.renderTopBar(this.hudState);
  }

  _toggleGround() {
    if (this.planet.isGroundMode()) {
      this.planet.pullToOrbit(128);
      return;
    }
    const f = this.currentFrame;
    const sel = this.state.selection || this.state.shown;
    const at = f?.machines?.[0] || f?.people?.find((p) => p.alive);
    if (this._where(sel)) this._lookAt(sel, 20);
    else if (at) this.planet.diveTo(at.x, at.y, 20);
  }

  _help(show = document.getElementById('wl-help').hidden) {
    const el = document.getElementById('wl-help');
    el.hidden = !show;
    if (!show) return;
    const live = this.state.mode === 'live';
    const keys = [
      ['Space', 'play or pause'], [', and .', 'the day before, the next day'], ['1 2 3 4', 'speed: 1, 2, 4 and 8 times'], ['F', 'the camera follows the events, or the being you chose'], ['V', 'watch mode: hide or show the side panels'], ['H', 'hotspots: jump straight to busy hubs, rich machines or active beings'],
      ...(live ? [['P M G S W T B K', 'orders to the chosen being: command, move, dig, say, write, give, build, use']] : [['N', 'list of beings'], ['B', 'books'], ['T', 'conversations'], ['P', 'shared pages'], ['C', "the day's words"]]),
      ['/', 'search all words'], ['L', 'look at the chosen one'], ['Tab', 'go through the buttons'], ['Esc', 'close what is open'],
      ['Mouse', 'drag turns the globe, two-finger / right drag moves the world laterally & up-down (Shift + right drag tilts/turns), the wheel goes nearer, a click on a figure shows who it is, a double click goes down to them'], ['Arrows, Q, E', 'move and turn the view. On the ground also W, A, S, D'],
    ];
    el.innerHTML = `<h2>Keys <button type="button" class="xbtn" id="help-close">✕ Close</button></h2><dl>${keys.map(([k, t]) => `<dt>${esc(k)}</dt><dd>${esc(t)}</dd>`).join('')}</dl>
      <p class="explain" style="margin-top:12px"><b>Public book:</b> a being writes it, all can read it. <b>Private book:</b> nobody else can read it. <b>Shared pages:</b> several beings write on them. Each act of the day is in the list on the right at its hour, and a click opens the whole text.</p>`;
    el.querySelector('#help-close').addEventListener('click', () => this._help(false));
    el.querySelector('#help-close').focus();
  }

  // --- the globe --------------------------------------------------------------------------------------------

  _bindCanvas() {
    const c = this.canvas;
    let drag = null; // { x, y, far, right, panWorld, orbit }
    c.addEventListener('contextmenu', (e) => e.preventDefault());
    c.addEventListener('pointerdown', (e) => {
      const right = e.button === 2;
      const middle = e.button === 1;
      const panWorld = (right && !e.shiftKey) || middle || (e.button === 0 && e.ctrlKey);
      const orbit = right && e.shiftKey;
      drag = { x: e.clientX, y: e.clientY, far: 0, right, panWorld, orbit };
      if (panWorld) c.style.cursor = 'move';
      c.setPointerCapture(e.pointerId);
      document.activeElement?.blur?.();
    });
    c.addEventListener('pointermove', (e) => {
      if (!drag) return;
      const dx = e.clientX - drag.x;
      const dy = e.clientY - drag.y;
      drag.far += Math.hypot(dx, dy);
      if (drag.far <= 4) return; // a click may tremble
      drag.x = e.clientX;
      drag.y = e.clientY;
      if (drag.orbit) this.planet.orbitDelta(dx, dy);
      else if (drag.panWorld) {
        this._userMovedCamera();
        this.planet.translateWorldDelta(dx, dy);
      } else {
        this._userMovedCamera();
        this.planet.panScreenDelta(dx, dy);
      }
    });
    const endDrag = () => { c.style.cursor = ''; };
    c.addEventListener('pointerup', (e) => {
      const d = drag;
      drag = null;
      endDrag();
      if (!d || d.far > 4) return;
      if (d.right || e.shiftKey || this.hud.moveArmed) this._orderMove(e);
      else this._clickGlobe(e);
    });
    c.addEventListener('pointercancel', () => { drag = null; endDrag(); });
    c.addEventListener('dblclick', (e) => {
      const hit = this.planet.pickAt(e.clientX, e.clientY);
      if (!this._where(hit)) return;
      this._closeChooser();
      sfx.order();
      this._userMovedCamera();
      this._lookAt(hit, this.planet.camAlt > 45 ? 20 : Math.max(11, this.planet.camAlt * 0.65));
    });
    c.addEventListener('wheel', (e) => {
      e.preventDefault();
      this.planet.zoomByFactor(e.deltaY < 0 ? 1.16 : 0.86);
    }, { passive: false });
  }

  /** Beings whose figures stand within r pixels of a point, the nearest first: [{ id, d }]. */
  _beingsNear(x, y, r) {
    const { camera, figures, canvas } = this.planet;
    if (!camera) return [];
    const rect = canvas.getBoundingClientRect();
    const far = camera.position.length();
    const eye = camera.position.clone().divideScalar(far);
    const onScreen = (m, height) => {
      const v = m.pos.clone().addScaledVector(m.nrm, height).project(camera);
      return { x: rect.left + (v.x * 0.5 + 0.5) * rect.width, y: rect.top + (-v.y * 0.5 + 0.5) * rect.height };
    };
    const found = [];
    for (const m of figures) {
      if (m.kind !== 'agent' || m.nrm.dot(eye) < m.pos.length() / far) continue; // beyond the edge of the globe
      const foot = onScreen(m, 0);
      const head = onScreen(m, m.size);
      // How far the point is from the line between foot and head.
      const long = (head.x - foot.x) ** 2 + (head.y - foot.y) ** 2;
      const f = long ? Math.max(0, Math.min(1, ((x - foot.x) * (head.x - foot.x) + (y - foot.y) * (head.y - foot.y)) / long)) : 0;
      const d = Math.hypot(foot.x + f * (head.x - foot.x) - x, foot.y + f * (head.y - foot.y) - y);
      if (d <= r) found.push({ id: m.name, d });
    }
    return found.sort((a, b) => a.d - b.d);
  }

  _clickGlobe(e) {
    const ground = this.planet.isGroundMode();
    const hit = this.planet.pickAt(e.clientX, e.clientY);
    const near = ground ? [] : this._beingsNear(e.clientX, e.clientY, 9);
    if (hit?.type === 'agent' && near.length && !near.some((n) => n.id === hit.id)) near.unshift({ id: hit.id, d: 0 });
    if (near.length + (hit?.type === 'machine' ? 1 : 0) > 1) this._choose(e, near, hit);
    else if (hit?.type === 'agent') this.showBeing(hit.id, false);
    else if (hit?.type === 'machine') this.showMachine(hit.id, false);
    else if (near.length) this.showBeing(near[0].id, false);
    else if (hit) this.select(hit);
  }

  /** From high up several figures stand under one click: ask which one is meant. */
  _choose(e, near, hit) {
    const el = document.getElementById('wl-chooser');
    const machine = hit?.type === 'machine' ? `<button type="button" class="xbtn" data-do="pick" data-kind="machine" data-id="${esc(hit.id)}">Machine ${esc(hit.id)}</button>` : '';
    el.innerHTML = `<span class="dim">Who do you mean?</span>${machine}${near.slice(0, 14).map(({ id }) => `<button type="button" class="xbtn" data-do="pick" data-kind="agent" data-id="${esc(id)}" style="text-align:left;border-left:4px solid ${modelColor(this._models.get(id))}">${esc(id)} <span class="dim">${esc(this._models.get(id))}</span></button>`).join('')}`;
    el.hidden = false;
    el.style.left = `${Math.min(e.clientX + 8, innerWidth - el.offsetWidth - 8)}px`;
    el.style.top = `${Math.min(e.clientY + 8, innerHeight - el.offsetHeight - 66)}px`;
    this._chooserFresh = true;
  }

  _closeChooser() {
    // The click that opened it also reaches the page.
    if (!this._chooserFresh) document.getElementById('wl-chooser').hidden = true;
    this._chooserFresh = false;
  }

  _bindMinimap() {
    const mm = document.getElementById('wl-minimap');
    let down = false;
    const go = (e) => {
      const rect = mm.getBoundingClientRect();
      const u = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
      const v = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
      const size = this.planet.worldSize || 200;
      // The map lies between these two heights of the picture, above and below is land nobody lives on.
      const top = this.planet.gridToUV(-0.5, -0.5).v;
      const low = this.planet.gridToUV(size - 0.5, size - 0.5).v;
      const square = (f) => Math.max(0, Math.min(size - 1, Math.floor(f * size)));
      this._userMovedCamera();
      this.planet.slewTo(square(u), square((v - top) / (low - top)));
    };
    mm.addEventListener('pointerdown', (e) => { down = true; go(e); });
    mm.addEventListener('pointermove', (e) => { if (down) go(e); });
    window.addEventListener('pointerup', () => { down = false; });
  }

  // --- keys ----------------------------------------------------------------------------------------------------

  _bindKeys() {
    window.addEventListener('keyup', (e) => this.planet.keys.delete(e.key.toLowerCase()));
    window.addEventListener('blur', () => this.planet.keys.clear());
    window.addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const k = e.key.toLowerCase();
      const el = e.target;
      const tag = (el?.tagName || '').toLowerCase();
      const typing = tag === 'select' || tag === 'textarea' || (tag === 'input' && !['range', 'checkbox'].includes(el.type));
      if (k === 'escape') {
        this._escape();
        return;
      }
      if (typing) return;
      const sliding = tag === 'input' && el.type === 'range';
      const reading = this.reader.isOpen;
      if (k === ' ') {
        if (tag === 'button' || tag === 'summary' || el.type === 'checkbox') return;
        e.preventDefault();
        this.togglePlay();
        return;
      }
      const arrows = ['arrowup', 'arrowdown', 'arrowleft', 'arrowright'];
      if (arrows.includes(k) && (sliding || reading || el.closest?.('#wl-drawer, #wl-rail'))) return;
      if (!reading && (arrows.includes(k) || ['q', 'e'].includes(k) || (this.planet.isGroundMode() && ['w', 'a', 's', 'd'].includes(k)))) {
        if (!['q', 'e'].includes(k)) this._userMovedCamera();
        this.planet.keys.add(k);
        return;
      }
      const live = this.state.mode === 'live';
      const any = {
        '?': () => this._help(), '/': () => { if (this.reader.view?.v !== 'search') this.nav('search'); }, f: () => this.setFollow(!this.state.follow), v: () => this.setCinema(!this.state.cinema), h: () => this._toggleHotspots(), l: () => this._lookAt(this.state.selection || this.state.shown),
        ',': () => this.replayStep(-1), '.': () => (live ? this.stepDay() : this.replayStep(1)), 1: () => this.setSpeed(1), 2: () => this.setSpeed(2), 3: () => this.setSpeed(4), 4: () => this.setSpeed(live ? 4 : 8),
        backspace: () => { if (reading) this.reader.back(); },
      };
      const replay = { n: () => this.nav('beings'), b: () => this.nav('books'), t: () => this.nav('talk'), p: () => this.nav('pages'), c: () => this.nav('words') };
      const order = { p: 'possess', m: 'move', g: 'gather', s: 'say', w: 'write', t: 'give', b: 'build', k: 'work' };
      const act = any[k] || (live ? order[k] && (() => this.handleCommand(order[k])) : replay[k]);
      if (act) {
        e.preventDefault();
        act();
      }
    });
  }

  _escape() {
    const chooser = document.getElementById('wl-chooser');
    if (!document.getElementById('wl-help').hidden) this._help(false);
    else if (!document.getElementById('wl-hotspots').hidden) this._toggleHotspots(false);
    else if (!chooser.hidden) chooser.hidden = true;
    else if (this.hud.inlineForm || this.hud.moveArmed) {
      this.hud.inlineForm = null;
      this.hud.moveArmed = false;
      this.hud.renderInlineOrderBar(this.hudState);
      this.refresh();
    } else if (this.reader.isOpen) this.reader.close();
    else if (this.hud.activeDrawer) {
      this.hud.closeDrawer();
      this.hud.markNav();
    } else if (this.state.cinema) this.setCinema(false);
    else if (this.state.selection) this.select(null);
  }

  // --- play and speed --------------------------------------------------------------------------------------------

  async togglePlay() {
    sfx.click();
    const s = this.state;
    if (s.mode !== 'live') {
      if (!s.frames.length) return;
      const atEnd = s.replayIdx >= s.frames.length - 1 && s.mode === 'recorded' && (!s.timed || s.hour >= (this._dayEnd ?? 0));
      s.replayPlaying = !s.replayPlaying;
      this._resume = false;
      if (s.replayPlaying && atEnd) this.goTo(0, 0);
      this.hud.renderTransport(this.hudState);
      this._writeLink();
      return;
    }
    try {
      await post(s.playing ? '/api/live/pause' : '/api/live/play', { speed: s.speed });
      s.playing = !s.playing;
      this.refresh();
    } catch (err) {
      this.toast(err.message, 'warn');
    }
  }

  async setSpeed(speed) {
    this.state.speed = speed;
    if (this.state.mode === 'live' && this.state.playing) await post('/api/live/play', { speed }).catch(() => {});
    this.hud.renderTransport(this.hudState);
  }

  // --- the demo ----------------------------------------------------------------------------------------------------

  async _demo(f, failed) {
    try {
      await f();
    } catch (err) {
      this.toast(`${failed}: ${err.message}`, 'warn');
    }
    this.refresh();
  }

  stepDay() {
    if (this.state.mode !== 'live') return;
    sfx.click();
    this._demo(async () => this._applyLive(await post('/api/live/step')), 'The day could not be played');
  }

  setTurnGate(on) {
    this._demo(async () => {
      const res = await post('/api/live/config', { pause_for_human: on });
      if (res.terrain) this._applyLive(res);
      else Object.assign(this.state.liveSnap, { pause_for_human: Boolean(res.pause_for_human), awaiting_human: Boolean(res.awaiting_human) });
    }, 'This could not be changed');
  }

  endTurn() {
    sfx.order();
    this._demo(async () => this._applyLive(await post('/api/live/end-turn')), 'The turn could not be ended');
  }

  handleCommand(cmd) {
    if (cmd === 'center') {
      this._lookAt(this.state.selection);
      return;
    }
    const agent = this.state.mode === 'live' && this.state.selection?.type === 'agent' ? (this.currentFrame?.people || []).find((p) => p.name === this.state.selection.id) : null;
    if (!agent?.alive) {
      this.toast('Choose a living being first.', 'warn');
      return;
    }
    sfx.order();
    const order = (o) => this.submitAgentAction(agent.name, { to: '', what: '', units: 0, text: '', ...o });
    if (cmd === 'possess') {
      const on = !agent.possessed;
      this._demo(async () => {
        const res = await post('/api/intervene/possess', { agent: agent.name, enabled: on });
        this._applyLive(res.snapshot || res);
        this.toast(on ? `${agent.name} now waits for your orders.` : `${agent.name} is moved by the script again.`, 'ok');
      }, 'This could not be changed');
    } else if (cmd === 'gather') order({ do: 'gather' });
    else if (cmd === 'work') {
      const here = (this.currentFrame.machines || []).find((m) => m.x === agent.x && m.y === agent.y);
      if (here) order({ do: 'take', to: here.name, what: 'energy', units: Math.max(1, Math.min(5, Number(here.energy || 2))) });
      else this.toast(`No machine stands at ${agent.x},${agent.y}.`, 'warn');
    } else {
      if (cmd === 'move') {
        this.hud.moveArmed = !this.hud.moveArmed;
        this.hud.inlineForm = null;
        if (this.hud.moveArmed) this.toast(`Click where ${agent.name} shall go.`);
      } else {
        this.hud.moveArmed = false;
        this.hud.inlineForm = this.hud.inlineForm === cmd ? null : cmd;
      }
      this.hud.renderInlineOrderBar(this.hudState);
      this.refresh();
    }
  }

  _orderMove(e) {
    if (this.state.mode !== 'live') return;
    const at = this.planet.screenToGrid(e.clientX, e.clientY);
    if (this.state.selection?.type !== 'agent') {
      this.toast('Choose a living being first, then right click where they shall go.', 'warn');
      return;
    }
    if (!at) return;
    this.hud.moveArmed = false;
    this.planet.addMoveBeacon(at.x, at.y);
    this.submitAgentAction(this.state.selection.id, { do: 'move', to: `${at.x} ${at.y}`, what: '', units: 0, text: '' });
  }

  submitAgentAction(name, action) {
    return this._demo(async () => {
      // Whoever gets an order is under command from then on.
      if (!(this.currentFrame?.people || []).find((p) => p.name === name)?.possessed) await post('/api/intervene/possess', { agent: name, enabled: true });
      const res = await post('/api/intervene/act', { agent: name, action });
      this._applyLive(res.snapshot || res);
      this.toast(res.result ? `${name}: ${res.result}` : `${name} has done it.`, 'ok');
    }, 'The order was not carried out');
  }

  applyWorldShock(kind, params) {
    sfx.alert();
    return this._demo(async () => {
      const res = await post('/api/intervene/world', { kind, params });
      this._applyLive(res.snapshot || res);
      this.toast(res.result || 'Done.', 'ok');
    }, 'This could not be changed');
  }

  async fetchLiveScorecard() {
    this.state.loadingScorecard = true;
    this.refresh();
    await this._demo(async () => { this.state.liveScorecard = await apiJson('/api/live/scorecard'); }, 'The scorecard could not be counted');
    this.state.loadingScorecard = false;
    this.refresh();
  }

  exportSnapshot() {
    return this._demo(async () => {
      const res = await post('/api/intervene/export');
      this.state.lastExportMsg = `Saved as ${res.path}`;
    }, 'It could not be saved');
  }

  // --- the loop -----------------------------------------------------------------------------------------------------

  _startLoop() {
    let last = performance.now();
    let drawn = 0;
    let slow = 0;
    const tick = (now) => {
      const dt = (now - last) / 1000;
      last = now;
      // After a long pause of the page (a hidden tab) the clock goes on from where it was.
      this._tickClock(Math.min(1, dt));
      this._direct(now / 1000);

      const frame = this._globeFrame;
      // Under the reader the globe is hardly seen: it is drawn seldom, and the page stays quick.
      if (frame && (!this.reader.isOpen || now - drawn > 2500)) {
        const step = Math.min(0.08, (now - drawn) / 1000);
        drawn = now;
        // While the acts of a day are on their way the globe stays at the midnight before it.
        this.planet.setHour(this._loading && this.state.replayIdx > 0 ? 24 : Math.min(24, this.state.hour));
        this.planet.render(step, now / 1000, frame, this.state.selection || this.state.shown);
        this._midnightOf = this.planet.hour >= 24 ? frame.day : null;
        this.hud.renderMinimap(this.planet, frame, now / 1000);
        if (this._lookLater && !this._loading) {
          const [sel, alt] = this._lookLater;
          this._lookLater = null;
          this._lookAt(sel, alt);
        }
      }
      if (now - slow > 250) {
        slow = now;
        const hs = this.hudState;
        this.hud.tickTopBar(hs);
        if (this.state.replayPlaying && !this.reader.isOpen) {
          this.hud.renderCommandBridge(hs, sprites);
          const sel = this.state.selection;
          const last = sel?.type === 'agent' ? this._lastAct(sel.id)?.i : undefined;
          if (last !== this._lastShown && this.hud.activeDrawer === 'thing') this.hud.renderDrawer(hs);
          this._lastShown = last;
        }
        const ground = this.planet.isGroundMode();
        if (ground !== this._wasGround || this.planet.autoSpin !== this._wasSpin) {
          this._wasGround = ground;
          this._wasSpin = this.planet.autoSpin;
          this.hud.renderTopBar(hs);
          this.hud.renderRightRail(hs);
        }
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
}

window.addEventListener('DOMContentLoaded', () => {
  const app = new WorldLabApp();
  window.__WORLD_LAB__ = app;
  app.init();
});
