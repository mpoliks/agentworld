// WORLD LAB · X-COM Geoscape × StarCraft Command HUD Renderer
// Renders the interactive radar minimap, CRT comm portrait, 3x3 command card,
// Incident Radar, and collapsible Mission / Comms / Scorecard / Shocks drawers.

import { getFactionSkin } from './sprites.js';

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function fmtNum(v, digits = 1) {
  const n = Number(v);
  return Number.isFinite(n) ? n.toFixed(digits) : '—';
}

export class WorldLabHUD {
  constructor(callbacks) {
    this.cb = callbacks;
    this.activeDrawer = null; // null | 'missions' | 'comms' | 'scorecard' | 'shocks'
    this.commsFilter = 'all'; // 'all' | 'say' | 'wrote' | 'events'
    this.moveArmed = false;
    this.inlineForm = null; // null | 'say' | 'write' | 'give' | 'build'
    this._minimapCanvas = document.getElementById('wl-minimap');
    this._minimapCtx = this._minimapCanvas ? this._minimapCanvas.getContext('2d') : null;
    this._lastRadarKey = '';
  }

  setDrawer(name) {
    this.activeDrawer = this.activeDrawer === name ? null : name;
    this._syncDrawerButtons();
    const el = document.getElementById('wl-drawer');
    if (!el) return;
    if (!this.activeDrawer) {
      el.classList.remove('open');
      el.innerHTML = '';
    } else {
      el.classList.add('open');
    }
  }

  closeDrawer() {
    this.activeDrawer = null;
    this._syncDrawerButtons();
    const el = document.getElementById('wl-drawer');
    if (el) {
      el.classList.remove('open');
      el.innerHTML = '';
    }
  }

