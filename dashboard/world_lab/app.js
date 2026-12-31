// WORLD LAB · Main Application Controller
// Connects SSE (/api/events), live/replay/tail state, 3D Geoscape renderer,
// VFX, retro audio, hotkeys, and the X-COM × StarCraft HUD.

import { sprites } from './sprites.js';
import { UnifiedPlanetEngine } from './sc2_planet.js';
import { WorldLabHUD } from './hud.js';
import { sfx } from './sfx.js';

async function apiJson(url, opts = {}) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

class WorldLabApp {
  constructor() {
    this.sc2Canvas = document.getElementById('wl-sc2');
    this.canvas = document.getElementById('wl-canvas');
    this.planet = new UnifiedPlanetEngine(this.sc2Canvas, this.canvas);
    this._rightDragging = false;
    this._rightMoved = false;

    this.state = {
      mode: 'live', // 'live' | 'recorded' | 'tail'
      missionTitle: 'BARE HANDS · LIVE',
      liveSnap: null,
      recording: null,
      replayIdx: 0,
      replayPlaying: false,
      tailPayload: null,
      costLedger: null,
      playing: false,
      speed: 1,
      recordings: [],
      selection: null, // { type: 'agent'|'machine'|'site', id?, x?, y? }
      liveScorecard: null,
      loadingScorecard: false,
      lastExportMsg: '',
      viewMode: 'orbit',
      autoSpin: true,
      layers: this.planet.layers,
      sfxOn: false,
    };

    this.hud = new WorldLabHUD({
      onTogglePlay: () => this.togglePlay(),
      onStepDay: () => this.stepDay(),
      onSetSpeed: (spd) => this.setSpeed(spd),
      onToggleTurnGate: (on) => this.setTurnGate(on),
      onEndTurn: () => this.endTurn(),
      onReplayStep: (delta) => this.replayStep(delta),
      onReplaySeek: (idx) => this.replaySeek(idx),
      onStartLive: (cfg) => this.startLive(cfg),
      onLoadRecording: (id) => this.loadRecording(id),
      onStartTail: (opts) => this.startTail(opts),
      onStopTail: () => this.stopTail(),
      onCommand: (cmd) => this.handleCommand(cmd),
      onSubmitAction: (agent, action) => this.submitAgentAction(agent, action),
      onFocusIncident: (inc) => this.focusIncident(inc),
      onSelectEntity: (sel, slew) => this.selectEntity(sel, slew),
      onFetchScorecard: () => this.fetchLiveScorecard(),
      onWorldShock: (kind, params) => this.applyWorldShock(kind, params),
      onExportSnapshot: () => this.exportSnapshot(),
    });

    this._toastTimer = null;
    this._sse = null;
    this._replayTimer = 0;
    this._isDragging = false;
    this._dragMoved = false;
    this._dragLast = { x: 0, y: 0 };
    this._seenIncidentIds = new Set();
  }

  get currentFrame() {
    if (this.state.mode === 'recorded' && this.state.recording?.frames?.length) {
      const f = this.state.recording.frames[this.state.replayIdx] || this.state.recording.frames[0];
      return {
        ...f,
        mode: 'recorded',
        seed: this.state.recording.seed,
        terrain: this.state.recording.terrain,
      };
    }
    if (this.state.mode === 'tail' && this.state.tailPayload?.latest_frame) {
      return {
        ...this.state.tailPayload.latest_frame,
        mode: 'tail',
        seed: this.state.tailPayload.seed,
        terrain: this.state.tailPayload.terrain,
      };
    }
    return this.state.liveSnap;
  }

  get hudState() {
    return {
      ...this.state,
      currentFrame: this.currentFrame,
      viewMode: this.planet.isGroundMode() ? 'ground' : 'orbit',
      altitudeLabel: this.planet.getAltitudeLabel(),
      autoSpin: this.planet.autoSpin,
      layers: this.planet.layers,
      sfxOn: sfx.enabled,
    };
  }

