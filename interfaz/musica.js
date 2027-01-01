// Cerebro musical: la misma lógica que scripts/teoria.py y scripts/componer.py de la skill.
// Si cambia allí, tiene que cambiar aquí (pruebas/paridad.mjs lo comprueba).
{
const LETRAS = 'CDEFGAB', SEMI = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const ES = { C: 'Do', D: 'Re', E: 'Mi', F: 'Fa', G: 'Sol', A: 'La', B: 'Si' };
const MAYOR = [0, 2, 4, 5, 7, 9, 11];
const MODOS = {
  mayor: MAYOR, jonico: MAYOR, dorico: [0, 2, 3, 5, 7, 9, 10], frigio: [0, 1, 3, 5, 7, 8, 10], lidio: [0, 2, 4, 6, 7, 9, 11],
  mixolidio: [0, 2, 4, 5, 7, 9, 10], menor: [0, 2, 3, 5, 7, 8, 10], eolico: [0, 2, 3, 5, 7, 8, 10], locrio: [0, 1, 3, 5, 6, 8, 10],
  menor_armonica: [0, 2, 3, 5, 7, 8, 11], menor_melodica: [0, 2, 3, 5, 7, 9, 11], frigio_dominante: [0, 1, 4, 5, 7, 8, 10],
  lidio_dominante: [0, 2, 4, 6, 7, 9, 10], doble_armonica: [0, 1, 4, 5, 7, 8, 11],
};
const R = [0, 0], T3 = [4, 2], t3 = [3, 2], Q = [7, 4], N7 = [10, 6], M7 = [11, 6], N9 = [14, 8], N11 = [17, 10], N13 = [21, 12];
const CALIDAD = {
  '': [R, T3, Q], m: [R, t3, Q], 5: [R, Q], dim: [R, t3, [6, 4]], aug: [R, T3, [8, 4]], sus2: [R, [2, 1], Q], sus4: [R, [5, 3], Q],
  sus2sus4: [R, [2, 1], [5, 3], Q], 6: [R, T3, Q, [9, 5]], m6: [R, t3, Q, [9, 5]], 69: [R, T3, Q, [9, 5], N9], m69: [R, t3, Q, [9, 5], N9],
  7: [R, T3, Q, N7], maj7: [R, T3, Q, M7], m7: [R, t3, Q, N7], mmaj7: [R, t3, Q, M7], m7b5: [R, t3, [6, 4], N7], dim7: [R, t3, [6, 4], [9, 6]],
  '7sus4': [R, [5, 3], Q, N7], add9: [R, T3, Q, N9], madd9: [R, t3, Q, N9], madd11: [R, t3, Q, N11], addb9: [R, T3, Q, [13, 8]],
  9: [R, T3, Q, N7, N9], maj9: [R, T3, Q, M7, N9], m9: [R, t3, Q, N7, N9], '9sus4': [R, [5, 3], Q, N7, N9], m11: [R, t3, Q, N7, N9, N11],
  'maj7#11': [R, T3, Q, M7, [18, 10]], 'add#11': [R, T3, Q, [18, 10]], '7b9': [R, T3, Q, N7, [13, 8]], '7#9': [R, T3, Q, N7, [15, 8]],
  '7#5': [R, T3, [8, 4], N7], '7b5': [R, T3, [6, 4], N7], 13: [R, T3, N7, N9, N13],
};
const ROM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];
const CAPAS = ['melodia', 'contra', 'pad', 'bajo', 'arpegio', 'pulso', 'percusion'];
const PERC = { bombo: 36, caja: 38, hat: 42, golpe: 41 };
const PROGRAMA = { melodia: 81, contra: 48, pad: 89, bajo: 38, arpegio: 4, pulso: 4 };
const CAMPOS = ['nombre', 'compases', 'intensidad', 'acordes', 'capas', 'melodia', 'contra', 'arpegio', 'pulso', 'percusion', 'sensacion', 'por_que', 'bajo_pedal', 'intensidad_fin', 'vacio_final', 'flux'];

