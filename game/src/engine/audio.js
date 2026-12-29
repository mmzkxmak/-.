// Procedural ambient sound (wind + occasional birds) using the Web Audio API.
// No audio files are shipped, so the APK stays small. Starts only after a user
// gesture because Android/Chrome block audio autoplay.

export class Ambience {
  constructor() {
    this.ctx = null;
    this.master = null;
    this.enabled = true;
    this._birdTimer = null;
  }

  /** Call from a user gesture (tap/click). Safe to call multiple times. */
  start() {
    if (this.ctx) {
      if (this.ctx.state === 'suspended') this.ctx.resume();
      return;
    }
    const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
    if (!AC) return;
    const ctx = new AC();
    this.ctx = ctx;

    this.master = ctx.createGain();
    this.master.gain.value = this.enabled ? 0.25 : 0;
    this.master.connect(ctx.destination);

    // White noise buffer (2 s, looped) shaped into wind.
    const len = ctx.sampleRate * 2;
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const data = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      last = (last + 0.02 * white) / 1.02; // brown-ish noise: softer, wind-like
      data[i] = last * 3.5;
    }
    const noise = ctx.createBufferSource();
    noise.buffer = buf;
    noise.loop = true;

    const lp = ctx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = 600;
    lp.Q.value = 0.7;

    // Slow LFO modulates the filter frequency so the wind "gusts".
    const lfo = ctx.createOscillator();
    lfo.frequency.value = 0.07;
    const lfoGain = ctx.createGain();
    lfoGain.gain.value = 320;
    lfo.connect(lfoGain).connect(lp.frequency);
    lfo.start();

    const windGain = ctx.createGain();
    windGain.gain.value = 0.5;
    noise.connect(lp).connect(windGain).connect(this.master);
    noise.start();

    this._birdTimer = setInterval(() => this._chirp(), 2500);
  }

  _chirp() {
    if (!this.ctx || this.ctx.state !== 'running' || !this.enabled) return;
    if (Math.random() < 0.55) return; // not every interval
    const ctx = this.ctx;
    const t0 = ctx.currentTime;
    const n = 2 + Math.floor(Math.random() * 3);
    for (let i = 0; i < n; i++) {
      const start = t0 + i * 0.13;
      const osc = ctx.createOscillator();
      const env = ctx.createGain();
      osc.type = 'sine';
      const f = 2200 + Math.random() * 1200;
      osc.frequency.setValueAtTime(f, start);
      osc.frequency.exponentialRampToValueAtTime(f * 1.35, start + 0.08);
      env.gain.setValueAtTime(0.0001, start);
      env.gain.exponentialRampToValueAtTime(0.25, start + 0.02);
      env.gain.exponentialRampToValueAtTime(0.0001, start + 0.1);
      osc.connect(env).connect(this.master);
      osc.start(start);
      osc.stop(start + 0.12);
    }
  }

  setEnabled(on) {
    this.enabled = !!on;
    if (this.master) this.master.gain.value = this.enabled ? 0.25 : 0;
  }

  /** Pause audio when the app goes to background (saves battery). */
  suspend() {
    if (this.ctx && this.ctx.state === 'running') this.ctx.suspend();
  }

  resume() {
    if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume();
  }
}