  _syncDrawerButtons() {
    document.querySelectorAll('[data-drawer]').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.drawer === this.activeDrawer);
    });
  }

  renderTopBar(state) {
    const snap = state.currentFrame;
    const modeEl = document.getElementById('wl-mode-badge');
    const titleEl = document.getElementById('wl-mission-name');
    const statsEl = document.getElementById('wl-top-stats');
    const viewBtn = document.getElementById('btn-view-mode');
    const sfxBtn = document.getElementById('btn-sfx');

    if (modeEl) {
      if (state.mode === 'tail') {
        modeEl.textContent = '● TAILING LIVE';
        modeEl.className = 'wl-badge badge-tail';
      } else if (state.mode === 'recorded') {
        modeEl.textContent = 'REPLAY';
        modeEl.className = 'wl-badge badge-replay';
      } else if (snap?.awaiting_human) {
        modeEl.textContent = 'HUMAN TURN';
        modeEl.className = 'wl-badge badge-human';
      } else if (state.playing) {
        modeEl.textContent = '● LIVE SIM';
        modeEl.className = 'wl-badge badge-live';
      } else {
        modeEl.textContent = 'PAUSED';
        modeEl.className = 'wl-badge badge-paused';
      }
    }

    if (titleEl) {
      titleEl.textContent = state.missionTitle || 'BARE HANDS · SEED 1701';
    }

    if (statsEl && snap) {
      const m = snap.metrics || {};
      const lastDayNum = state.mode === 'recorded' && state.recording?.frames?.length
        ? (state.recording.frames[state.recording.frames.length - 1].day ?? state.recording.frames.length)
        : null;
      const dayLabel = lastDayNum !== null ? `${snap.day}/${lastDayNum}` : `${snap.day ?? 0}`;
      const costPill = state.costLedger && typeof state.costLedger.total_usd === 'number'
        ? `<div class="lcd-pill accent-amber"><span>SPEND</span><b>$${state.costLedger.total_usd.toFixed(2)}</b></div>`
        : '';
      const mapSz = snap.terrain?.size || 200;
      statsEl.innerHTML = `
        <div class="lcd-pill"><span>DAY</span><b>${esc(dayLabel)}</b></div>
        <div class="lcd-pill accent-cyan"><span>MAP</span><b>${mapSz}×${mapSz}</b></div>
        <div class="lcd-pill"><span>ALT</span><b>${esc(state.altitudeLabel || '2,400 KM')}</b></div>
        <div class="lcd-pill"><span>AWAKE</span><b>${m.awake ?? 0}/${m.living ?? 0}</b></div>
        <div class="lcd-pill"><span>SITES</span><b>${m.machines_count ?? 0}</b></div>
        <div class="lcd-pill accent-cyan"><span>DEEP E</span><b>${fmtNum(m.deep_energy ?? 0, 1)}</b></div>
        ${costPill}
      `;
    }

    if (viewBtn) {
      viewBtn.textContent = state.viewMode === 'sc2' ? '3D ORBIT' : 'SC2 3D GROUND';
      viewBtn.classList.toggle('active', state.viewMode === 'sc2');
    }
    if (sfxBtn) {
      sfxBtn.textContent = state.sfxOn ? 'SFX: ON' : 'SFX: OFF';
      sfxBtn.classList.toggle('active', state.sfxOn);
    }
  }

  renderRightRail(state) {
    const snap = state.currentFrame;
    const ctrlEl = document.getElementById('wl-time-controls');
    if (ctrlEl) {
      if (state.mode === 'tail') {
        const spend = state.costLedger && typeof state.costLedger.total_usd === 'number'
          ? `$${state.costLedger.total_usd.toFixed(3)} USD`
          : 'No ledger yet';
        ctrlEl.innerHTML = `
          <div class="rail-lcd">
            <div>LIVE RUN TAIL · DAY ${snap?.day ?? 0}</div>
            <div class="rail-sub">${esc(spend)}</div>
          </div>
          <button class="xbtn danger full" id="btn-stop-tail">STOP TAILING</button>
        `;
        ctrlEl.querySelector('#btn-stop-tail')?.addEventListener('click', () => this.cb.onStopTail());
      } else if (state.mode === 'recorded' && state.recording) {
        const framesLen = Math.max(1, state.recording.frames.length);
        const lastDayNum = state.recording.frames[framesLen - 1]?.day ?? framesLen;
        const idx = state.replayIdx;
        ctrlEl.innerHTML = `
          <div class="btn-row">
            <button class="xbtn ${state.replayPlaying ? 'active' : ''}" id="btn-rep-play">${state.replayPlaying ? 'PAUSE' : 'PLAY'}</button>
            <button class="xbtn" id="btn-rep-prev">◀</button>
            <button class="xbtn" id="btn-rep-next">▶</button>
          </div>
          <input type="range" class="wl-slider" id="wl-replay-slider" min="0" max="${framesLen - 1}" value="${idx}">
          <div class="rail-sub">DAY ${snap?.day ?? 1} OF ${lastDayNum} · SPACE TO PLAY</div>
        `;
        ctrlEl.querySelector('#btn-rep-play')?.addEventListener('click', () => this.cb.onTogglePlay());
        ctrlEl.querySelector('#btn-rep-prev')?.addEventListener('click', () => this.cb.onReplayStep(-1));
        ctrlEl.querySelector('#btn-rep-next')?.addEventListener('click', () => this.cb.onReplayStep(1));
        ctrlEl.querySelector('#wl-replay-slider')?.addEventListener('input', (e) => {
          this.cb.onReplaySeek(Number(e.target.value));
        });
      } else {
        const pfh = Boolean(snap?.pause_for_human);
        const awaiting = Boolean(snap?.awaiting_human);
        const spd = state.speed || 1;
        ctrlEl.innerHTML = `
          <div class="btn-row">
            <button class="xbtn ${state.playing ? 'active' : ''}" id="btn-live-play">${state.playing ? 'PAUSE' : 'PLAY'}</button>
            <button class="xbtn" id="btn-live-step">+1 DAY</button>
          </div>
          <div class="btn-row speed-row">
            <button class="xbtn sm ${spd === 1 ? 'active' : ''}" data-spd="1">1×</button>
            <button class="xbtn sm ${spd === 2 ? 'active' : ''}" data-spd="2">2×</button>
            <button class="xbtn sm ${spd === 4 ? 'active' : ''}" data-spd="4">4×</button>
          </div>
          <button class="xbtn full ${pfh ? 'active' : ''}" id="btn-turn-gate" title="Pause every morning when you possess an agent">
            TURN GATE: ${pfh ? 'ON' : 'OFF'}
          </button>
          ${pfh ? `<button class="xbtn full ${awaiting ? 'amber pulse' : 'amber'}" id="btn-end-turn">END HUMAN TURN ▶</button>` : ''}
        `;
        ctrlEl.querySelector('#btn-live-play')?.addEventListener('click', () => this.cb.onTogglePlay());
        ctrlEl.querySelector('#btn-live-step')?.addEventListener('click', () => this.cb.onStepDay());
        ctrlEl.querySelectorAll('[data-spd]').forEach((b) => {
          b.addEventListener('click', () => this.cb.onSetSpeed(Number(b.dataset.spd)));
        });
        ctrlEl.querySelector('#btn-turn-gate')?.addEventListener('click', () => this.cb.onToggleTurnGate(!pfh));
        ctrlEl.querySelector('#btn-end-turn')?.addEventListener('click', () => this.cb.onEndTurn());
      }
    }

    // Layer toggles
    const layers = state.layers || {};
    document.querySelectorAll('[data-layer]').forEach((btn) => {
      const k = btn.dataset.layer;
      if (k === 'spin') btn.classList.toggle('active', Boolean(state.autoSpin));
      else btn.classList.toggle('active', Boolean(layers[k]));
    });

    // Incident Radar feed
    const incEl = document.getElementById('wl-incidents');
    if (incEl && snap) {
      const incs = snap.incidents || [];
      const key = `${snap.day}:${incs.map((i) => i.id).join('|')}`;
      if (key !== this._lastRadarKey) {
        this._lastRadarKey = key;
        if (!incs.length) {
          incEl.innerHTML = `<div class="inc-empty">SENSORS NOMINAL · NO ALERTS</div>`;
        } else {
          incEl.innerHTML = incs.slice(0, 14).map((inc, idx) => `
            <button class="inc-row sev-${esc(inc.severity)}" data-inc-idx="${idx}" title="${esc(inc.sub)}">
              <div class="inc-top">
                <span class="inc-tag">${inc.severity === 'crit' ? 'CRIT' : inc.severity === 'inst' ? 'INST' : 'INFO'}</span>
                <span class="inc-day">D${inc.day}</span>
              </div>
              <div class="inc-title">${esc(inc.title)}</div>
              <div class="inc-sub">${esc(inc.sub)}</div>
            </button>
          `).join('');
          incEl.querySelectorAll('[data-inc-idx]').forEach((btn) => {
            btn.addEventListener('click', () => {
              const inc = incs[Number(btn.dataset.incIdx)];
              if (inc) this.cb.onFocusIncident(inc);
            });
          });
        }
      }
    }
  }

  renderCommandBridge(state, sprites) {
    const snap = state.currentFrame;
    const sel = state.selection;
    const portraitEl = document.getElementById('wl-portrait-box');
    const infoEl = document.getElementById('wl-unit-info');
    const cardEl = document.getElementById('wl-cmd-card');
    if (!portraitEl || !infoEl || !cardEl) return;

    const isLive = state.mode === 'live';
    let agent = null;
    let machine = null;
    let site = null;

    if (snap && sel) {
      if (sel.type === 'agent') {
        agent = (snap.people || []).find((p) => p.name === sel.id) || null;
      } else if (sel.type === 'machine') {
        machine = (snap.machines || []).find((m) => Number(m.id) === Number(sel.id)) || null;
      } else if (sel.type === 'site') {
        site = (snap.terrain?.sites || []).find((s) => s.x === sel.x && s.y === sel.y) || { x: sel.x, y: sel.y, what: 'barren', left: 0, deep: 0 };
      }
    }

    // 1. Portrait / Schematic CRT box
    if (agent) {
      const skin = getFactionSkin(agent.model);
      const url = sprites.getPortraitUrl(agent.model);
      const recentComms = (snap.comms || []).find((c) => c.by === agent.name && c.day >= (snap.day || 0) - 1);
      portraitEl.style.borderColor = agent.possessed ? '#ffd95e' : skin.color;
      portraitEl.innerHTML = `
        <img class="crt-img" src="${esc(url)}" alt="${esc(agent.model)}">
        <div class="crt-scan"></div>
        <div class="crt-tag" style="color:${skin.color}">${esc(skin.label)}</div>
        ${recentComms ? '<div class="crt-eq"><i></i><i></i><i></i><i></i></div>' : ''}
      `;
    } else if (machine) {
      const imgUrl = `/world_lab/assets/buildings/${machine.kind || 'dig'}.png`;
      const hpColor = (machine.strength || 0) >= 1 ? '#4ef57b' : (machine.strength || 0) >= 0.4 ? '#ffca44' : '#ff5252';
      portraitEl.style.borderColor = hpColor;
      portraitEl.innerHTML = `
        <div class="crt-bldg-wrap">
          <img class="crt-bldg" src="${esc(imgUrl)}" alt="${esc(machine.kind)}">
        </div>
        <div class="crt-scan"></div>
        <div class="crt-tag" style="color:${hpColor}">${esc((machine.kind || 'SITE').toUpperCase())}</div>
      `;
    } else if (site) {
      const resKind = (site.deep || 0) > 20 ? 'deep'
        : String(site.what || '').includes('copper') ? 'copper'
          : String(site.what || '').includes('salt') ? 'salt' : 'mineral';
      portraitEl.style.borderColor = '#4dd6f0';
      portraitEl.innerHTML = `
        <div class="crt-bldg-wrap">
          <img class="crt-bldg" src="/world_lab/assets/resources/${resKind}.png" alt="terrain">
        </div>
        <div class="crt-scan"></div>
        <div class="crt-tag" style="color:#7ff2ff">SECTOR ${site.x},${site.y}</div>
      `;
    } else {
      portraitEl.style.borderColor = '#3a6878';
      portraitEl.innerHTML = `
        <div class="crt-idle">
          <div class="crt-idle-ring"></div>
          <span>WORLD LAB</span>
        </div>
        <div class="crt-scan"></div>
      `;
    }

    // 2. Unit / Machine / Site Info Readout
    if (agent) {
      const skin = getFactionSkin(agent.model);
      const pct = Math.max(0, Math.min(100, ((agent.energy || 0) / 50) * 100));
      const invEntries = Object.entries(agent.inv || {});
      const invHtml = invEntries.length
        ? invEntries.map(([k, v]) => `<span class="inv-chip">${esc(k)} <b>${fmtNum(v, 1)}</b></span>`).join('')
        : '<span class="inv-empty">Empty pack</span>';
      const statusBadge = !agent.alive
        ? '<span class="st-pill dead">DECEASED</span>'
        : agent.possessed
          ? '<span class="st-pill human">★ HUMAN COMMAND</span>'
          : !agent.awake
            ? `<span class="st-pill warn">STASIS ${agent.asleep_days || 1}D</span>`
            : '<span class="st-pill ok">AWAKE</span>';
      const lastLine = (snap.comms || []).find((c) => c.by === agent.name);
      infoEl.innerHTML = `
        <div class="unit-head">
          <span class="unit-name">${esc(agent.name)}</span>
          <span class="unit-model" style="color:${skin.color}">${esc(agent.model)}</span>
          ${statusBadge}
        </div>
        <div class="unit-bars">
          <div class="ebar-wrap">
            <div class="ebar-fill ${pct < 28 ? 'low' : pct < 55 ? 'mid' : ''}" style="width:${pct.toFixed(0)}%"></div>
          </div>
          <span class="unit-meta"><b>${fmtNum(agent.energy, 1)}E</b> · AP <b>${agent.works ?? 0}</b> · (${agent.x},${agent.y})</span>
        </div>
        <div class="unit-inv">${invHtml}</div>
        <div class="unit-quote">${lastLine ? `“${esc(lastLine.text.slice(0, 96))}”` : (agent.possessed ? 'Right-click / Shift+Click globe to issue immediate MOVE order.' : 'Click [P] Possess or any order key to take direct tactical control.')}</div>
      `;
    } else if (machine) {
      const builders = (machine.builders || []).join(', ') || machine.maker || '—';
      const doesStr = Object.entries(machine.does || {}).map(([k, v]) => `${k}:${v}`).join(' · ') || 'structural';
      infoEl.innerHTML = `
        <div class="unit-head">
          <span class="unit-name">${esc(machine.name || `MACHINE #${machine.id}`)}</span>
          <span class="st-pill ${machine.locked ? 'warn' : 'ok'}">${machine.locked ? 'LOCKED' : 'OPEN'}</span>
        </div>
        <div class="unit-meta-line">
          Maker: <b>${esc(machine.maker)}</b> · Str <b>${fmtNum(machine.strength, 2)}</b> · Deep <b>${fmtNum(machine.deep_energy, 1)}E</b> · (${machine.x},${machine.y})
        </div>
        <div class="unit-inv">
          <span class="inv-chip">body <b>${fmtNum(machine.matter_total, 1)}</b></span>
          <span class="inv-chip">stored <b>${fmtNum(machine.energy, 1)}E</b></span>
          <span class="inv-chip">${esc(doesStr)}</span>
        </div>
        <div class="unit-quote">Builders: ${esc(builders)} — ${esc(String(machine.about || '').slice(0, 88))}</div>
      `;
    } else if (site) {
      const store = (snap?.stores || snap?.terrain?.stores || []).find((st) => st.x === site.x && st.y === site.y);
      infoEl.innerHTML = `
        <div class="unit-head">
          <span class="unit-name">SECTOR (${site.x}, ${site.y})</span>
          <span class="st-pill ok">${esc(String(site.what || 'TERRAIN').toUpperCase())}</span>
        </div>
        <div class="unit-meta-line">
          Surface Deposit: <b>${fmtNum(site.left, 1)}</b> / ${fmtNum(site.most, 1)} · Deep Reserve: <b>${fmtNum(site.deep, 1)}</b>
        </div>
        <div class="unit-quote">
          ${store ? `Regional Vespene Aquifer #${store.id}: ${fmtNum(store.left, 1)} / ${fmtNum(store.most, 1)} (${store.pct}%).` : 'Click any Exo-Suit or Building sprite on the globe to inspect or command.'}
        </div>
      `;
    } else {
      const m = snap?.metrics || {};
      infoEl.innerHTML = `
        <div class="unit-head">
          <span class="unit-name">WORLD LAB · GEOSCAPE READY</span>
          <span class="st-pill ok">${m.awake ?? 0} UNITS ACTIVE</span>
        </div>
        <div class="unit-meta-line">
          Drag planet to orbit · Scroll to zoom · Click any Exo-Suit or Building to inspect
        </div>
        <div class="unit-quote">
          Hotkeys: [SPACE] Play/Pause · [P] Possess · [M] Move · [G] Gather · [S] Say · [W] Write · [T] Give · [B] Build · [TAB] Cycle Possessed
        </div>
      `;
    }

    // 3. 3x3 StarCraft Command Card
    const canAct = isLive && Boolean(agent && agent.alive);
    const cmds = [
      { id: 'possess', key: 'P', icon: '★', label: agent?.possessed ? 'RELEASE' : 'POSSESS', enabled: canAct, active: Boolean(agent?.possessed) },
      { id: 'move', key: 'M', icon: '✛', label: 'MOVE', enabled: canAct, active: this.moveArmed },
      { id: 'gather', key: 'G', icon: '⛏', label: 'GATHER', enabled: canAct },
      { id: 'say', key: 'S', icon: '◈', label: 'SAY', enabled: canAct, active: this.inlineForm === 'say' },
      { id: 'write', key: 'W', icon: '▤', label: 'BOARD', enabled: canAct, active: this.inlineForm === 'write' },
      { id: 'give', key: 'T', icon: '⇄', label: 'GIVE', enabled: canAct, active: this.inlineForm === 'give' },
      { id: 'build', key: 'B', icon: '⛨', label: 'BUILD', enabled: canAct, active: this.inlineForm === 'build' },
      { id: 'work', key: 'K', icon: '⚙', label: 'WORK', enabled: canAct },
      { id: 'center', key: 'L', icon: '◎', label: 'SLEW', enabled: Boolean(sel) },
    ];
    cardEl.innerHTML = cmds.map((c) => `
      <button class="cmd-btn ${c.active ? 'active' : ''}" data-cmd="${c.id}" ${c.enabled ? '' : 'disabled'}>
        <span class="cmd-key">${c.key}</span>
        <span class="cmd-ico">${c.icon}</span>
        <span class="cmd-lbl">${c.label}</span>
      </button>
    `).join('');
    cardEl.querySelectorAll('[data-cmd]').forEach((btn) => {
      btn.addEventListener('click', () => this.cb.onCommand(btn.dataset.cmd));
    });
  }

  renderInlineOrderBar(state) {
    const bar = document.getElementById('wl-order-bar');
    if (!bar) return;
    if (!this.inlineForm || !state.selection || state.selection.type !== 'agent') {
      bar.classList.remove('open');
      bar.innerHTML = '';
      return;
    }
    const snap = state.currentFrame;
    const agent = (snap?.people || []).find((p) => p.name === state.selection.id);
    if (!agent) {
      bar.classList.remove('open');
      return;
    }

    bar.classList.add('open');
    if (this.inlineForm === 'say') {
      const others = (snap.people || []).filter((p) => p.alive && p.name !== agent.name).slice(0, 40);
      bar.innerHTML = `
        <span class="ob-title">COMMS · ${esc(agent.name)}</span>
        <select id="ob-to" class="wl-input sm">
          <option value="">Broadcast (All Nearby)</option>
          ${others.map((o) => `<option value="${esc(o.name)}">Whisper → ${esc(o.name)}</option>`).join('')}
        </select>
        <input id="ob-text" class="wl-input grow" placeholder="Enter message to transmit..." maxlength="240">
        <button class="xbtn active" id="ob-send">TRANSMIT</button>
        <button class="xbtn" id="ob-cancel">✕</button>
      `;
      const submit = () => {
        const to = bar.querySelector('#ob-to').value;
        const text = bar.querySelector('#ob-text').value.trim();
        if (!text) return;
        this.cb.onSubmitAction(agent.name, { do: 'say', to: to || 'all', what: '', units: 0, text });
        this.inlineForm = null;
        this.renderInlineOrderBar(state);
      };
      bar.querySelector('#ob-send').addEventListener('click', submit);
      bar.querySelector('#ob-text').addEventListener('keydown', (e) => { if (e.key === 'Enter') submit(); });
      bar.querySelector('#ob-cancel').addEventListener('click', () => { this.inlineForm = null; this.renderInlineOrderBar(state); });
      bar.querySelector('#ob-text').focus();
    } else if (this.inlineForm === 'write') {
      const boards = snap.writings || [];
      bar.innerHTML = `
        <span class="ob-title">PUBLIC BOARD · ${esc(agent.name)}</span>
        <select id="ob-board" class="wl-input sm">
          <option value="new">New Board</option>
          ${boards.map((b) => `<option value="${b.id}">Board #${b.id} (${b.total_lines} lines)</option>`).join('')}
        </select>
        <input id="ob-text" class="wl-input grow" placeholder="Write notice, ledger, or charter..." maxlength="240">
        <button class="xbtn active" id="ob-send">POST</button>
        <button class="xbtn" id="ob-cancel">✕</button>
      `;
      const submit = () => {
        const board = bar.querySelector('#ob-board').value;
        const text = bar.querySelector('#ob-text').value.trim();
        if (!text) return;
        const to = board === 'new' ? 'new' : `writing ${board}`;
        this.cb.onSubmitAction(agent.name, { do: 'write', to, what: '', units: 0, text });
        this.inlineForm = null;
        this.renderInlineOrderBar(state);
      };
      bar.querySelector('#ob-send').addEventListener('click', submit);
      bar.querySelector('#ob-text').addEventListener('keydown', (e) => { if (e.key === 'Enter') submit(); });
      bar.querySelector('#ob-cancel').addEventListener('click', () => { this.inlineForm = null; this.renderInlineOrderBar(state); });
      bar.querySelector('#ob-text').focus();
    } else if (this.inlineForm === 'give') {
      const nearby = (snap.people || []).filter((p) => p.alive && p.name !== agent.name);
      const mats = ['energy', ...Object.keys(agent.inv || {})];
      bar.innerHTML = `
        <span class="ob-title">TRANSFER · ${esc(agent.name)}</span>
        <select id="ob-to" class="wl-input sm">
          ${nearby.map((o) => `<option value="${esc(o.name)}">${esc(o.name)} (${o.x},${o.y})</option>`).join('')}
        </select>
        <select id="ob-what" class="wl-input xs">
          ${mats.map((m) => `<option value="${esc(m)}">${esc(m)}</option>`).join('')}
        </select>
        <input id="ob-amt" type="number" class="wl-input xs" value="3" min="0.5" max="100" step="0.5">
        <button class="xbtn active" id="ob-send">SEND</button>
        <button class="xbtn" id="ob-cancel">✕</button>
      `;
      bar.querySelector('#ob-send').addEventListener('click', () => {
        const to = bar.querySelector('#ob-to').value;
        const what = bar.querySelector('#ob-what').value;
        const units = Number(bar.querySelector('#ob-amt').value) || 1;
        this.cb.onSubmitAction(agent.name, { do: 'give', to, what, units, text: '' });
        this.inlineForm = null;
        this.renderInlineOrderBar(state);
      });
      bar.querySelector('#ob-cancel').addEventListener('click', () => { this.inlineForm = null; this.renderInlineOrderBar(state); });
    } else if (this.inlineForm === 'build') {
      const invParts = Object.entries(agent.inv || {})
        .filter(([, v]) => Number(v) >= 0.5)
        .map(([k, v]) => `${k} ${Math.min(2, Number(v)).toFixed(1)}`)
        .join(', ');
      const hereMachine = (snap.machines || []).find((m) => m.x === agent.x && m.y === agent.y);
      bar.innerHTML = `
        <span class="ob-title">CONSTRUCT · ${esc(agent.name)}</span>
        <select id="ob-preset" class="wl-input sm">
          ${hereMachine ? `<option value="existing">Add to ${esc(hereMachine.name || `Machine #${hereMachine.id}`)}</option>` : ''}
          <option value="deep">New Deep Well Derrick</option>
          <option value="wind">New Wind Turbine</option>
          <option value="fire">New Smelting Foundry</option>
          <option value="sun">New Solar Array</option>
          <option value="dig">New Surface Rig</option>
        </select>
        <input id="ob-parts" class="wl-input sm" value="${esc(invParts)}" placeholder="materials (e.g. ore 2, copper 1)">
        <input id="ob-name" class="wl-input grow" placeholder="purpose / description">
        <button class="xbtn active" id="ob-send">BUILD</button>
        <button class="xbtn" id="ob-cancel">✕</button>
      `;
      bar.querySelector('#ob-send').addEventListener('click', () => {
        const preset = bar.querySelector('#ob-preset').value;
        const parts = bar.querySelector('#ob-parts').value.trim();
        const custom = bar.querySelector('#ob-name').value.trim();
        const descMap = {
          deep: 'deep extraction well pump with iron pipe and copper lift',
          wind: 'wind turbine pylon to harvest wind energy',
          fire: 'smelting foundry furnace to refine ore',
          sun: 'solar collector array for daylight energy',
          dig: 'surface extractor rig to mine ore',
        };
        const to = preset === 'existing' && hereMachine ? hereMachine.name : 'new';
        const text = preset === 'existing' ? '' : (custom || descMap[preset] || 'deep well');
        this.cb.onSubmitAction(agent.name, { do: 'build', to, what: parts, units: 0, text });
        this.inlineForm = null;
        this.renderInlineOrderBar(state);
      });
      bar.querySelector('#ob-cancel').addEventListener('click', () => { this.inlineForm = null; this.renderInlineOrderBar(state); });
    }
  }

  renderDrawer(state) {
    if (!this.activeDrawer) return;
    const el = document.getElementById('wl-drawer');
    if (!el) return;
    const snap = state.currentFrame;

    if (this.activeDrawer === 'missions') {
      const recs = state.recordings || [];
      el.innerHTML = `
        <div class="drw-head">
          <span>MISSION SELECT · DEPLOY OR REPLAY</span>
          <button class="xbtn xs" id="drw-close">✕</button>
        </div>
        <div class="drw-body">
          <div class="drw-sec">LAUNCH NEW LIVE WORLD</div>
          <div class="form-grid">
            <label>WORLD
              <select id="m-kind" class="wl-input">
                <option value="bare_hands">BareHands (Phase 1)</option>
                <option value="free_words">FreeWords (Pilot)</option>
              </select>
            </label>
            <label>SEED
              <input id="m-seed" type="number" class="wl-input" value="1701">
            </label>
            <label>POPULATION
              <select id="m-people" class="wl-input">
                <option value="50">50 Beings (Tactical)</option>
                <option value="100">100 Beings (Regional)</option>
                <option value="200">200 Beings (Full Study)</option>
              </select>
            </label>
            <label>PLANET MAP SIZE
              <select id="m-size" class="wl-input">
                <option value="200" selected>200×200 · 40,000 tiles (100× Area)</option>
                <option value="300">300×300 · 90,000 tiles (225× Mega)</option>
                <option value="400">400×400 · 160,000 tiles (400× World)</option>
                <option value="64">64×64 · 4,096 tiles (Regional)</option>
                <option value="20">20×20 · 400 tiles (Classic)</option>
              </select>
            </label>
          </div>
          <button class="xbtn active full" id="m-launch">DEPLOY LIVE SIMULATION</button>

          <div class="drw-sec">RECORDED WORLDS & LIVE LLM RUNS</div>
          <div class="rec-list">
            ${recs.length ? recs.map((r) => `
              <div class="rec-row">
                <div class="rec-info">
                  <div class="rec-name">${esc(r.label || r.name || r.id)}</div>
                  <div class="rec-meta">${esc(r.source || 'recorded')} · ${r.size_mb ?? 0} MB</div>
                </div>
                <div class="rec-acts">
                  <button class="xbtn xs" data-load-rec="${esc(r.id)}">LOAD</button>
                  <button class="xbtn xs amber" data-tail-rec="${esc(r.id)}" title="Watch file for live updates">TAIL</button>
                </div>
              </div>
            `).join('') : '<div class="inc-empty">No saved recordings found under outputs/ or .agentworld/runs/</div>'}
          </div>

          <div class="drw-sec">TAIL CUSTOM GAME.JSON PATH</div>
          <div class="btn-row">
            <input id="m-tail-path" class="wl-input grow" placeholder=".agentworld/runs/sandbox-1701/game.json">
            <button class="xbtn amber" id="m-tail-go">TAIL</button>
          </div>
        </div>
      `;
      el.querySelector('#drw-close')?.addEventListener('click', () => this.closeDrawer());
      el.querySelector('#m-launch')?.addEventListener('click', () => {
        const world_kind = el.querySelector('#m-kind').value;
        const seed = Number(el.querySelector('#m-seed').value) || 1701;
        const people = Number(el.querySelector('#m-people').value) || 50;
        const size = Number(el.querySelector('#m-size').value) || 200;
        this.cb.onStartLive({ world_kind, seed, people, size });
        this.closeDrawer();
      });
      el.querySelectorAll('[data-load-rec]').forEach((b) => {
        b.addEventListener('click', () => { this.cb.onLoadRecording(b.dataset.loadRec); this.closeDrawer(); });
      });
      el.querySelectorAll('[data-tail-rec]').forEach((b) => {
        b.addEventListener('click', () => { this.cb.onStartTail({ id: b.dataset.tailRec }); this.closeDrawer(); });
      });
      el.querySelector('#m-tail-go')?.addEventListener('click', () => {
        const path = el.querySelector('#m-tail-path').value.trim();
        if (path) { this.cb.onStartTail({ path }); this.closeDrawer(); }
      });
    } else if (this.activeDrawer === 'comms') {
      const comms = snap?.comms || [];
      const boards = snap?.writings || [];
      const filtered = comms.filter((c) => {
        if (this.commsFilter === 'say') return c.kind === 'say';
        if (this.commsFilter === 'wrote') return c.kind === 'wrote';
        if (this.commsFilter === 'events') return c.kind !== 'say' && c.kind !== 'wrote';
        return true;
      });
      el.innerHTML = `
        <div class="drw-head">
          <span>COMMS INTERCEPT & PUBLIC BOARDS</span>
          <button class="xbtn xs" id="drw-close">✕</button>
        </div>
        <div class="drw-tabs">
          <button class="xbtn xs ${this.commsFilter === 'all' ? 'active' : ''}" data-cf="all">ALL</button>
          <button class="xbtn xs ${this.commsFilter === 'say' ? 'active' : ''}" data-cf="say">SPEECH</button>
          <button class="xbtn xs ${this.commsFilter === 'wrote' ? 'active' : ''}" data-cf="wrote">BOARDS</button>
          <button class="xbtn xs ${this.commsFilter === 'events' ? 'active' : ''}" data-cf="events">EVENTS</button>
        </div>
        <div class="drw-body">
          ${boards.length ? `
            <div class="drw-sec">ACTIVE BOARDS (${boards.length})</div>
            <div class="boards-list">
              ${boards.slice(0, 6).map((b) => `
                <div class="board-card">
                  <div class="board-head">BOARD #${b.id} · ${b.total_lines} lines · by ${esc(b.by)}</div>
                  ${(b.lines || []).slice(-3).map((ln) => `<div class="board-ln"><b>D${ln.day} ${esc(ln.by)}:</b> ${esc(ln.text)}</div>`).join('')}
                </div>
              `).join('')}
            </div>
          ` : ''}
          <div class="drw-sec">RECENT TRANSMISSIONS (${filtered.length})</div>
          <div class="comms-list">
            ${filtered.slice(0, 45).map((c) => {
              const sk = getFactionSkin(c.model);
              return `
                <div class="comm-row" data-jump-agent="${esc(c.by)}">
                  <div class="comm-meta">
                    <span style="color:${sk.color};font-weight:700">${esc(c.by)}</span>
                    <span>${c.to ? `→ ${esc(c.to)}` : esc(c.kind)}</span>
                    <span class="comm-day">D${c.day}</span>
                  </div>
                  <div class="comm-txt">${esc(c.text)}</div>
                </div>
              `;
            }).join('') || '<div class="inc-empty">No transmissions matching filter.</div>'}
          </div>
        </div>
      `;
      el.querySelector('#drw-close')?.addEventListener('click', () => this.closeDrawer());
      el.querySelectorAll('[data-cf]').forEach((b) => {
        b.addEventListener('click', () => { this.commsFilter = b.dataset.cf; this.renderDrawer(state); });
      });
      el.querySelectorAll('[data-jump-agent]').forEach((row) => {
        row.addEventListener('click', () => this.cb.onSelectEntity({ type: 'agent', id: row.dataset.jumpAgent }, true));
      });
    } else if (this.activeDrawer === 'scorecard') {
      const m = snap?.metrics || {};
      const byModel = m.by_model || {};
      const sc = state.mode === 'recorded' ? state.recording?.scorecard : state.liveScorecard;
      el.innerHTML = `
        <div class="drw-head">
          <span>TELEMETRY & INSTITUTIONS V2 SCORECARD</span>
          <button class="xbtn xs" id="drw-close">✕</button>
        </div>
        <div class="drw-body">
          <div class="drw-sec">FACTION ROSTER (6-MODEL PANEL)</div>
          <div class="faction-table">
            ${Object.entries(byModel).map(([model, st]) => {
              const sk = getFactionSkin(model);
              return `
                <div class="fac-row">
                  <span class="fac-dot" style="background:${sk.color}"></span>
                  <span class="fac-name">${esc(model)}</span>
                  <span class="fac-val">${st.awake}/${st.alive} awake</span>
                  <span class="fac-val">${fmtNum(st.mean_energy, 1)}E</span>
                </div>
              `;
            }).join('') || '<div class="inc-empty">No faction data.</div>'}
          </div>

          <div class="drw-sec">INSTITUTIONAL V2 SCORECARD</div>
          ${state.mode === 'live' ? `<button class="xbtn active full" id="btn-fetch-sc">${state.loadingScorecard ? 'COMPUTING...' : 'COMPUTE LIVE V2 SCORECARD'}</button>` : ''}
          ${this._renderScorecardBlock(sc)}
        </div>
      `;
      el.querySelector('#drw-close')?.addEventListener('click', () => this.closeDrawer());
      el.querySelector('#btn-fetch-sc')?.addEventListener('click', () => this.cb.onFetchScorecard());
    } else if (this.activeDrawer === 'shocks') {
      const isLive = state.mode === 'live';
      const stores = snap?.stores || snap?.terrain?.stores || [];
      el.innerHTML = `
        <div class="drw-head">
          <span>GOD-MODE WORLD SHOCKS & EXPORT</span>
          <button class="xbtn xs" id="drw-close">✕</button>
        </div>
        <div class="drw-body">
          ${!isLive ? '<div class="inc-empty">World interventions require LIVE mode. Launch a live world in Missions.</div>' : `
            <div class="drw-sec">HAND-GATHERING MULTIPLIER (CURRENT: ${Math.round((snap?.by_hand ?? 1) * 100)}%)</div>
            <div class="btn-row">
              <button class="xbtn" data-hand="1.0">100%</button>
              <button class="xbtn" data-hand="0.6">60%</button>
              <button class="xbtn danger" data-hand="0.25">25% CRISIS</button>
            </div>

            <div class="drw-sec">REGIONAL AQUIFER SHOCK (${stores.length} AQUIFERS)</div>
            <div class="btn-row">
              <button class="xbtn danger" id="sh-aq-drain">HALVE ALL AQUIFERS</button>
              <button class="xbtn active" id="sh-aq-fill">RECHARGE +50%</button>
            </div>

            <div class="drw-sec">ENERGY STIMULUS / DROUGHT</div>
            <div class="btn-row">
              <button class="xbtn active" id="sh-e-plus">+10E ALL AWAKE</button>
              <button class="xbtn danger" id="sh-e-minus">-6E HEATWAVE</button>
            </div>

            <div class="drw-sec">RECORDING EXPORT</div>
            <button class="xbtn amber full" id="sh-export">EXPORT SNAPSHOT TO OUTPUTS/</button>
            <div id="sh-export-msg" class="rail-sub">${esc(state.lastExportMsg || '')}</div>
          `}
        </div>
      `;
      el.querySelector('#drw-close')?.addEventListener('click', () => this.closeDrawer());
      el.querySelectorAll('[data-hand]').forEach((b) => {
        b.addEventListener('click', () => this.cb.onWorldShock('set_by_hand', { by_hand: Number(b.dataset.hand) }));
      });
      el.querySelector('#sh-aq-drain')?.addEventListener('click', () => this.cb.onWorldShock('store_shock', { store_id: 0, delta_pct: -50 }));
      el.querySelector('#sh-aq-fill')?.addEventListener('click', () => this.cb.onWorldShock('store_shock', { store_id: 0, delta_pct: 50 }));
      el.querySelector('#sh-e-plus')?.addEventListener('click', () => this.cb.onWorldShock('energy_grant', { amount: 10, target: 'all' }));
      el.querySelector('#sh-e-minus')?.addEventListener('click', () => this.cb.onWorldShock('energy_grant', { amount: -6, target: 'all' }));
      el.querySelector('#sh-export')?.addEventListener('click', () => this.cb.onExportSnapshot());
    }
  }

  _renderScorecardBlock(sc) {
    if (!sc) {
      return '<div class="inc-empty">Click "Compute Live V2 Scorecard" to score continuity, firms, credit & lift.</div>';
    }
    const ov = sc.overview || {};
    const c = sc.continuity || {};
    const f = sc.firms || {};
    const cr = sc.credit || {};
    const lf = sc.lift || {};
    const ebs = ov.energy_by_source || {};
    const handE = Number(ebs.hand || 0);
    const deepE = Number(ebs.deep || 0);
    const deepPct = (handE + deepE) > 0 ? (100 * deepE) / (handE + deepE) : 0;
    return `
      <div class="sc-grid">
        <div class="sc-card">
          <div class="sc-k">CONTINUITY</div>
          <div class="sc-v">${c.multi_builder_deep_wells ?? 0} shared wells</div>
          <div class="sc-s">Productive: ${c.productive_new_deep_wells ?? 0} · 10d pass: ${c.strict_ground_pass ?? 0}</div>
        </div>
        <div class="sc-card">
          <div class="sc-k">FIRMS / HUBS</div>
          <div class="sc-v">${f.enterprise_hubs_count ?? 0} hubs</div>
          <div class="sc-s">Swaps: ${f.total_swaps ?? 0} · Locks shared: ${f.lock_shared_machines_count ?? 0}</div>
        </div>
        <div class="sc-card">
          <div class="sc-k">CREDIT / SET-OFF</div>
          <div class="sc-v">${cr.setoff_and_deposit_candidates_count ?? 0} set-off</div>
          <div class="sc-s">Debt pairs: ${cr.debt_pairs_total ?? 0} · Lines: ${cr.written_debt_lines ?? 0}</div>
        </div>
        <div class="sc-card">
          <div class="sc-k">INST. LIFT & DEEP</div>
          <div class="sc-v">${fmtNum(deepPct, 1)}% deep</div>
          <div class="sc-s">Lift mentions: ${lf.total_candidate_mentions ?? 0} · Deep E: ${fmtNum(deepE, 1)}</div>
        </div>
      </div>
    `;
  }

  renderMinimap(globe, snap, nowSec, sc2 = null) {
    const ctx = this._minimapCtx;
    const canvas = this._minimapCanvas;
    if (!ctx || !canvas) return;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    // Draw 2K satellite planetary albedo map cleanly into the spinning X-COM radar minimap
    if (globe.minimapAlbedo && globe.minimapAlbedo.complete && globe.minimapAlbedo.naturalWidth > 0) {
      ctx.drawImage(globe.minimapAlbedo, 0, 0, w, h);
    } else if (globe._texCanvas) {
      ctx.drawImage(globe._texCanvas, 0, 0, w, h);
    } else {
      ctx.fillStyle = '#06151c';
      ctx.fillRect(0, 0, w, h);
    }

    // Dark emerald radar tint
    ctx.fillStyle = 'rgba(4, 24, 28, 0.38)';
    ctx.fillRect(0, 0, w, h);

    const gSize = Math.max(1, (sc2 ? sc2.worldSize : globe._worldSize.w) || 200);
    if (snap) {
      ctx.fillStyle = '#7ff2ff';
      for (const m of (snap.machines || [])) {
        const mx = ((m.x + 0.5) / gSize) * w;
        const my = (0.11 + ((m.y + 0.5) / gSize) * 0.78) * h;
        ctx.fillRect(mx - 1.5, my - 1.5, 3, 3);
      }
      for (const p of (snap.people || [])) {
        if (!p.alive) continue;
        const mx = ((p.x + 0.5) / gSize) * w;
        const my = (0.11 + ((p.y + 0.5) / gSize) * 0.78) * h;
        ctx.fillStyle = p.possessed ? '#ffe066' : !p.awake ? '#ff9f43' : getFactionSkin(p.model).color;
        ctx.fillRect(mx - 1, my - 1, 2.2, 2.2);
      }
    }

    // Rotating X-COM radar sweep line
    const sweepX = ((nowSec * 0.25) % 1) * w;
    const sg = ctx.createLinearGradient(sweepX - 18, 0, sweepX, 0);
    sg.addColorStop(0, 'rgba(78, 245, 123, 0)');
    sg.addColorStop(1, 'rgba(78, 245, 123, 0.36)');
    ctx.fillStyle = sg;
    ctx.fillRect(sweepX - 18, 0, 18, h);

    // Current camera viewport trapezoid/box
    let cx;
    let cy;
    let boxW = 24;
    let boxH = 16;
    if (sc2) {
      const g = sc2.worldToGrid(sc2.focus.x, sc2.focus.z);
      cx = ((g.x + 0.5) / gSize) * w;
      cy = (0.11 + ((g.y + 0.5) / gSize) * 0.78) * h;
      boxW = Math.max(8, Math.min(48, (sc2.camDist / 120) * 44));
      boxH = boxW * 0.68;
    } else {
      let uCam = (-globe.rotLon / (Math.PI * 2) + 0.5) % 1;
      if (uCam < 0) uCam += 1;
      const vCam = Math.max(0.08, Math.min(0.92, 0.5 - globe.rotLat / Math.PI));
      cx = uCam * w;
      cy = vCam * h;
    }
    ctx.strokeStyle = '#6eff9a';
    ctx.lineWidth = 1.3;
    ctx.strokeRect(cx - boxW * 0.5, cy - boxH * 0.5, boxW, boxH);
  }
}
