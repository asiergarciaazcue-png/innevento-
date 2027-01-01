// Boceto sonoro en el navegador. Aproxima el motor cs80 de la skill; la maqueta final la hace la skill.
{
const X = [.1, .2, .35, .55, .8, 1], hz = m => 440 * 2 ** ((m - 69) / 12), db = x => 10 ** (x / 20);
const tabla = (t, i) => { if (i <= X[0]) return t[0]; for (let k = 1; k < 6; k++) if (i <= X[k]) return t[k - 1] + (t[k] - t[k - 1]) * (i - X[k - 1]) / (X[k] - X[k - 1]); return t[5]; };
const NIVEL = { pad: [-32, -30, -27, -21, -18, -13.5], pulso: [-40, -38, -32, -23, -17.5, -13], arpegio: [-27, -26, -24, -22, -21, -18], bajo: [-26, -24, -22.5, -19.5, -17.5, -13], muro: [-90, -90, -90, -60, -24, -13], melodia: [-22, -20, -18, -16, -13, -9], contra: [-26, -24, -22, -20, -17, -13], flux: [-25, -25, -25, -24, -22, -17], percusion: [-14, -13, -12, -10, -8, -6] };
const BRILLO = { pad: [420, 540, 950, 2000, 3600, 7500], pulso: [600, 700, 1100, 2600, 4500, 9000], arpegio: [900, 1100, 1900, 3200, 4500, 6000], muro: [200, 200, 250, 300, 1200, 4000] };
// volumen de escucha: sube más lo suave que lo fuerte para que se oiga en un portátil o un móvil
const ESCUCHA = [11, 10.5, 10, 9.5, 9, 6];
const SALA = { pad: .4, pulso: .5, muro: .25, arpegio: .7, bajo: .02, melodia: .9, contra: .9, flux: .25, percusion: .5 };
const irs = new Map();
function ir(ctx) {
  const sr = ctx.sampleRate; if (irs.has(sr)) return irs.get(sr);
  const n = Math.floor(sr * 4.5), b = new AudioBuffer({ length: n, numberOfChannels: 2, sampleRate: sr }); let s = 7; const r = () => (s = s * 16807 % 2147483647) / 1073741823.5 - 1;
  for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); let y = 0, e = 0; for (let i = 0; i < n; i++) { const t = i / sr, k = Math.min(.9, .12 + .5 * Math.exp(-t * 1.6)); y += k * (r() - y); const v = y * 10 ** (-3 * t / 4.2) * Math.min(1, t / .04); d[i] = v; e += v * v; } const g = 1 / Math.sqrt(e); for (let i = 0; i < n; i++) d[i] *= g; }
  irs.set(sr, b); return b;
}
const ruidos = new Map();
const ruido = ctx => { if (!ruidos.has(ctx.sampleRate)) { const b = new AudioBuffer({ length: ctx.sampleRate * 2, sampleRate: ctx.sampleRate }), d = b.getChannelData(0); let s = 3; for (let i = 0; i < d.length; i++) d[i] = (s = s * 16807 % 2147483647) / 1073741823.5 - 1; ruidos.set(ctx.sampleRate, b); } return ruidos.get(ctx.sampleRate); };

