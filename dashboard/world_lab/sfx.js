// WORLD LAB · Optional 1990s Synthesized Retro WebAudio SFX
// Muted by default per spec; one-click toggle on the X-COM Geoscape rail.

class RetroAudio {
  constructor() {
    this.enabled = false;
    this.ctx = null;
  }

  setEnabled(on) {
    this.enabled = Boolean(on);
    if (this.enabled) {
      this._ensure();
      this.click();
    }
    return this.enabled;
  }

  toggle() {
    return this.setEnabled(!this.enabled);
  }

  _ensure() {
    if (!this.ctx && typeof window !== 'undefined') {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (Ctx) this.ctx = new Ctx();
    }
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  _tone(freq, dur, type = 'square', gainPeak = 0.05, freqEnd = null, delay = 0) {
    if (!this.enabled) return;
    const ctx = this._ensure();
    if (!ctx) return;
    const now = ctx.currentTime + delay;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    if (freqEnd !== null) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(40, freqEnd), now + dur);
    }
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(gainPeak, now + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + dur);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + dur + 0.02);
  }

  click() {
    this._tone(840, 0.045, 'square', 0.04, 420);
  }

  select() {
    this._tone(520, 0.055, 'triangle', 0.05, 780);
    this._tone(960, 0.05, 'sine', 0.035, 1180, 0.04);
  }

  order() {
    this._tone(680, 0.05, 'square', 0.04, 880);
    this._tone(1040, 0.075, 'triangle', 0.045, 1240, 0.045);
  }

  comms() {
    this._tone(1120, 0.06, 'sine', 0.035, 880);
    this._tone(1480, 0.08, 'sine', 0.03, 1480, 0.06);
  }

  alert() {
    this._tone(440, 0.14, 'sawtooth', 0.045, 310);
    this._tone(440, 0.14, 'sawtooth', 0.045, 310, 0.18);
  }

  institution() {
    this._tone(523.25, 0.09, 'triangle', 0.045, 523.25);
    this._tone(659.25, 0.09, 'triangle', 0.045, 659.25, 0.08);
    this._tone(783.99, 0.15, 'triangle', 0.05, 783.99, 0.16);
  }
}

export const sfx = new RetroAudio();