class ErrorMusical extends Error {}
const mal = t => { throw new ErrorMusical(t); };
const mod = (a, n) => ((a % n) + n) % n;
const cuenta = (s, c) => s.split(c).length - 1;
const nums = (...v) => v.every(x => typeof x === 'number' && isFinite(x));
const altura = n => SEMI[n[0]] + cuenta(n, '#') - cuenta(n.slice(1), 'b');
const pc = n => mod(altura(n), 12);
const signo = a => a > 0 ? '#'.repeat(a) : 'b'.repeat(-a);
const esp = n => ES[n[0]] + n.slice(1);
function deletrear(raiz, semis, pasos) {
  const l = LETRAS[mod(LETRAS.indexOf(raiz[0]) + pasos, 7)];
  return l + signo(mod(pc(raiz) + semis - SEMI[l] + 6, 12) - 6);
}
function gradoAMidi(g, tonica, modo, octava) {
  let alt = 0;
  if (typeof g === 'string') {
    let m = g.match(/^([A-G](?:##?|bb?)?)(-?\d)$/);
    if (m) return altura(m[1]) + 12 * (+m[2] + 1);
    m = g.match(/^([#b]*)(-?\d+)$/);
    if (!m) mal(`Nota no reconocida: ${g}`);
    alt = cuenta(m[1], '#') - cuenta(m[1], 'b'); g = +m[2];
  }
  if (!nums(g)) mal('Hay una nota que no es un grado ni un nombre');
  g = Math.trunc(g);
  return altura(tonica) + 12 * (octava + 1 + Math.floor((g - 1) / 7)) + MODOS[modo][mod(g - 1, 7)] + alt;
}
class Acorde {
  constructor(texto, tonica) {
    if (typeof texto !== 'string') mal('Hay un acorde sin nombre');
    const t = texto.replace(/[() ]/g, ''), k = t.indexOf('/'), cuerpo = k < 0 ? t : t.slice(0, k), bajo = k < 0 ? '' : t.slice(k + 1);
    let m = cuerpo.match(/^([A-G][#b]?)(.*)$/), suf;
    if (m) { this.raiz = m[1]; suf = m[2]; }
    else {
      m = cuerpo.match(/^([#b]?)(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(.*)$/);
      if (!m) mal(`Acorde no reconocido: ${texto}`);
      const g = ROM.indexOf(m[2].toUpperCase()); suf = m[3];
      this.raiz = deletrear(tonica, MAYOR[g] + (m[1] === '#') - (m[1] === 'b'), g);
      if (m[2] === m[2].toLowerCase() && !/^(°|ø|dim|sus)/.test(suf)) suf = 'm' + suf;
    }
    suf = suf.replaceAll('ø7', 'm7b5').replaceAll('ø', 'm7b5').replaceAll('°7', 'dim7').replaceAll('°', 'dim').replaceAll('+', 'aug')
      .replaceAll('M7', 'maj7').replaceAll('Δ', 'maj7').replaceAll('min', 'm');
    if (!Object.hasOwn(CALIDAD, suf)) mal(`Tipo de acorde no soportado: ${texto}`);
    this.suf = suf; this.interv = CALIDAD[suf];
    this.nombres = this.interv.map(([s, p]) => deletrear(this.raiz, s, p)); this.pcs = this.nombres.map(pc);
    if (!bajo) this.bajo = this.raiz;
    else if (LETRAS.includes(bajo[0])) { if (!/^[A-G][#b]?$/.test(bajo)) mal(`Bajo no reconocido en ${texto}`); this.bajo = bajo; }
    else {
      const b = bajo.match(/^([#b]?)([1-7])$/); if (!b) mal(`Bajo no reconocido en ${texto}`);
      this.bajo = deletrear(tonica, MAYOR[b[2] - 1] + (b[1] === '#') - (b[1] === 'b'), b[2] - 1);
    }
    this.simbolo = this.raiz + suf + (this.bajo !== this.raiz ? '/' + this.bajo : '');
  }
  grado(tonica) {
    const g = mod(LETRAS.indexOf(this.raiz[0]) - LETRAS.indexOf(tonica[0]), 7), a = mod(mod(pc(this.raiz) - pc(tonica), 12) - MAYOR[g] + 6, 12) - 6;
    const menor = (this.suf.startsWith('m') && !this.suf.startsWith('maj')) || this.suf.startsWith('dim');
    return signo(a) + (menor ? ROM[g].toLowerCase() : ROM[g]) + (menor && this.suf.startsWith('m') ? this.suf.slice(1) : this.suf.replaceAll('dim', '°'));
  }
}
const producto = ls => ls.reduce((a, l) => a.flatMap(x => l.map(y => [...x, y])), [[]]);
function voces(ac, previo, lo = 52, hi = 76, n = 4) {
  let p = [...new Set(ac.pcs)];
  if (p.length > n) {
    for (const s of [mod(ac.pcs[0] + 7, 12), ac.pcs[0]]) if (p.length > n && p.includes(s)) p.splice(p.indexOf(s), 1);
    p = p.slice(0, n);
  }
  let cands = [p];
  if (p.length < n) {
    const base = p.filter(x => p.length < 3 || x !== ac.pcs[1]), rep = (k, d) => k === 0 ? [[]] : base.slice(d).flatMap((x, i) => rep(k - 1, d + i).map(r => [x, ...r]));
    cands = rep(n - p.length, 0).map(c => [...p, ...c]);
  }
  const centro = (lo + hi) / 2, rango = []; for (let m = lo; m <= hi; m++) rango.push(m);
  let mejor = null, mc = 1e9;
  for (const c of cands) for (const alt of producto(c.map(q => rango.filter(m => m % 12 === q)))) {
    const v = alt.sort((a, b) => a - b); if (new Set(v).size < n) continue;
    let k = Math.abs(v.reduce((a, b) => a + b) / n - centro) * .5;
    for (let i = 1; i < n; i++) { const d = v[i] - v[i - 1]; if (d < 2) k += 2; if (d > 9) k += 1; }
    if (v[1] - v[0] < 3 && v[0] < 57) k += 1.5;
    if (previo) {
      for (let i = 0; i < n; i++) k += Math.abs(v[i] - previo[i]);
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
        const a = mod(previo[j] - previo[i], 12), b = mod(v[j] - v[i], 12);
        if (a === b && (b === 0 || b === 7) && v[i] !== previo[i]) k += 1.5;
      }
    }
    if (k < mc) { mejor = v; mc = k; }
  }
  return mejor || mal(`No encuentro disposición para ${ac.simbolo}`);
}
function desarrollar(ev, p, oct) {
  const mot = p.motivos || {};
  let ns = ev.notas || (Object.hasOwn(mot, ev.motivo) ? mot[ev.motivo] : mal(`Motivo desconocido: ${ev.motivo}`));
  if (!Array.isArray(ns) || !ns.length) mal('Hay una frase sin notas');
  ns = ns.map(n => [...n]);
  if (ev.retrogradar) ns.reverse();
  if (ev.fragmento) ns = ns.slice(...ev.fragmento);
  const eje = (ns.find(n => typeof n[0] === 'number') || [1])[0];
  return ns.map(([g, d]) => {
    d *= ev.aumentar ?? 1; if (!nums(d) || d <= 0) mal('Hay una nota con duración cero o negativa');
    if (g === 'r') return [null, d];
    const absoluta = typeof g === 'string' && /^[A-G]/.test(g); let num = g;
    if (absoluta) { if (ev.invertir || ev.transponer) mal('Invertir y transponer necesitan grados, no notas absolutas'); }
    else {
      const m = String(g).match(/^([#b]*)(-?\d+)$/); if (!m) mal(`Nota no reconocida: ${g}`);
      let k = +m[2]; if (ev.invertir) k = 2 * eje - k; k += ev.transponer || 0; num = m[1] ? m[1] + k : k;
    }
    return [gradoAMidi(num, p.tonica, p.modo, oct) + 12 * (ev.octava || 0), d];
  });
}
function leerFlux(nom, s, t, largo, p) {
  return (s.flux || []).map(e => {
    if (!['voz', 'metal'].includes(e.tipo) || !(e.dur > 0)) mal(`${nom}: cada gesto de flux necesita tipo (voz o metal) y dur`);
    const ini = e.inicio || 0, midi = g => gradoAMidi(g, p.tonica, p.modo, 4 + (e.octava || 0)) + (e.desafinado ?? .35);
    if (!(ini >= 0 && ini < largo)) mal(`${nom}: un gesto de flux empieza fuera de la sección`);
    const d = { inicio: t + ini, tipo: e.tipo, dur: e.dur, extraneza: Math.min(1, Math.max(0, e.extraneza ?? .4)), volumen: e.volumen ?? 1 };
    if (e.tipo === 'voz') {
      if (!e.puntos?.length || e.puntos.some((x, i) => i && e.puntos[i - 1][0] >= x[0])) mal(`${nom}: los puntos del flux tienen que ir en orden`);
      d.puntos = e.puntos.map(([x, g]) => [x, midi(g)]);
    } else d.nota = midi(e.nota ?? 1);
    return d;
  });
}
const recorta = (x, a, b) => Math.min(b, Math.max(a, x));
function construir(p) {
  for (const k of ['titulo', 'tonica', 'modo', 'bpm', 'secciones']) if (p?.[k] == null) mal(`Falta el campo ${k}`);
  if (!/^[A-G][#b]?$/.test(p.tonica)) mal(`Tónica no reconocida: ${p.tonica}`);
  if (!Object.hasOwn(MODOS, p.modo)) mal(`Modo desconocido: ${p.modo}`);
  if (!(p.bpm >= 20 && p.bpm <= 300)) mal('El tempo tiene que estar entre 20 y 300');
  if (!Array.isArray(p.secciones) || !p.secciones.length) mal('La pieza no tiene secciones');
  const C = p.pulsos_compas || 4, pistas = Object.fromEntries(CAPAS.map(c => [c, []])), secc = [], lista = [], flux = [];
  let previo = null, t = 0;
  p.secciones.forEach((s, i) => {
    const nom = s.nombre || `Sección ${i + 1}`, raros = Object.keys(s).filter(k => !CAMPOS.includes(k));
    if (raros.length) mal(`${nom}: campos desconocidos: ${raros.join(', ')}`);
    if (!(s.compases > 0 && s.compases <= 128) || !Array.isArray(s.acordes) || !s.acordes.length) mal(`${nom}: faltan los compases o los acordes`);
    const largo = s.compases * C, inten = s.intensidad ?? .5, sig = p.secciones[i + 1], prox = sig ? sig.intensidad ?? inten : inten * .7;
    if (!(inten >= 0 && inten <= 1) || !((s.intensidad_fin ?? inten) >= 0 && (s.intensidad_fin ?? inten) <= 1)) mal(`${nom}: la intensidad va de 0 a 1`);
    if (!((s.vacio_final || 0) >= 0 && (s.vacio_final || 0) < largo)) mal(`${nom}: el vacío final no cabe en la sección`);
    flux.push(...leerFlux(nom, s, t, largo, p));
    const capas = s.capas || ['pad', 'bajo', 'melodia'], malas = capas.filter(c => !CAPAS.includes(c));
    if (malas.length) mal(`${nom}: capas desconocidas: ${malas.join(', ')}`);
    for (const c of ['melodia', 'contra', 'percusion']) {
      if (capas.includes(c) && !s[c]) mal(`${nom}: la capa ${c} está activada pero no tiene contenido`);
      if (s[c] && !capas.includes(c)) mal(`${nom}: hay contenido para ${c} pero no está en capas`);
    }
    const ciclo = s.acordes.reduce((a, x) => a + x[1], 0) * C;
    if (!(ciclo > 0) || Math.abs(largo / ciclo - Math.round(largo / ciclo)) > 1e-6 || largo < ciclo - 1e-6) mal(`${nom}: los acordes suman ${ciclo / C} compases y la sección tiene ${s.compases}`);
    const curva = u => s.intensidad_fin != null ? inten + (s.intensidad_fin - inten) * u : inten + (prox - inten) * .5 * u * u;
    const vel = (b, base = 0) => Math.trunc(recorta(38 + 72 * curva((b - t) / largo) + base, 20, 122));
    const acs = [];
    for (let b = t; b < t + largo - 1e-6;) for (const [x, d] of s.acordes) { const a = new Acorde(x, p.tonica); acs.push([b, d * C, a]); lista.push({ i, b, d: d * C, a }); b += d * C; }
    for (const [b, d, a] of acs) {
      const v = previo = voces(a, previo);
      if (capas.includes('pad')) v.forEach(m => pistas.pad.push([b, d * .98, m, vel(b, -14)]));
      if (capas.includes('bajo')) {
        const m = 28 + mod(pc(s.bajo_pedal || a.bajo) - 28, 12);
        pistas.bajo.push([b, d * .97, m, vel(b, -2)]); if (inten >= .7) pistas.bajo.push([b, d * .97, m + 12, vel(b, -20)]);
      }
      if (capas.includes('arpegio')) {
        const o = s.arpegio?.orden || [0, 2, 1, 3], q = Math.max(.125, s.arpegio?.paso || .5);
        for (let k = 0; k < Math.round(d / q); k++) pistas.arpegio.push([b + k * q, q * 1.6, v[mod(o[k % o.length], v.length)] + 12, vel(b, -18 + 9 * (k % o.length === 0))]);
      }
      if (capas.includes('pulso')) {
        const q = Math.max(.125, s.pulso?.paso || 1), su = 12 * (s.pulso?.octava || 0);
        for (let k = 0; k < Math.round(d / q); k++) for (const m of v.slice(0, 2)) pistas.pulso.push([b + k * q, q * .6, m + su, vel(b, -16 + 6 * (k % 2 === 0))]);
      }
    }
    for (const [capa, oct] of [['melodia', p.octava_melodia ?? 4], ['contra', p.octava_contra ?? 3]]) {
      let fin = -1;
      for (const ev of [...(s[capa] || [])].sort((a, b) => (a.inicio || 0) - (b.inicio || 0))) {
        const q = t + (ev.inicio || 0); if (q < fin - 1e-6) mal(`${nom}: dos frases de ${capa} se pisan en el pulso ${q - t}`);
        const ns = desarrollar(ev, p, oct), tot = ns.reduce((a, n) => a + n[1], 0);
        if (q + tot > t + largo + 1e-6) mal(`${nom}: la frase de ${capa} que empieza en ${q - t} se sale por ${q + tot - t - largo} pulsos`);
        let x = q;
        for (const [m, d] of ns) { if (m != null) pistas[capa].push([x, d * .98, m, vel(x, Math.trunc(9 * Math.sin(Math.PI * (x - q + d / 2) / tot)) + (capa === 'melodia' ? 6 : -8))]); x += d; }
        fin = x;
      }
    }
    for (const [n, patron] of Object.entries(s.percusion || {})) {
      if (!Object.hasOwn(PERC, n)) mal(`${nom}: percusión desconocida: ${n}`);
      if (n === 'golpe') { patron.forEach(c => pistas.percusion.push([t + (c - 1) * C, 1, 41, vel(t, 12)])); continue; }
      const q = C / patron.length;
      for (let k = 0; k < Math.round(largo / q); k++) { const x = patron[k % patron.length]; if ('xX'.includes(x)) pistas.percusion.push([t + k * q, q * .9, PERC[n], vel(t, x === 'X' ? 8 : -4)]); }
    }
    secc.push({ nom, t, largo, i: inten, f: s.intensidad_fin ?? null, s }); t += largo;
  });
  for (const k of CAPAS) { if (!pistas[k].length) delete pistas[k]; else pistas[k].sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2] || a[3] - b[3]); }
  return { pistas, secc, lista, flux, total: t, C, spb: 60 / p.bpm, seg: t * 60 / p.bpm };
}
function revisar(o) {
  const av = new Set(), donde = b => { const s = o.secc.findLast(s => b >= s.t - 1e-6); return `${s.nom}, compás ${Math.floor(b / o.C) + 1}`; };
  for (const c of ['melodia', 'contra']) for (const [b, d, m] of o.pistas[c] || []) for (const l of o.lista)
    if (Math.min(b + d, l.b + l.d) - Math.max(b, l.b) >= 1 && l.a.pcs.some(x => mod(m - x, 12) === 1) && !l.a.pcs.includes(m % 12))
      av.add(`${donde(Math.max(b, l.b))}: la ${c === 'melodia' ? 'melodía' : 'segunda voz'} roza con ${l.a.simbolo}, a medio tono. Déjalo si buscas aspereza.`);
  const mel = o.pistas.melodia || [];
  if (mel.length) { const alto = Math.max(...mel.map(n => n[2])), f = mel.filter(n => n[2] === alto); av.add(`La nota más aguda suena ${f.length === 1 ? 'una sola vez' : f.length + ' veces'}; la primera, al ${Math.round(100 * f[0][0] / o.total)} % de la pieza (${donde(f[0][0])}).`); }
  return [...av];
}
// ---- archivos ----
const txt = s => [...s].map(c => c.charCodeAt(0) < 256 ? c.charCodeAt(0) : 63);
const vlq = n => { const o = [n & 127]; while (n >>= 7) o.unshift(n & 127 | 128); return o; };
function midi(p, o) {
  const T = 480, u32 = n => [n >>> 24, n >>> 16 & 255, n >>> 8 & 255, n & 255], meta = (k, d) => [255, k, ...vlq(d.length), ...d];
  const pista = ev => { ev.sort((a, b) => a[0] - b[0] || a[1] - b[1]); let u = 0, d = []; for (const [t, , b] of ev) { d.push(...vlq(t - u), ...b); u = t; } d.push(0, 255, 47, 0); return [77, 84, 114, 107, ...u32(d.length), ...d]; };
  const us = Math.round(6e7 / p.bpm), g = [[0, 0, meta(3, txt(p.titulo))], [0, 1, meta(81, u32(us).slice(1))], [0, 2, meta(88, [o.C, 2, 24, 8])], ...o.secc.map(s => [Math.round(s.t * T), 3, meta(6, txt(s.nom))])];
  const trozos = [pista(g)]; let canal = 0;
  for (const [c, ns] of Object.entries(o.pistas)) {
    const ch = c === 'percusion' ? 9 : canal++, ev = [[0, -2, meta(3, txt(c[0].toUpperCase() + c.slice(1)))]];
    if (ch !== 9) ev.push([0, -1, [192 | ch, PROGRAMA[c]]]);
    for (const [b, d, m, v] of ns) ev.push([Math.round(b * T), 1, [144 | ch, m, v]], [Math.round((b + d) * T), 0, [128 | ch, m, 0]]);
    trozos.push(pista(ev));
  }
  return new Uint8Array([77, 84, 104, 100, 0, 0, 0, 6, 0, 1, 0, trozos.length, T >> 8, T & 255, ...trozos.flat()]);
}
const TABLA = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n >>> 0; });
function zip(archivos) { // sin comprimir: [{nombre, datos}]
  const enc = new TextEncoder(), partes = [], dir = []; let pos = 0, nd = 0;
  const cab = (firma, campos) => { const b = new DataView(new ArrayBuffer(4 + campos.reduce((a, c) => a + c[0], 0))); b.setUint32(0, firma, true); let i = 4; for (const [n, v] of campos) { n === 2 ? b.setUint16(i, v, true) : b.setUint32(i, v, true); i += n; } return new Uint8Array(b.buffer); };
  for (const { nombre, datos } of archivos) {
    const d = typeof datos === 'string' ? enc.encode(datos) : datos, n = enc.encode(nombre); let c = ~0; for (const x of d) c = TABLA[(c ^ x) & 255] ^ c >>> 8; c = ~c >>> 0;
    const com = [[2, 20], [2, 0x800], [2, 0], [2, 0], [2, 33], [4, c], [4, d.length], [4, d.length], [2, n.length], [2, 0]];
    const l = cab(0x04034b50, com), e = cab(0x02014b50, [[2, 20], ...com, [2, 0], [2, 0], [2, 0], [4, 0], [4, pos]]);
    partes.push(l, n, d); dir.push(e, n); pos += l.length + n.length + d.length; nd += e.length + n.length;
  }
  return new Blob([...partes, ...dir, cab(0x06054b50, [[2, 0], [2, 0], [2, archivos.length], [2, archivos.length], [4, nd], [4, pos], [2, 0]])]);
}
// intensidad en un pulso cualquiera: sube de golpe entre secciones, cae poco a poco (como el motor cs80)
function intensidad(o, paso = .25) {
  const n = Math.ceil(o.total / paso) + 1, y = new Float32Array(n), baja = .22 * paso * o.spb;
  for (let k = 0; k < n; k++) { const b = k * paso, s = o.secc.findLast(s => b >= s.t) || o.secc[0]; const u = Math.min(1, (b - s.t) / s.largo); y[k] = s.i + ((s.f ?? s.i) - s.i) * u; if (k) y[k] = Math.max(y[k], y[k - 1] - baja); }
  return { y, paso, en: b => { const x = recorta(b / paso, 0, n - 1), i = Math.floor(x); return y[i] + (y[Math.min(n - 1, i + 1)] - y[i]) * (x - i); } };
}
globalThis.Musica = { MODOS, CAPAS, CALIDAD, Acorde, ErrorMusical, construir, revisar, midi, zip, esp, pc, intensidad, gradoAMidi, deletrear };
}
