// WORLD LAB · Pre-rendered 90s Sprite & Portrait Atlas Loader
// Loads StarCraft-grade transparent PNG sprites from /world_lab/assets/
// with instant deterministic faction mapping and graceful procedural fallback.

export const FACTION_SKINS = {
  deepseek41: { key: 'deepseek41', color: '#ff5252', dark: '#5e1414', label: 'VANGUARD' },
  qwen4: { key: 'qwen4', color: '#38d9ff', dark: '#0e4759', label: 'SYNDICATE' },
  inkling2mini: { key: 'inkling2mini', color: '#f5c542', dark: '#5e450c', label: 'PROSPECTOR' },
  gptoss120b: { key: 'gptoss120b', color: '#b47cff', dark: '#3e2166', label: 'DRIFTER' },
  gemma4: { key: 'gemma4', color: '#4ee68a', dark: '#144d2a', label: 'SCOUT' },
  kimi31pro: { key: 'kimi31pro', color: '#f08db8', dark: '#4f1e35', label: 'ARCHON' },
};

const FACTION_KEYS = Object.keys(FACTION_SKINS);

const ASSET_PATHS = {
  buildings: {
    deep: '/world_lab/assets/buildings/deep.png',
    wind: '/world_lab/assets/buildings/wind.png',
    fire: '/world_lab/assets/buildings/fire.png',
    mind: '/world_lab/assets/buildings/mind.png',
    sun: '/world_lab/assets/buildings/sun.png',
    dig: '/world_lab/assets/buildings/dig.png',
  },
  units: {
    deepseek41: '/world_lab/assets/units/deepseek41.png',
    qwen4: '/world_lab/assets/units/qwen4.png',
    inkling2mini: '/world_lab/assets/units/inkling2mini.png',
    gptoss120b: '/world_lab/assets/units/gptoss120b.png',
    gemma4: '/world_lab/assets/units/gemma4.png',
    kimi31pro: '/world_lab/assets/units/kimi31pro.png',
    stasis: '/world_lab/assets/units/stasis.png',
  },
  resources: {
    mineral: '/world_lab/assets/resources/mineral.png',
    copper: '/world_lab/assets/resources/copper.png',
    salt: '/world_lab/assets/resources/salt.png',
    deep: '/world_lab/assets/resources/deep.png',
  },
  portraits: {
    deepseek41: '/world_lab/assets/portraits/deepseek41.png',
    qwen4: '/world_lab/assets/portraits/qwen4.png',
    inkling2mini: '/world_lab/assets/portraits/inkling2mini.png',
    gptoss120b: '/world_lab/assets/portraits/gptoss120b.png',
    gemma4: '/world_lab/assets/portraits/gemma4.png',
    kimi31pro: '/world_lab/assets/portraits/kimi31pro.png',
  },
};

export function resolveFactionKey(model) {
  if (!model) return 'qwen4';
  const raw = String(model).toLowerCase();
  if (FACTION_SKINS[raw]) return raw;
  for (const key of FACTION_KEYS) {
    if (raw.includes(key) || key.includes(raw)) return key;
  }
  if (raw.includes('deepseek') || raw.includes('aion')) return 'deepseek41';
  if (raw.includes('qwen') || raw.includes('dolphin') || raw.includes('venice')) return 'qwen4';
  if (raw.includes('inkling') || raw.includes('human') || raw.includes('gold') || raw.includes('mistral')) return 'inkling2mini';
  if (raw.includes('gpt') || raw.includes('oss') || raw.includes('cydonia') || raw.includes('skyfall')) return 'gptoss120b';
  if (raw.includes('gemma') || raw.includes('gemini')) return 'gemma4';
  if (raw.includes('kimi') || raw.includes('moon') || raw.includes('grok')) return 'kimi31pro';
  // Deterministic fallback hash so any unknown model keeps a consistent faction skin
  let h = 0;
  for (let i = 0; i < raw.length; i++) h = ((h * 31) + raw.charCodeAt(i)) >>> 0;
  return FACTION_KEYS[h % FACTION_KEYS.length];
}

export function getFactionSkin(model) {
  return FACTION_SKINS[resolveFactionKey(model)];
}

export class SpriteBank {
  constructor() {
    this.images = { buildings: {}, units: {}, resources: {}, portraits: {} };
    this.total = 0;
    this.loaded = 0;
    this.failed = 0;
    this.ready = false;
    this._promise = null;
  }

  loadAll(onUpdate) {
    if (this._promise) return this._promise;
    const entries = [];
    for (const [cat, map] of Object.entries(ASSET_PATHS)) {
      for (const [key, url] of Object.entries(map)) {
        entries.push({ cat, key, url });
      }
    }
    this.total = entries.length;
    this.loaded = 0;
    this.failed = 0;

    this._promise = Promise.all(entries.map(({ cat, key, url }) => new Promise((resolve) => {
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => {
        this.images[cat][key] = img;
        this.loaded++;
        if (onUpdate) onUpdate(this.getStats());
        resolve(true);
      };
      img.onerror = () => {
        this.failed++;
        if (onUpdate) onUpdate(this.getStats());
        resolve(false);
      };
      img.src = url;
    }))).then(() => {
      this.ready = true;
      if (onUpdate) onUpdate(this.getStats());
      return this.getStats();
    });
    return this._promise;
  }

  getStats() {
    return {
      loaded: this.loaded,
      failed: this.failed,
      total: this.total,
      ready: this.ready,
    };
  }

  getBuilding(kind) {
    const k = ASSET_PATHS.buildings[kind] ? kind : 'dig';
    const img = this.images.buildings[k];
    return (img && img.complete && img.naturalWidth > 0) ? img : null;
  }

  getUnit(model, asleep = false) {
    const k = asleep ? 'stasis' : resolveFactionKey(model);
    const img = this.images.units[k];
    return (img && img.complete && img.naturalWidth > 0) ? img : null;
  }

  getResource(kind) {
    let k = 'mineral';
    if (kind === 'copper') k = 'copper';
    else if (kind === 'salt') k = 'salt';
    else if (kind === 'deep' || kind === 'vespene') k = 'deep';
    const img = this.images.resources[k];
    return (img && img.complete && img.naturalWidth > 0) ? img : null;
  }

  getPortraitUrl(model) {
    const k = resolveFactionKey(model);
    return ASSET_PATHS.portraits[k];
  }

  getPortraitImg(model) {
    const k = resolveFactionKey(model);
    const img = this.images.portraits[k];
    return (img && img.complete && img.naturalWidth > 0) ? img : null;
  }
}

export const sprites = new SpriteBank();