function grafo(ctx, neutro) {
  const G = (v, a) => { const g = ctx.createGain(); g.gain.value = v; a && g.connect(a); return g; };
  const F = (tipo, f, a, q = .7) => { const b = ctx.createBiquadFilter(); b.type = tipo; b.frequency.value = f; b.Q.value = q; b.connect(a); return b; };
  const lim = ctx.createDynamicsCompressor(); lim.threshold.value = -5; lim.ratio.value = 14; lim.attack.value = .004; lim.release.value = .18; lim.knee.value = 4;
  const fin = G(.9, ctx.destination); lim.connect(fin);
  const post = G(1, lim), sat = ctx.createWaveShaper(), curva = new Float32Array(1025); for (let i = 0; i < 1025; i++) curva[i] = Math.tanh((i - 512) / 512 * 3); sat.curve = curva; sat.connect(post);
  const pre = G(1 / 3, sat), sala = ctx.createConvolver(); sala.normalize = false; sala.buffer = ir(ctx); sala.connect(G(neutro ? .45 : .8, pre));
  const bus = {};
  for (const k in NIVEL) {
    const vac = G(1, pre); vac.connect(G(SALA[k], sala));
    const niv = G(0, vac), hp = F('highpass', { bajo: 25, percusion: 25, pad: 70, muro: 70, flux: 220 }[k] || 110, niv), fil = BRILLO[k] && !neutro ? F('lowpass', 500, hp) : null;
    bus[k] = { in: fil || hp, fil, niv, vac };
  }
  const tremL = G(1), tremR = G(1), pL = ctx.createStereoPanner(), pR = ctx.createStereoPanner(); pL.pan.value = -.7; pR.pan.value = .7; tremL.connect(pL).connect(bus.pulso.in); tremR.connect(pR).connect(bus.pulso.in);
  return { ctx, bus, pre, post, fin, tremL, tremR, G, F, neutro };
}
function osc(g, tipo, f, t, fin, dest, des = 0) { const o = g.ctx.createOscillator(); o.type = tipo; o.frequency.value = f; o.detune.value = des; o.connect(dest); o.start(t); o.stop(fin); return o; }
function pan(g, v, a) { const p = g.ctx.createStereoPanner(); p.pan.value = v; p.connect(a); return p; }
function env(g, t, d, a, r, pico, dest) { const e = g.G(0, dest), q = e.gain, h = Math.max(t + a, t + d); q.setValueAtTime(0, t); q.linearRampToValueAtTime(pico, t + a); q.setValueAtTime(pico, h); q.setTargetAtTime(0, h, r / 4); return [e, h + r * 1.3]; }

