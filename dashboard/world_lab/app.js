// WORLD LAB · Main Application Controller
// Connects SSE (/api/events), live/replay/tail state, 3D Geoscape renderer,
// VFX, retro audio, hotkeys, and the X-COM × StarCraft HUD.

import { sprites } from './sprites.js';
import { TacticalFX } from './fx.js';
import { WorldGlobeRenderer } from './globe.js';
import { SC2SceneEngine } from './sc2_scene.js';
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
    this.glCanvas = document.getElementById('wl-gl');
    this.sc2Canvas = document.getElementById('wl-sc2');
    this.canvas = document.getElementById('wl-canvas');
    this.fx = new TacticalFX();
    this.globe = new WorldGlobeRenderer(this.canvas, sprites, this.fx, this.glCanvas);
    this.sc2 = new SC2SceneEngine(this.sc2Canvas, this.canvas);
    this.inSC2 = false;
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
      viewMode: 'globe',
      autoSpin: true,
      layers: this.globe.layers,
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
      viewMode: this.inSC2 ? 'sc2' : this.globe.viewMode,
      altitudeLabel: this.inSC2 ? this.sc2.getAltitudeLabel() : this.globe.getAltitudeLabel(),
      autoSpin: this.globe.autoSpin,
      layers: this.globe.layers,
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
      this.fx.diffSnapshots(prev, snap);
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

  enterSC2Ground(gx, gy, dist = 32) {
    if (!this.sc2.ready) {
      this.globe.diveTo(gx, gy, 6.2);
      this.refreshHUD();
      return;
    }
    this.inSC2 = true;
    this.sc2.active = true;
    this.sc2Canvas.classList.add('active');
    if (this.glCanvas) this.glCanvas.style.display = 'none';
    const snap = this.currentFrame;
    if (snap?.terrain?.size) this.sc2.worldSize = snap.terrain.size;
    this.sc2.syncSnapshot(snap, this.globe.layers);
    this.sc2.focusOnGrid(gx, gy, dist);
    this.refreshHUD();
  }

  exitSC2ToOrbit(orbitZoom = 1.05) {
    this.inSC2 = false;
    this.sc2.active = false;
    this.sc2Canvas.classList.remove('active');
    if (this.glCanvas) this.glCanvas.style.display = 'block';
    this.globe.returnToOrbit();
    this.globe.zoom = orbitZoom;
    this.refreshHUD();
  }

  _bindStaticUI() {
    document.getElementById('btn-view-mode')?.addEventListener('click', () => {
      sfx.click();
      if (!this.inSC2) {
        const tgt = this._getSelectionCoords();
        this.enterSC2Ground(tgt.x, tgt.y, 30);
        this.toast('SC2 3D Ground View · Drag pan · Right-drag / Q-E orbit · WASD move', 'info');
      } else {
        this.exitSC2ToOrbit(1.05);
      }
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
        if (k === 'spin') this.globe.autoSpin = !this.globe.autoSpin;
        else this.globe.layers[k] = !this.globe.layers[k];
        this.refreshHUD();
      });
    });

    document.getElementById('btn-zoom-in')?.addEventListener('click', () => {
      sfx.click();
      this._applyZoom(1.32);
    });
    document.getElementById('btn-zoom-out')?.addEventListener('click', () => {
      sfx.click();
      this._applyZoom(1 / 1.32);
    });
    document.getElementById('btn-zoom-reset')?.addEventListener('click', () => {
      sfx.click();
      if (this.inSC2) {
        this.exitSC2ToOrbit(1.05);
      } else {
        this.globe.returnToOrbit();
      }
      this.globe.rotLat = 0.24;
      this.globe.targetLon = null;
      this.globe.targetLat = null;
      this.refreshHUD();
    });
  }

  _bindCanvas() {
    const c = this.canvas;
    c.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      if (!this.inSC2) {
        this._handleMoveOrderAtPointer(e);
      }
    });

    c.addEventListener('pointerdown', (e) => {
      if (e.button === 2) {
        if (this.inSC2) {
          this._rightDragging = true;
          this._rightMoved = false;
          this._dragLast = { x: e.clientX, y: e.clientY };
          c.setPointerCapture(e.pointerId);
        }
        return;
      }
      this._isDragging = true;
      this._dragMoved = false;
      this._dragLast = { x: e.clientX, y: e.clientY };
      this.globe.targetLon = null;
      this.globe.targetLat = null;
      this.globe.velLon = 0;
      this.globe.velLat = 0;
      c.setPointerCapture(e.pointerId);
    });

    c.addEventListener('pointermove', (e) => {
      if (this._rightDragging && this.inSC2) {
        const dx = e.clientX - this._dragLast.x;
        const dy = e.clientY - this._dragLast.y;
        if (Math.hypot(dx, dy) > 3) this._rightMoved = true;
        this._dragLast = { x: e.clientX, y: e.clientY };
        this.sc2.orbitDelta(dx, dy);
        return;
      }
      if (!this._isDragging) return;
      const dx = e.clientX - this._dragLast.x;
      const dy = e.clientY - this._dragLast.y;
      if (Math.hypot(dx, dy) > 3) this._dragMoved = true;
      this._dragLast = { x: e.clientX, y: e.clientY };
      if (this.inSC2) {
        this.sc2.panScreenDelta(dx, dy);
      } else if (this.globe.viewMode === 'globe') {
        const sens = 0.0056 / Math.max(0.7, this.globe.zoom * 0.75);
        this.globe.rotLon += dx * sens;
        this.globe.rotLat = Math.max(-1.12, Math.min(1.12, this.globe.rotLat - dy * sens));
        this.globe.velLon = dx * sens * 14;
        this.globe.velLat = -dy * sens * 14;
        this.globe.autoSpin = false;
      } else {
        this.globe.flatPanX += dx;
        this.globe.flatPanY += dy;
      }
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
        } else if (this.inSC2) {
          const hit = this.sc2.raycastScreen(e.clientX, e.clientY);
          if (hit) this.selectEntity(hit, false);
        } else {
          const rect = c.getBoundingClientRect();
          const hit = this.globe.hitTest(e.clientX - rect.left, e.clientY - rect.top);
          if (hit) this.selectEntity(hit, false);
        }
      }
    });

    c.addEventListener('dblclick', (e) => {
      if (this.inSC2) {
        const hit = this.sc2.raycastScreen(e.clientX, e.clientY);
        if (hit) {
          this.selectEntity(hit, true);
          this.sc2.camDist = Math.max(12, this.sc2.camDist * 0.7);
        }
        return;
      }
      const rect = c.getBoundingClientRect();
      const hit = this.globe.hitTest(e.clientX - rect.left, e.clientY - rect.top);
      if (hit) {
        this.selectEntity(hit, false);
        const tgt = this._getSelectionCoords();
        sfx.order();
        this.enterSC2Ground(tgt.x, tgt.y, 26);
        this.toast(`SC2 3D Orbital Dive → Sector (${tgt.x},${tgt.y})`, 'info');
      }
    });

    c.addEventListener('wheel', (e) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.15 : 0.87;
      const rect = c.getBoundingClientRect();
      const tile = this.inSC2
        ? this.sc2.screenToGrid(e.clientX, e.clientY)
        : this.globe.screenToGrid(e.clientX - rect.left, e.clientY - rect.top);
      this._applyZoom(factor, tile);
    }, { passive: false });
  }

  _getSelectionCoords() {
    const snap = this.currentFrame;
    const sel = this.state.selection;
    const mid = Math.floor((snap?.terrain?.size || 64) / 2);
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

  _applyZoom(factor, focusTile = null) {
    if (this.inSC2) {
      const nextDist = this.sc2.camDist / factor;
      if (nextDist > 122) {
        this.exitSC2ToOrbit(1.65);
        return;
      }
      this.sc2.camDist = Math.max(10, Math.min(122, nextDist));
      this.hud.renderTopBar(this.hudState);
      return;
    }
    if (this.globe.viewMode === 'globe') {
      const next = this.globe.zoom * factor;
      if (next > 2.55) {
        const tgt = focusTile || this._getSelectionCoords();
        this.enterSC2Ground(tgt.x, tgt.y, 44);
        return;
      }
      this.globe.zoom = Math.max(0.72, next);
    } else {
      const next = this.globe.zoom * factor;
      if (next < 1.25) {
        this.globe.returnToOrbit();
        this.globe.zoom = 1.65;
        this.refreshHUD();
        return;
      }
      const prevZoom = this.globe.zoom;
      this.globe.zoom = Math.min(20.0, next);
      const ratio = this.globe.zoom / Math.max(0.1, prevZoom);
      this.globe.flatPanX *= ratio;
      this.globe.flatPanY *= ratio;
    }
    this.hud.renderTopBar(this.hudState);
  }

  _bindMinimap() {
    const mm = document.getElementById('wl-minimap');
    if (!mm) return;
    let dragging = false;
    const slewFromEv = (e) => {
      const rect = mm.getBoundingClientRect();
      const u = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
      const v = Math.max(0.06, Math.min(0.94, (e.clientY - rect.top) / rect.height));
      if (this.inSC2) {
        const sz = this.sc2.worldSize || 200;
        const gx = Math.floor(u * sz);
        const gy = Math.floor(Math.max(0, Math.min(1, (v - 0.11) / 0.78)) * sz);
        this.sc2.focusOnGrid(gx, gy);
      } else {
        this.globe.targetLon = -((u - 0.5) * Math.PI * 2);
        this.globe.targetLat = (0.5 - v) * Math.PI;
        this.globe.autoSpin = false;
      }
    };
    mm.addEventListener('pointerdown', (e) => { dragging = true; slewFromEv(e); sfx.click(); });
    mm.addEventListener('pointermove', (e) => { if (dragging) slewFromEv(e); });
    window.addEventListener('pointerup', () => { dragging = false; });
  }

  _bindHotkeys() {
    window.addEventListener('keyup', (e) => {
      this.sc2.keys.delete(e.key.toLowerCase());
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
      if (this.inSC2 && ['w', 'a', 's', 'd', 'q', 'e', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(k)) {
        this.sc2.keys.add(k);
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
    const rect = this.canvas.getBoundingClientRect();
    const tile = this.inSC2
      ? this.sc2.screenToGrid(e.clientX, e.clientY)
      : this.globe.screenToGrid(e.clientX - rect.left, e.clientY - rect.top);
    if (!tile) return;
    const agentName = this.state.selection.id;
    this.hud.moveArmed = false;
    if (this.inSC2) this.sc2.addMoveBeacon(tile.x, tile.y);
    else this.fx.addMovePing(tile.x, tile.y, '#4ef57b');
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
    if (this.inSC2) this.sc2.focusOnGrid(gx, gy);
    else this.globe.slewTo(gx, gy);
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
      if (agent) {
        this.fx.addCallout(agent.x, agent.y, `${String(action.do || 'ACT').toUpperCase()} ✓`, '#4ef57b');
      }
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
      this.fx.clear();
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
      this.fx.clear();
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
    const prev = this.currentFrame;
    this.state.replayIdx = Math.max(0, Math.min(max, this.state.replayIdx + delta));
    const next = this.currentFrame;
    if (prev && next) this.fx.diffSnapshots(prev, next);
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
      if (this.inSC2 && this.sc2.ready) {
        this.sc2.render(dt, nowSec, snap, this.state.selection, this.globe.layers);
      } else {
        this.globe.stepCamera(dt, this._isDragging);
        this.fx.update(dt, snap);
        this.globe.render(snap, this.state.selection, nowSec);
      }
      this.hud.renderMinimap(this.globe, snap, nowSec, this.inSC2 ? this.sc2 : null);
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