  toast(msg, tone = 'info') {
    const el = document.getElementById('wl-toast');
    if (!el) return;
    el.textContent = msg;
    el.className = `wl-toast show tone-${tone}`;
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => el.classList.remove('show'), 2800);
  }

  async init() {
    // Load all 23 pre-rendered 90s PNG sprites & portraits in background
    sprites.loadAll(() => {
      this.refreshHUD();
    });

    this._bindStaticUI();
    this._bindCanvas();
    this._bindMinimap();
    this._bindHotkeys();

    // Load recordings manifest + initial live state
    try {
      const [recRes, snap] = await Promise.all([
        apiJson('/api/recordings').catch(() => ({ recordings: [] })),
        apiJson('/api/live/state'),
      ]);
      this.state.recordings = recRes.recordings || [];
      this._applyLiveSnapshot(snap, false);
    } catch (err) {
      this.toast(`Connection error: ${err.message}`, 'warn');
    }

    this._connectSSE();
    this._startLoop();
  }

  _connectSSE() {
    if (this._sse) this._sse.close();
    const es = new EventSource('/api/events');
    this._sse = es;

    es.addEventListener('state', (ev) => {
      try {
        const snap = JSON.parse(ev.data);
        if (this.state.mode === 'live') {
          this._applyLiveSnapshot(snap, true);
        } else {
          this.state.liveSnap = snap;
        }
      } catch (_) {}
    });

    es.addEventListener('tail', (ev) => {
      try {
        const payload = JSON.parse(ev.data);
        this.state.tailPayload = payload;
        this.state.costLedger = payload.cost_ledger || null;
        if (this.state.mode === 'tail') {
          this.state.missionTitle = `TAIL · ${payload.name || 'LIVE RUN'}`;
          this.refreshHUD();
          sfx.comms();
        }
      } catch (_) {}
    });
  }

  _applyLiveSnapshot(snap, animateDiff) {
    if (!snap || !snap.terrain) return;
    const prev = this.state.liveSnap;
    this.state.liveSnap = snap;
    if (animateDiff && prev) {
      this._pingNewIncidents(snap.incidents || []);
    }
    this.refreshHUD();
  }

  _pingNewIncidents(incidents) {
    let hasCrit = false;
    let hasInst = false;
    for (const inc of incidents) {
      if (this._seenIncidentIds.has(inc.id)) continue;
      this._seenIncidentIds.add(inc.id);
      if (inc.severity === 'crit') hasCrit = true;
      else if (inc.severity === 'inst') hasInst = true;
    }
    if (hasCrit) sfx.alert();
    else if (hasInst) sfx.institution();
  }

  refreshHUD() {
    const hs = this.hudState;
    this.hud.renderTopBar(hs);
    this.hud.renderRightRail(hs);
    this.hud.renderCommandBridge(hs, sprites);
    this.hud.renderDrawer(hs);
  }

  _bindStaticUI() {
    document.getElementById('btn-view-mode')?.addEventListener('click', () => {
      sfx.click();
      if (!this.planet.isGroundMode()) {
        const tgt = this._getSelectionCoords();
        this.planet.diveTo(tgt.x, tgt.y, 20);
        this.toast('Diving to Ground Level · Drag pan · Right-drag / Q-E orbit · WASD move', 'info');
      } else {
        this.planet.pullToOrbit(128);
      }
      this.refreshHUD();
    });

    document.getElementById('btn-sfx')?.addEventListener('click', () => {
      sfx.toggle();
      this.refreshHUD();
    });

    document.querySelectorAll('[data-drawer]').forEach((btn) => {
      btn.addEventListener('click', () => {
        sfx.click();
        this.hud.setDrawer(btn.dataset.drawer);
        this.refreshHUD();
      });
    });

    document.querySelectorAll('[data-layer]').forEach((btn) => {
      btn.addEventListener('click', () => {
        sfx.click();
        const k = btn.dataset.layer;
        if (k === 'spin') this.planet.autoSpin = !this.planet.autoSpin;
        else this.planet.layers[k] = !this.planet.layers[k];
        this.refreshHUD();
      });
    });

    document.getElementById('btn-zoom-in')?.addEventListener('click', () => {
      sfx.click();
      this.planet.zoomByFactor(1.38);
      this.refreshHUD();
    });
    document.getElementById('btn-zoom-out')?.addEventListener('click', () => {
      sfx.click();
      this.planet.zoomByFactor(1 / 1.38);
      this.refreshHUD();
    });
    document.getElementById('btn-zoom-reset')?.addEventListener('click', () => {
      sfx.click();
      this.planet.pullToOrbit(128);
      this.planet.camYaw = 0;
      this.planet.extraTilt = 0;
      this.refreshHUD();
    });
  }

  _bindCanvas() {
    const c = this.canvas;
    c.addEventListener('contextmenu', (e) => {
      e.preventDefault();
    });

    c.addEventListener('pointerdown', (e) => {
      if (e.button === 2) {
        this._rightDragging = true;
        this._rightMoved = false;
        this._dragLast = { x: e.clientX, y: e.clientY };
        c.setPointerCapture(e.pointerId);
        return;
      }
      this._isDragging = true;
      this._dragMoved = false;
      this._dragLast = { x: e.clientX, y: e.clientY };
      c.setPointerCapture(e.pointerId);
    });

    c.addEventListener('pointermove', (e) => {
      if (this._rightDragging) {
        const dx = e.clientX - this._dragLast.x;
        const dy = e.clientY - this._dragLast.y;
        if (Math.hypot(dx, dy) > 3) this._rightMoved = true;
        this._dragLast = { x: e.clientX, y: e.clientY };
        this.planet.orbitDelta(dx, dy);
        return;
      }
      if (!this._isDragging) return;
      const dx = e.clientX - this._dragLast.x;
      const dy = e.clientY - this._dragLast.y;
      if (Math.hypot(dx, dy) > 3) this._dragMoved = true;
      this._dragLast = { x: e.clientX, y: e.clientY };
      this.planet.panScreenDelta(dx, dy);
    });

    c.addEventListener('pointerup', (e) => {
      if (this._rightDragging) {
        this._rightDragging = false;
        try { c.releasePointerCapture(e.pointerId); } catch (_) {}
        if (!this._rightMoved) {
          this._handleMoveOrderAtPointer(e);
        }
        return;
      }
      if (!this._isDragging) return;
      this._isDragging = false;
      try { c.releasePointerCapture(e.pointerId); } catch (_) {}
      if (!this._dragMoved) {
        if (e.shiftKey || this.hud.moveArmed) {
          this._handleMoveOrderAtPointer(e);
        } else {
          const hit = this.planet.raycastScreen(e.clientX, e.clientY);
          if (hit) this.selectEntity(hit, false);
        }
      }
    });

    c.addEventListener('dblclick', (e) => {
      const hit = this.planet.raycastScreen(e.clientX, e.clientY);
      if (hit) {
        this.selectEntity(hit, false);
        const tgt = this._getSelectionCoords();
        sfx.order();
        const nextAlt = this.planet.camAlt > 45 ? 20 : Math.max(11, this.planet.camAlt * 0.65);
        this.planet.diveTo(tgt.x, tgt.y, nextAlt);
        this.refreshHUD();
      }
    });

    c.addEventListener('wheel', (e) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.16 : 0.86;
      this.planet.zoomByFactor(factor);
      this.hud.renderTopBar(this.hudState);
    }, { passive: false });
  }

  _getSelectionCoords() {
    const snap = this.currentFrame;
    const sel = this.state.selection;
    const mid = Math.floor((snap?.terrain?.size || 200) / 2);
    if (!snap || !sel) {
      const firstM = (snap?.machines || [])[0];
      if (firstM) return { x: firstM.x, y: firstM.y };
      const firstP = (snap?.people || []).find((p) => p.alive);
      if (firstP) return { x: firstP.x, y: firstP.y };
      return { x: mid, y: mid };
    }
    if (sel.type === 'agent') {
      const p = (snap.people || []).find((x) => x.name === sel.id);
      if (p) return { x: p.x, y: p.y };
    } else if (sel.type === 'machine') {
      const m = (snap.machines || []).find((x) => Number(x.id) === Number(sel.id));
      if (m) return { x: m.x, y: m.y };
    } else if (sel.type === 'site') {
      return { x: sel.x, y: sel.y };
    }
    return { x: mid, y: mid };
  }

  _bindMinimap() {
    const mm = document.getElementById('wl-minimap');
    if (!mm) return;
    let dragging = false;
    const slewFromEv = (e) => {
      const rect = mm.getBoundingClientRect();
      const u = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
      const v = Math.max(0.06, Math.min(0.94, (e.clientY - rect.top) / rect.height));
      const sz = this.planet.worldSize || 200;
      const gx = Math.floor(u * sz);
      const gy = Math.floor(Math.max(0, Math.min(1, (v - 0.11) / 0.78)) * sz);
      this.planet.slewTo(gx, gy);
    };
    mm.addEventListener('pointerdown', (e) => { dragging = true; slewFromEv(e); sfx.click(); });
    mm.addEventListener('pointermove', (e) => { if (dragging) slewFromEv(e); });
    window.addEventListener('pointerup', () => { dragging = false; });
  }

  _bindHotkeys() {
    window.addEventListener('keyup', (e) => {
      this.planet.keys.delete(e.key.toLowerCase());
    });
    window.addEventListener('keydown', (e) => {
      const tag = (e.target?.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select') {
        if (e.key === 'Escape') {
          this.hud.inlineForm = null;
          this.hud.renderInlineOrderBar(this.hudState);
        }
        return;
      }
      const k = e.key.toLowerCase();
      if (['q', 'e', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(k)
        || (this.planet.isGroundMode() && ['w', 'a', 's', 'd'].includes(k))) {
        this.planet.keys.add(k);
        return;
      }
      if (k === ' ') { e.preventDefault(); this.togglePlay(); }
      else if (k === 'escape') {
        this.hud.moveArmed = false;
        this.hud.inlineForm = null;
        this.hud.renderInlineOrderBar(this.hudState);
        this.hud.closeDrawer();
        this.refreshHUD();
      } else if (k === '1') this.setSpeed(1);
      else if (k === '2') this.setSpeed(2);
      else if (k === '3') this.setSpeed(4);
      else if (k === 'tab') { e.preventDefault(); this.cyclePossessed(); }
      else if (k === 'p') this.handleCommand('possess');
      else if (k === 'm') this.handleCommand('move');
      else if (k === 'g') this.handleCommand('gather');
      else if (k === 's') this.handleCommand('say');
      else if (k === 'w') this.handleCommand('write');
      else if (k === 't') this.handleCommand('give');
      else if (k === 'b') this.handleCommand('build');
      else if (k === 'k') this.handleCommand('work');
      else if (k === 'l') this.handleCommand('center');
    });
  }

  async _handleMoveOrderAtPointer(e) {
    if (this.state.mode !== 'live') return;
    if (!this.state.selection || this.state.selection.type !== 'agent') {
      this.toast('Select a living unit first to issue a MOVE order.', 'warn');
      return;
    }
    const tile = this.planet.screenToGrid(e.clientX, e.clientY);
    if (!tile) return;
    const agentName = this.state.selection.id;
    this.hud.moveArmed = false;
    this.planet.addMoveBeacon(tile.x, tile.y);
    sfx.order();
    await this.submitAgentAction(agentName, { do: 'move', to: `${tile.x} ${tile.y}`, what: '', units: 0, text: '' });
  }

  selectEntity(sel, slew = false) {
    this.state.selection = sel;
    this.hud.moveArmed = false;
    this.hud.inlineForm = null;
    this.hud.renderInlineOrderBar(this.hudState);
    sfx.select();
    if (slew) this._slewToSelection(sel);
    this.refreshHUD();
  }

  _slewToSelection(sel) {
    const snap = this.currentFrame;
    if (!snap || !sel) return;
    let gx = null;
    let gy = null;
    if (sel.type === 'agent') {
      const p = (snap.people || []).find((x) => x.name === sel.id);
      if (p) { gx = p.x; gy = p.y; }
    } else if (sel.type === 'machine') {
      const m = (snap.machines || []).find((x) => Number(x.id) === Number(sel.id));
      if (m) { gx = m.x; gy = m.y; }
    } else if (sel.type === 'site') {
      gx = sel.x; gy = sel.y;
    }
    if (gx === null || gy === null) return;
    this.planet.slewTo(gx, gy);
  }

  focusIncident(inc) {
    const snap = this.currentFrame;
    if (!snap || !inc) return;
    sfx.select();
    if (inc.target_type === 'agent') {
      this.selectEntity({ type: 'agent', id: String(inc.target_id) }, true);
    } else if (inc.target_type === 'machine') {
      this.selectEntity({ type: 'machine', id: Number(inc.target_id) }, true);
    } else if (inc.target_type === 'store') {
      const st = (snap.stores || snap.terrain?.stores || []).find((s) => Number(s.id) === Number(inc.target_id));
      if (st) this.selectEntity({ type: 'site', x: st.x, y: st.y }, true);
    }
  }

  cyclePossessed() {
    const snap = this.currentFrame;
    if (!snap) return;
    const list = (snap.people || []).filter((p) => p.alive && p.possessed);
    const pool = list.length ? list : (snap.people || []).filter((p) => p.alive);
    if (!pool.length) return;
    const curIdx = this.state.selection?.type === 'agent'
      ? pool.findIndex((p) => p.name === this.state.selection.id)
      : -1;
    const next = pool[(curIdx + 1) % pool.length];
    this.selectEntity({ type: 'agent', id: next.name }, true);
  }

  async handleCommand(cmd) {
    if (cmd === 'center') {
      sfx.click();
      this._slewToSelection(this.state.selection);
      return;
    }
    if (this.state.mode !== 'live') {
      this.toast('Commands require LIVE mode.', 'warn');
      return;
    }
    const sel = this.state.selection;
    if (!sel || sel.type !== 'agent') return;
    const snap = this.currentFrame;
    const agent = (snap?.people || []).find((p) => p.name === sel.id);
    if (!agent || !agent.alive) return;

    if (cmd === 'possess') {
      sfx.order();
      const next = !agent.possessed;
      try {
        const res = await apiJson('/api/intervene/possess', {
          method: 'POST',
          body: JSON.stringify({ agent: agent.name, enabled: next }),
        });
        this._applyLiveSnapshot(res.snapshot || res, false);
        this.toast(next ? `★ Command assumed over ${agent.name}` : `Released ${agent.name} to autonomy`, 'ok');
      } catch (err) {
        this.toast(err.message, 'warn');
      }
      return;
    }

    if (cmd === 'move') {
      sfx.click();
      this.hud.moveArmed = !this.hud.moveArmed;
      this.hud.inlineForm = null;
      this.hud.renderInlineOrderBar(this.hudState);
      if (this.hud.moveArmed) this.toast('MOVE ARMED: Click destination sector on planet', 'info');
      this.refreshHUD();
      return;
    }

    if (cmd === 'gather') {
      sfx.order();
      await this.submitAgentAction(agent.name, { do: 'gather', to: '', what: '', units: 0, text: '' });
      return;
    }

    if (cmd === 'work') {
      sfx.order();
      const here = (snap.machines || []).find((m) => m.x === agent.x && m.y === agent.y);
      if (!here) {
        this.toast(`No structure on (${agent.x},${agent.y}) to operate.`, 'warn');
        return;
      }
      const takeAmt = Math.max(1, Math.min(5, Number(here.energy || 2)));
      await this.submitAgentAction(agent.name, { do: 'take', to: here.name, what: 'energy', units: takeAmt, text: '' });
      return;
    }

    if (['say', 'write', 'give', 'build'].includes(cmd)) {
      sfx.click();
      this.hud.moveArmed = false;
      this.hud.inlineForm = this.hud.inlineForm === cmd ? null : cmd;
      this.hud.renderInlineOrderBar(this.hudState);
      this.refreshHUD();
    }
  }

  async submitAgentAction(agentName, action) {
    try {
      // Auto-possess seamlessly if user issues an order directly (<= 2 clicks!)
      const snap = this.currentFrame;
      const agent = (snap?.people || []).find((p) => p.name === agentName);
      if (agent && !agent.possessed) {
        await apiJson('/api/intervene/possess', {
          method: 'POST',
          body: JSON.stringify({ agent: agentName, enabled: true }),
        });
      }
      const res = await apiJson('/api/intervene/act', {
        method: 'POST',
        body: JSON.stringify({ agent: agentName, action }),
      });
      this._applyLiveSnapshot(res.snapshot || res, true);
      this.toast(res.result ? `${agentName}: ${String(res.result).slice(0, 72)}` : `Order executed for ${agentName}`, 'ok');
    } catch (err) {
      this.toast(`Order rejected: ${err.message}`, 'warn');
    }
  }

  async togglePlay() {
    sfx.click();
    if (this.state.mode === 'recorded') {
      this.state.replayPlaying = !this.state.replayPlaying;
      this.refreshHUD();
      return;
    }
    if (this.state.mode !== 'live') return;
    try {
      const url = this.state.playing ? '/api/live/pause' : '/api/live/play';
      await apiJson(url, {
        method: 'POST',
        body: JSON.stringify({ speed: this.state.speed }),
      });
      this.state.playing = !this.state.playing;
      this.refreshHUD();
    } catch (err) {
      this.toast(err.message, 'warn');
    }
  }

  async stepDay() {
    sfx.click();
    if (this.state.mode !== 'live') return;
    try {
      const snap = await apiJson('/api/live/step', { method: 'POST', body: '{}' });
      this._applyLiveSnapshot(snap, true);
    } catch (err) {
      this.toast(err.message, 'warn');
    }
  }

  async setSpeed(spd) {
    sfx.click();
    this.state.speed = spd;
    if (this.state.mode === 'live' && this.state.playing) {
      await apiJson('/api/live/play', { method: 'POST', body: JSON.stringify({ speed: spd }) }).catch(() => {});
    }
    this.refreshHUD();
  }

  async setTurnGate(on) {
    sfx.click();
    try {
      const res = await apiJson('/api/live/config', {
        method: 'POST',
        body: JSON.stringify({ pause_for_human: Boolean(on) }),
      });
      if (res && res.terrain) {
        this._applyLiveSnapshot(res, false);
      } else if (this.state.liveSnap && res) {
        this.state.liveSnap.pause_for_human = Boolean(res.pause_for_human);
        this.state.liveSnap.awaiting_human = Boolean(res.awaiting_human);
        this.refreshHUD();
      }
      this.toast(on ? 'Turn-Gated Play ENABLED (pauses every morning for human seats)' : 'Turn-Gated Play OFF', 'info');
    } catch (err) {
      this.toast(err.message, 'warn');
    }
  }

  async endTurn() {
    sfx.order();
    try {
      const snap = await apiJson('/api/live/end-turn', { method: 'POST', body: '{}' });
      this._applyLiveSnapshot(snap, true);
    } catch (err) {
      this.toast(err.message, 'warn');
    }
  }

  async startLive(cfg) {
    sfx.order();
    this.toast(`Deploying ${cfg.world_kind} (seed ${cfg.seed}, ${cfg.people} beings)...`, 'info');
    try {
      await apiJson('/api/tail/stop', { method: 'POST', body: '{}' }).catch(() => {});
      const snap = await apiJson('/api/live/start', {
        method: 'POST',
        body: JSON.stringify(cfg),
      });
      this.state.mode = 'live';
      this.state.playing = false;
      this.state.liveScorecard = null;
      this.state.selection = null;
      const sz = snap?.terrain?.size || cfg.size || 64;
      this.state.missionTitle = `${String(cfg.world_kind).toUpperCase()} · ${sz}×${sz} · ${cfg.people}P`;
      this._seenIncidentIds.clear();
      this._applyLiveSnapshot(snap, false);
      this.toast(`Live world deployed (${sz}×${sz} = ${(sz * sz).toLocaleString()} sectors, ${cfg.people} beings)`, 'ok');
    } catch (err) {
      this.toast(`Deploy failed: ${err.message}`, 'warn');
    }
  }

  async loadRecording(id) {
    sfx.click();
    this.toast(`Loading recording ${id}...`, 'info');
    try {
      await apiJson('/api/live/pause', { method: 'POST', body: '{}' }).catch(() => {});
      await apiJson('/api/tail/stop', { method: 'POST', body: '{}' }).catch(() => {});
      const rec = await apiJson(`/api/recording?id=${encodeURIComponent(id)}`);
      this.state.mode = 'recorded';
      this.state.playing = false;
      this.state.replayPlaying = false;
      this.state.recording = rec;
      this.state.replayIdx = Math.max(0, (rec.frames?.length || 1) - 1);
      this.state.selection = null;
      this.state.missionTitle = `REPLAY · ${rec.name || id}`;
      this.refreshHUD();
      this.toast(`Loaded ${rec.name || id} (${rec.frames?.length || 0} days)`, 'ok');
    } catch (err) {
      this.toast(`Load failed: ${err.message}`, 'warn');
    }
  }

  async startTail(opts) {
    sfx.order();
    this.toast('Starting live LLM run tailer...', 'info');
    try {
      await apiJson('/api/live/pause', { method: 'POST', body: '{}' }).catch(() => {});
      const res = await apiJson('/api/tail/start', {
        method: 'POST',
        body: JSON.stringify(opts),
      });
      this.state.mode = 'tail';
      this.state.playing = false;
      this.state.costLedger = res.cost_ledger || null;
      this.state.missionTitle = `TAIL · ${opts.id || opts.path}`;
      this.refreshHUD();
      this.toast(`Tailing ${res.path} (Day ${res.day})`, 'ok');
    } catch (err) {
      this.toast(`Tail failed: ${err.message}`, 'warn');
    }
  }

  async stopTail() {
    sfx.click();
    await apiJson('/api/tail/stop', { method: 'POST', body: '{}' }).catch(() => {});
    this.state.mode = 'live';
    this.state.missionTitle = 'BARE HANDS · LIVE';
    this.refreshHUD();
    this.toast('Stopped live run tailer', 'info');
  }

  replayStep(delta) {
    if (!this.state.recording?.frames?.length) return;
    sfx.click();
    const max = this.state.recording.frames.length - 1;
    this.state.replayIdx = Math.max(0, Math.min(max, this.state.replayIdx + delta));
    this.refreshHUD();
  }

  replaySeek(idx) {
    if (!this.state.recording?.frames?.length) return;
    const max = this.state.recording.frames.length - 1;
    this.state.replayIdx = Math.max(0, Math.min(max, idx));
    this.refreshHUD();
  }

  async fetchLiveScorecard() {
    sfx.click();
    this.state.loadingScorecard = true;
    this.refreshHUD();
    try {
      this.state.liveScorecard = await apiJson('/api/live/scorecard');
      this.toast('Live Institutions v2 Scorecard updated', 'ok');
    } catch (err) {
      this.toast(`Scorecard error: ${err.message}`, 'warn');
    } finally {
      this.state.loadingScorecard = false;
      this.refreshHUD();
    }
  }

  async applyWorldShock(kind, params) {
    sfx.alert();
    try {
      const res = await apiJson('/api/intervene/world', {
        method: 'POST',
        body: JSON.stringify({ kind, params }),
      });
      this._applyLiveSnapshot(res.snapshot || res, true);
      this.toast(res.result || `World shock applied: ${kind}`, 'ok');
    } catch (err) {
      this.toast(`Shock failed: ${err.message}`, 'warn');
    }
  }

  async exportSnapshot() {
    sfx.order();
    try {
      const res = await apiJson('/api/intervene/export', { method: 'POST', body: '{}' });
      this.state.lastExportMsg = `Saved: ${res.path || 'exported'}`;
      this.toast('Live world snapshot exported!', 'ok');
      this.refreshHUD();
    } catch (err) {
      this.toast(`Export failed: ${err.message}`, 'warn');
    }
  }

  _startLoop() {
    let last = performance.now();
    const tick = (now) => {
      const dt = Math.min(0.08, (now - last) / 1000);
      last = now;
      const nowSec = now / 1000;

      // Replay auto-advance
      if (this.state.mode === 'recorded' && this.state.replayPlaying && this.state.recording?.frames?.length) {
        this._replayTimer += dt;
        if (this._replayTimer >= 0.75 / Math.max(1, this.state.speed)) {
          this._replayTimer = 0;
          if (this.state.replayIdx < this.state.recording.frames.length - 1) {
            this.replayStep(1);
          } else {
            this.state.replayPlaying = false;
            this.refreshHUD();
          }
        }
      }

      const snap = this.currentFrame;
      this.planet.render(dt, nowSec, snap, this.state.selection);
      this.hud.renderMinimap(this.planet, snap, nowSec);
      // Periodically keep altitude & view button live while zooming smoothly
      if (Math.floor(nowSec * 6) !== this._lastHudTick) {
        this._lastHudTick = Math.floor(nowSec * 6);
        this.hud.renderTopBar(this.hudState);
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