const TOCA = {
  pad(g, t, d, m) { const [e, f] = env(g, t, d, .9, 2.2, .2, g.bus.pad.in); if (g.neutro) { osc(g, 'triangle', hz(m), t, f, e); return; } const a = pan(g, -.55, e), b = pan(g, .55, e); osc(g, 'sawtooth', hz(m), t, f, a, 7); osc(g, 'sawtooth', hz(m), t, f, b, -8); },
  muro(g, t, d, m) { const [e, f] = env(g, t, d, .35, 2.5, .16, g.bus.muro.in); osc(g, 'sawtooth', hz(m), t, f, pan(g, -.7, e), 11); osc(g, 'sawtooth', hz(m), t, f, pan(g, .7, e), -10); },
  tenida(g, t, d, m) { for (const [des, o] of [[g.tremL, 6], [g.tremR, -6]]) { const [e, f] = env(g, t, d, .05, .3, .22, des); osc(g, 'sawtooth', hz(m), t, f, e, o); osc(g, 'sawtooth', hz(m + 12), t, f, e, -o); } },
  reataque(g, t, d, k) { const q = (k ? g.tremR : g.tremL).gain; q.setTargetAtTime(1, t, .006); q.setTargetAtTime(.25, t + .03, d * .45); },
  arpegio(g, t, d, m, v, k) { const e = g.G(0, pan(g, .45 * Math.sin(k * .9), g.bus.arpegio.in)), q = e.gain, f = t + 1.4; q.setValueAtTime(0, t); q.linearRampToValueAtTime(.5 * v / 90, t + .015); q.setTargetAtTime(0, t + .015, .3); if (g.neutro) osc(g, 'triangle', hz(m), t, f, e); else { osc(g, 'sawtooth', hz(m), t, f, e, 5); osc(g, 'sawtooth', hz(m), t, f, e, -5); } },
  bajo(g, t, d, m) { const [e, f] = env(g, t, d, g.neutro ? .05 : .3, 1, .5, g.bus.bajo.in), h = hz(m); osc(g, 'sine', h, t, f, e); osc(g, 'sine', 2 * h, t, f, g.G(.6, e), 3); if (!g.neutro) osc(g, 'sawtooth', 2 * h, t, f, g.F('lowpass', 380, g.G(.3, e))); },
  solista(g, t, d, m, prev, capa, I) {
    if (g.neutro) { const e = g.G(0, g.bus[capa].in), q = e.gain, f = t + d + 1.2; q.setValueAtTime(0, t); q.linearRampToValueAtTime(.6, t + .01); q.setTargetAtTime(.22, t + .02, .7); q.setTargetAtTime(0, t + d, .25); osc(g, 'triangle', hz(m), t, f, e); osc(g, 'sine', hz(m + 12), t, f, g.G(.25, e)); return; }
    const sal = capa === 'melodia' ? 1.9 : 1.6, [e, f] = env(g, t, d, .13, sal, .32, g.bus[capa].in), lp = g.F('lowpass', 400, e, 2.2), c = lp.frequency, top = Math.min(8000, (1500 + 4500 * I) * (capa === 'melodia' ? 1 : .7));
    c.setValueAtTime(top * .18, t); c.exponentialRampToValueAtTime(top, t + Math.min(.55, d * .6)); c.setTargetAtTime(top * .42, t + Math.min(.55, d * .6), 1.1);
    const vib = g.G(0), lfo = osc(g, 'sine', 5.2, t, f, vib); vib.gain.setValueAtTime(0, t + .8); vib.gain.linearRampToValueAtTime(13, t + 2);
    const notas = [m]; if (capa === 'melodia' && I > .9) notas.push(m - 12);
    notas.forEach((n, k) => { for (const [tipo, des, p] of [['sawtooth', 6, -.3], ['square', -6, .3]]) { const o = osc(g, tipo, hz(n), t, f, pan(g, p, g.G((tipo === 'square' ? .5 : .8) * (k ? .6 : 1), lp)), des); vib.connect(o.detune); if (prev) { o.frequency.setValueAtTime(hz(prev - (k ? 12 : 0)), t); o.frequency.exponentialRampToValueAtTime(hz(n), t + .09); } } });
  },
  flux(g, t, d, e, spb, salto) {
    const ctx = g.ctx, f = t + d, sale = pan(g, .15, g.bus.flux.in), v = g.G(0, sale), q = v.gain;
    if (e.tipo === 'metal') {
      q.setValueAtTime(.02, t); q.linearRampToValueAtTime(.45 * e.volumen, f - .04); q.linearRampToValueAtTime(0, f);
      const am = g.G(.6, v), lfo = osc(g, 'square', 7, t, f, g.G(.35, am.gain)); lfo.frequency.linearRampToValueAtTime(26, f);
      [1, 2.756, 4.07, 5.404, 7.13].forEach((r, i) => { const h = hz(e.nota) * r; if (h < 9000) osc(g, 'sine', h, t, f, pan(g, i % 2 ? .5 : -.5, g.G(.5 / (1 + i * .55), am)), (i * 37) % 11); }); return;
    }
    q.setValueAtTime(0, t); q.linearRampToValueAtTime(.7 * e.volumen, t + Math.min(.5, d / 3)); q.setValueAtTime(.7 * e.volumen, f - Math.min(.4, d / 3)); q.linearRampToValueAtTime(0, f);
    const p = ctx.createOscillator(), mo = ctx.createOscillator(), ind = g.G(0), r = e.extraneza < .5 ? 1.414 : 2.756, pts = e.puntos.map(([x, m]) => [t + x * spb - salto, hz(m)]);
    let ini = pts[0][1]; for (let i = 1; i < pts.length; i++) if (pts[i - 1][0] <= t && pts[i][0] > t) ini = pts[i - 1][1] * (pts[i][1] / pts[i - 1][1]) ** ((t - pts[i - 1][0]) / (pts[i][0] - pts[i - 1][0])); if (pts.at(-1)[0] <= t) ini = pts.at(-1)[1];
    for (const [o, k] of [[p, 1], [mo, r]]) { o.frequency.setValueAtTime(ini * k, t); for (const [x, h] of pts) if (x > t) o.frequency.exponentialRampToValueAtTime(h * k, x); o.start(t); o.stop(f); }
    ind.gain.setValueAtTime(ini * .3, t); ind.gain.linearRampToValueAtTime(ini * (.3 + 3 * e.extraneza), t + d * .7); mo.connect(ind).connect(p.frequency);
    for (const [fr, k] of [[620, 1], [1850, .8], [3300, .4]]) { const b = g.F('bandpass', fr, g.G(k, v), 1.6); p.connect(b); }
  },
  percusion(g, t, d, m, v) {
    const e = g.G(0, g.bus.percusion.in), q = e.gain, a = v / 127; q.setValueAtTime(a, t);
    if (m === 36 || m === 41) { const L = m === 41 ? .8 : .16, o = osc(g, 'sine', 50, t, t + L * 6, e); o.frequency.setValueAtTime(m === 41 ? 84 : 158, t); o.frequency.exponentialRampToValueAtTime(m === 41 ? 42 : 48, t + .1); q.setTargetAtTime(0, t, L); }
    else { q.setValueAtTime(a * (m === 38 ? .6 : .3), t); q.setTargetAtTime(0, t, m === 38 ? .09 : .035); const s = g.ctx.createBufferSource(); s.buffer = ruido(g.ctx); s.connect(g.F(m === 38 ? 'bandpass' : 'highpass', m === 38 ? 2400 : 7000, e)); s.start(t); s.stop(t + .6); }
  },
};
// lista de sucesos en segundos desde el principio de la pieza
function sucesos(o, neutro) {
  const q = o.spb, L = [], pon = (t, d, f) => L.push({ t, d, f }), I = Musica.intensidad(o), P = o.pistas;
  for (const [b, d, m] of P.pad || []) pon(b * q, d * q, (g, t, d) => TOCA.pad(g, t, d, m));
  for (const [b, d, m] of P.bajo || []) pon(b * q, d * q, (g, t, d) => TOCA.bajo(g, t, d, m));
  (P.arpegio || []).forEach(([b, d, m, v], k) => pon(b * q, .1, (g, t) => TOCA.arpegio(g, t, d, m, v, k)));
  if (P.pulso) {
    const ten = new Map(), ticks = new Map(); let k = 0;
    for (const [b, d, m] of P.pulso) { while (k < o.lista.length - 1 && b >= o.lista[k].b + o.lista[k].d - 1e-6) k++; ten.set(k + '_' + m, [o.lista[k], m]); ticks.set(b, d / .6); }
    for (const [l, m] of ten.values()) pon(l.b * q, l.d * q, (g, t, d) => TOCA.tenida(g, t, d, m));
    for (const [b, d] of ticks) { pon(b * q, .01, (g, t) => TOCA.reataque(g, t, d * q, 0)); pon((b + d / 2) * q, .01, (g, t) => TOCA.reataque(g, t, d * q, 1)); }
  }
  if (!neutro) for (const l of o.lista) { const s = o.secc[l.i]; if (Math.max(s.i, s.f ?? 0) > .6 && (s.s.capas || ['pad']).includes('pad')) { const r = 40 + ((Musica.pc(l.a.raiz) - 40) % 12 + 12) % 12; for (const m of [r, r + 7, r + 12, r + 24]) pon(l.b * q, l.d * q, (g, t, d) => TOCA.muro(g, t, d, m)); } }
  for (const c of ['melodia', 'contra']) { let fin = -1, pm = null; for (const [b, d, m] of P[c] || []) { const prev = b - fin < .1 ? pm : null, i = I.en(b + .1); pon(b * q, d * q, (g, t, d) => TOCA.solista(g, t, d, m, prev, c, i)); fin = b + d; pm = m; } }
  if (!neutro) for (const e of o.flux) pon(e.inicio * q, e.dur * q, (g, t, d, salto) => TOCA.flux(g, t, d, e, q, salto));
  for (const [b, d, m, v] of P.percusion || []) pon(b * q, .05, (g, t) => TOCA.percusion(g, t, d, m, v));
  const vacios = o.secc.filter(s => s.s.vacio_final).map(s => [(s.t + s.largo - s.s.vacio_final) * q, (s.t + s.largo) * q]);
  for (let t = 0; t < o.seg + .2; t += .2) pon(t, .2, (g, x) => {
    const b = t / q, i = I.en(b + .02), ct = .05;
    for (const k in g.bus) { g.bus[k].niv.gain.setTargetAtTime(db(neutro ? tabla(NIVEL[k], .55) + 10 * (i - .5) : tabla(NIVEL[k], i)) * 1.05, x, ct); g.bus[k].fil?.frequency.setTargetAtTime(tabla(BRILLO[k], i), x, ct); }
    const a = neutro ? 1 : db(tabla([-1, -1, -1, 0, 2, 6], i)); g.pre.gain.setTargetAtTime(a / 3, x, ct); g.post.gain.setTargetAtTime(db(neutro ? 7 : tabla(ESCUCHA, i)) / Math.max(1, a ** .75), x, ct);
  });
  for (const [a, b] of vacios) { pon(a, .05, (g, x) => { for (const k in g.bus) g.bus[k].vac.gain.setTargetAtTime(.16, x, .06); }); pon(b - .03, .03, (g, x) => { for (const k in g.bus) g.bus[k].vac.gain.setTargetAtTime(1, x, .01); }); }
  return L.sort((a, b) => a.t - b.t);
}
class Reproductor {
  constructor() { this.ctx = null; this.g = null; this.alAcabar = null; this.alCortar = null; }
  // Un contexto nuevo cada vez: así se recupera si cambian los auriculares o el sistema corta el sonido.
  async tocar(o, { desde = 0, neutro = false } = {}) {
    this.parar(); try { navigator.audioSession.type = 'playback'; } catch { }
    const ctx = this.ctx = new (globalThis.AudioContext || globalThis.webkitAudioContext)(), turno = this.turno = {};
    await Promise.race([ctx.resume(), new Promise(r => setTimeout(r, 2000))]); if (this.turno !== turno) return;
    if (ctx.state !== 'running') { this.parar(); throw new Error('sin sonido'); }
    const g = this.g = grafo(ctx, neutro), L = sucesos(o, neutro), t0 = this.t0 = ctx.currentTime + .15 - desde; let k = 0;
    this.oido = ctx.createAnalyser(); this.oido.fftSize = 2048; g.fin.connect(this.oido); this.muestra = new Float32Array(2048);
    while (k < L.length && L[k].t < desde) { const e = L[k++], falta = e.t + e.d - desde; if (falta > .25 && e.d > .21) e.f(g, t0 + desde, falta, desde - e.t); }
    const paso = () => { const h = ctx.currentTime - t0 + 1.2; while (k < L.length && L[k].t < h) { const e = L[k++]; e.f(g, Math.max(t0 + e.t, ctx.currentTime), e.d, 0); } if (this.pos() >= o.seg + 2.5) { this.parar(); this.alAcabar?.(); } };
    paso(); this.reloj = setInterval(paso, 150);
    ctx.onstatechange = () => { if (this.turno !== turno || ctx.state === 'running') return; ctx.resume().catch(() => { }); setTimeout(() => { if (this.turno === turno && ctx.state !== 'running') { const p = this.pos(); this.parar(); this.alCortar?.(p); } }, 1200); };
  }
  pos() { return this.g ? Math.max(0, this.ctx.currentTime - this.t0) : 0; }
  nivel() { if (!this.g) return -99; this.oido.getFloatTimeDomainData(this.muestra); let s = 0; for (const x of this.muestra) s += x * x; return 10 * Math.log10(s / this.muestra.length + 1e-10); }
  get suena() { return !!this.g; }
  parar() { this.turno = null; clearInterval(this.reloj); const g = this.g, c = this.ctx; this.g = this.ctx = null; if (!c) return; c.onstatechange = null; if (g) g.fin.gain.setTargetAtTime(0, c.currentTime, .04); setTimeout(() => c.close().catch(() => { }), g ? 400 : 0); }
}
// Toca un archivo de audio si lo hay (suena en cualquier aparato) y, si no, genera el sonido en directo.
class Lector {
  constructor(principal) { this.vivo = new Reproductor(); this.caja = principal; this.otra = new Audio(); this.el = null; this.vivo.alAcabar = () => this.alAcabar?.(); this.vivo.alCortar = p => this.alCortar?.(p);
    for (const e of [this.caja, this.otra]) { e.addEventListener('ended', () => { if (this.el === e) { this.el = null; this.alAcabar?.(); } }); e.addEventListener('pause', () => { if (this.el === e && e.paused && !e.ended) this.alPausar?.(); }); } }
  async tocar(o, op = {}) {
    this.parar(); if (!op.url) return this.vivo.tocar(o, op);
    const e = this.el = op.principal ? this.caja : this.otra; if (e.getAttribute('src') !== op.url) e.src = op.url;
    try { if (Math.abs(e.currentTime - op.desde) > .05) e.currentTime = op.desde; } catch { }
    try { await e.play(); } catch (x) { if (this.el !== e || x.name === 'AbortError') return; this.el = null; return this.vivo.tocar(o, op); }
  }
  pos() { return this.el ? this.el.currentTime : this.vivo.pos(); }
  get suena() { return !!this.el || this.vivo.suena; }
  get directo() { return !this.el && this.vivo.suena; }
  nivel() { return this.vivo.nivel(); }
  parar() { const e = this.el; this.el = null; e?.pause(); this.vivo.parar(); }
}
async function renderizar(o, { neutro = false, sr = 44100, avance } = {}) {
  const dur = o.seg + 4, ctx = new OfflineAudioContext(2, Math.ceil(dur * sr), sr), g = grafo(ctx, neutro), L = sucesos(o, neutro); let k = 0;
  const hasta = h => { while (k < L.length && L[k].t < h) { const e = L[k++]; e.f(g, e.t, e.d, 0); } };
  if (ctx.suspend) { hasta(3); for (let t = 2; t < dur - .1; t += 2) ctx.suspend(t).then(() => { hasta(t + 3); avance?.(t / dur); ctx.resume(); }); } else hasta(1e9);
  return ctx.startRendering();
}
function wav(b) {
  const n = b.length, v = new DataView(new ArrayBuffer(44 + n * 4)), s = (p, t) => [...t].forEach((c, i) => v.setUint8(p + i, c.charCodeAt(0))); let pico = 1e-6; const L = b.getChannelData(0), R = b.getChannelData(1);
  for (let i = 0; i < n; i++) pico = Math.max(pico, Math.abs(L[i]), Math.abs(R[i])); const k = .8 / pico * 32767;
  s(0, 'RIFF'); v.setUint32(4, 36 + n * 4, true); s(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 2, true); v.setUint32(24, b.sampleRate, true); v.setUint32(28, b.sampleRate * 4, true); v.setUint16(32, 4, true); v.setUint16(34, 16, true); s(36, 'data'); v.setUint32(40, n * 4, true);
  for (let i = 0; i < n; i++) { v.setInt16(44 + i * 4, L[i] * k, true); v.setInt16(46 + i * 4, R[i] * k, true); } return new Uint8Array(v.buffer);
}
globalThis.Sonido = { Reproductor, Lector, renderizar, wav };
}
