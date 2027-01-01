{
const $ = id => document.getElementById(id), M = Musica, T = Taller, rep = new Sonido.Lector($('pista'));
const el = (tag, at = {}, ...hijos) => { const e = document.createElement(tag); for (const k in at) k.startsWith('on') ? e.addEventListener(k.slice(2), at[k]) : k in e && k !== 'list' ? e[k] = at[k] : e.setAttribute(k, at[k]); e.append(...hijos.filter(h => h != null)); return e; };
const CAPA = { bajo: ['Bajo', '#64191a'], pad: ['Colchón', '#98291f'], pulso: ['Pulso', '#c9452f'], arpegio: ['Arpegio', '#e8764a'], contra: ['Segunda voz', '#f2aa80'], percusion: ['Percusión', '#fbdfc9'], melodia: ['Melodía', '#bdeaf0'], flux: ['Flux', '#7fa9b6'] };
const MASA = ['bajo', 'pad', 'pulso', 'arpegio', 'contra', 'percusion'];
const min = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`, lim = (x, a, b) => Math.min(b, Math.max(a, x)), copia = x => structuredClone(x);
const MODO_ES = k => ({ menor_armonica: 'menor armónica', menor_melodica: 'menor melódica', dorico: 'dórico', frigio: 'frigio', lidio: 'lidio', jonico: 'mayor', eolico: 'menor', frigio_dominante: 'frigio dominante', lidio_dominante: 'lidio dominante', doble_armonica: 'doble armónica' }[k] || k);

let st = { texto: '', luz: -.35, tension: .15, matices: [], arco: 'muralla', minutos: 4, sinperc: true, neutro: false, sel: 6, hist: [{ p: EJEMPLOS.muralla, idea: null, que: 'Muralla, la pieza de ejemplo' }], pos: 0, caminos: EJEMPLOS.caminos, origen: 'Estos tres salen de «Llegar tarde a un sitio que ya no existe». Escribe lo tuyo arriba para tener otros.' };
let obra, curva, sample = null, downloads = null, db = null, diccionario = [], piezas = [], sonando = null, ocupado = null;
const pieza = () => st.hist[st.pos].p, ideaDe = () => st.hist[st.pos].idea || T.extraerIdea(pieza());

// ---- avisos ----
let relojAviso;
function avisar(t, dura = 7000, boton) { clearTimeout(relojAviso); const a = $('aviso'); a.hidden = false; a.replaceChildren(t); if (boton) a.append(el('button', { type: 'button', onclick: boton[1] }, boton[0])); if (dura) relojAviso = setTimeout(() => a.hidden = true, dura); }

// ---- pieza e historia ----
function aplicar(p, que, idea = st.hist[st.pos].idea) {
  const o = M.construir(p); // si algo no encaja, falla antes de tocar nada
  for (const ns of Object.values(o.pistas)) if (ns.some(x => x.some(v => !Number.isFinite(v)))) throw new M.ErrorMusical('Hay un valor que no es un número');
  st.hist = [...st.hist.slice(0, st.pos + 1), { p, idea, que }].slice(-30); st.pos = st.hist.length - 1; ver();
}
const intento = fn => { try { fn(); } catch (e) { avisar(e instanceof M.ErrorMusical ? e.message : 'No he podido hacer ese cambio. La pieza sigue como estaba.'); } };
function ir(pos) { st.pos = lim(pos, 0, st.hist.length - 1); ver(); }
function ver() { const p = pieza(); obra = M.construir(p); curva = M.intensidad(obra); st.sel = lim(st.sel, 0, p.secciones.length - 1); pintar(); if (sonando === 'pieza') tocarPieza(Math.min(rep.pos(), obra.seg - .5)); recordar(); }
function recordar() { try { localStorage.setItem('taller', JSON.stringify({ ...st, hist: st.hist.slice(-8), pos: lim(st.pos - Math.max(0, st.hist.length - 8), 0, 7) })); } catch { } }

// ---- paisaje ----
const ruido = x => { const i = Math.floor(x), h = n => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); }, f = x - i, k = f * f * (3 - 2 * f); return h(i) + (h(i + 1) - h(i)) * k; };
let fondo, pesos;
function paisaje() {
  const c = $('lienzo'), W = c.clientWidth, H = c.clientHeight, r = Math.min(2, devicePixelRatio || 1); if (!W || !H) return;
  fondo = document.createElement('canvas'); fondo.width = c.width = W * r; fondo.height = c.height = H * r; const x = fondo.getContext('2d'); x.scale(r, r);
  const n = Math.ceil(W / 2) + 1, pulso = k => k * 2 / W * obra.total, seccion = b => obra.secc.findLast(s => b >= s.t - 1e-6) || obra.secc[0], suave = a => { const o = new Float32Array(n), v = Math.max(2, Math.round(n / 90)); let s = 0, q = 0; for (let i = -v; i < n; i++) { if (i + v < n) { s += a[i + v]; q++; } if (i - v - 1 >= 0) { s -= a[i - v - 1]; q--; } if (i >= 0) o[i] = s / q; } return o; };
  const alto = suave(Float32Array.from({ length: n }, (_, k) => curva.en(Math.min(pulso(k), obra.total - .01))));
  const w = MASA.map(l => suave(Float32Array.from({ length: n }, (_, k) => (seccion(pulso(k)).s.capas || ['pad', 'bajo', 'melodia']).includes(l) ? { pad: 1.5, bajo: 1 }[l] || .8 : 0)));
  const cima = new Float32Array(n), base = new Float32Array(n).fill(H);
  for (let k = 0; k < n; k++) { const i = alto[k], a = ruido(k * .05 + 3) * .6 + ruido(k * .17) * .28 + ruido(k * .5) * .12; cima[k] = H - 10 - (H * .74) * i * (1 + (a - .5) * .28) - 5; }
  pesos = cima;
  MASA.forEach((l, j) => {
    x.beginPath(); x.moveTo(0, base[0]); for (let k = 0; k < n; k++) x.lineTo(k * 2, base[k]); const nueva = new Float32Array(n);
    for (let k = 0; k < n; k++) { let s = 0; for (const q of w) s += q[k]; const g = (H - cima[k]) * w[j][k] / (s || 1); nueva[k] = Math.min(base[k], base[k] - g * (.86 + .28 * ruido(k * .07 + j * 40))); if (nueva[k] < cima[k]) nueva[k] = cima[k]; }
    for (let k = n - 1; k >= 0; k--) x.lineTo(k * 2, nueva[k]); x.closePath(); x.fillStyle = CAPA[l][1]; x.fill(); base.set(nueva);
  });
  const X = b => b / obra.total * W, mel = obra.pistas.melodia || [];
  x.strokeStyle = CAPA.flux[1]; x.lineWidth = 2; x.setLineDash([2, 5]);
  for (const e of obra.flux) { const pts = e.tipo === 'voz' ? e.puntos : [[0, e.nota], [e.dur, e.nota + 7]]; x.beginPath(); pts.forEach(([t, m], k) => { const a = X(e.inicio + Math.min(t, e.dur)), y = lim(cima[lim(Math.round(a / 2), 0, n - 1)] - 26 - (m - 55) * 1.5, 10, H - 12); k ? x.lineTo(a, y) : x.moveTo(a, y); }); x.stroke(); }
  x.setLineDash([]); x.strokeStyle = CAPA.melodia[1]; x.lineWidth = 3; x.lineCap = x.lineJoin = 'round';
  if (mel.length) { const lo = Math.min(...mel.map(m => m[2])), hi = Math.max(...mel.map(m => m[2]), lo + 1); let fin = -9; x.beginPath(); for (const [b, d, m] of mel) { const a = X(b), z = Math.max(a + 1, X(b + d) - 1), c0 = cima[lim(Math.round((a + z) / 4), 0, n - 1)], y = Math.max(8, c0 - 8 - (m - lo) / (hi - lo) * 34); b - fin < .3 ? x.lineTo(a, y) : x.moveTo(a, y); x.lineTo(z, y); fin = b + d; } x.stroke(); }
  cabezal();
}
function cabezal() {
  const c = $('lienzo'); if (!fondo) return; const x = c.getContext('2d'); x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, c.width, c.height); x.drawImage(fondo, 0, 0);
  const s = obra.secc[st.sel], W = c.width, a = s.t / obra.total * W, b = (s.t + s.largo) / obra.total * W; x.fillStyle = 'rgba(253,238,227,.09)'; x.fillRect(a, 0, b - a, c.height);
  const pos = sonando === 'pieza' ? rep.pos() : dentro(st.cursor || 0); x.fillStyle = '#fdeee3'; x.fillRect(Math.min(1, pos / obra.seg) * (W - 3), 0, 3, c.height);
}
let mudo = -1;
function marco() {
  const t = sonando === 'pieza' ? Math.min(rep.pos(), obra.seg) : dentro(st.cursor || 0); $('reloj').textContent = `${min(t)} de ${min(obra.seg)}`; cabezal();
  const b = t / obra.spb, s = obra.secc.findLastIndex(s => b >= s.t), k = sonando === 'pieza' ? obra.lista.findLastIndex(l => b >= l.b) : -1; if (k !== mudo) { mudo = k; document.querySelectorAll('#acordes .ahora').forEach(e => e.classList.remove('ahora')); if (k >= 0) { const l = obra.lista[k], prim = obra.lista.findIndex(q => q.i === l.i), g = document.querySelector(`#acordes [data-s~="${s}"]`), li = g?.querySelectorAll('li'); li?.[(k - prim) % li.length]?.classList.add('ahora'); } }
  if (sonando === 'pieza') requestAnimationFrame(marco);
}
function medidor() {
  const n = rep.nivel(); $('nivel').firstElementChild.style.transform = `scaleX(${lim((n + 50) / 46, 0, 1)})`;
  if (rep.directo && sonando) { pico = Math.max(pico, n); if (++mudos === 40 && pico < -65) avisar('El sonido en directo no sale en este navegador. Pulsa Preparar audio y tendrás un archivo normal.'); setTimeout(medidor, 90); } else $('nivel').hidden = true;
}

// ---- audio en archivo ----
// Clave: pieza y sonido. Los ejemplos vienen hechos con el motor completo de la skill.
const clave = (p, neutro = st.neutro) => (neutro ? 'n' : 'c') + JSON.stringify(p), hechos = new Map(), cola = [];
[[EJEMPLOS.muralla, 'muralla'], ...EJEMPLOS.caminos.map((c, i) => [c.partitura, 'camino_' + 'abc'[i]])].forEach(([p, n]) => hechos.set('c' + JSON.stringify(p), { url: `audio/${n}.mp3` }));
// los trae enteros para poder saltar a cualquier punto
for (const h of hechos.values()) fetch(h.url).then(r => r.ok ? r.blob() : Promise.reject()).then(b => { const antes = h.url; h.url = URL.createObjectURL(new Blob([b], { type: 'audio/mpeg' })); if (!rep.el || rep.el.getAttribute('src') !== antes) estado(); }).catch(() => { });
let haciendo = null;
function preparar(p, avisa) {
  const k = clave(p), ya = hechos.get(k); if (ya) return Promise.resolve(ya); const en = [haciendo, ...cola].find(t => t?.k === k); if (en) return en.promesa;
  const t = { k, p, neutro: st.neutro, parte: 0 }; t.promesa = new Promise((ok, mal) => { t.ok = ok; t.mal = mal; }); t.promesa.catch(() => { }); avisa ? cola.unshift(t) : cola.push(t); seguir(); return t.promesa;
}
async function seguir() {
  if (haciendo || !cola.length) return; const t = haciendo = cola.shift(); estado();
  try {
    const w = Sonido.wav(await Sonido.renderizar(M.construir(t.p), { neutro: t.neutro, avance: x => { t.parte = x; estado(); } })), h = { wav: w, url: URL.createObjectURL(new Blob([w], { type: 'audio/wav' })) };
    hechos.set(t.k, h); const propios = [...hechos].filter(([, v]) => v.wav); if (propios.length > 6) { const [k, v] = propios[0]; if (rep.el?.getAttribute('src') !== v.url && k !== clave(pieza())) { URL.revokeObjectURL(v.url); hechos.delete(k); } } t.ok(h);
  } catch (e) { t.mal(e); }
  haciendo = null; estado(); seguir();
}
function estado() {
  const k = clave(pieza()), h = hechos.get(k), t = haciendo?.k === k ? haciendo : null, c = $('pista'); $('preparar').hidden = !!h || !!t || cola.some(x => x.k === k); c.hidden = !h;
  if (h && c.getAttribute('src') !== h.url && !(rep.el === c)) c.src = h.url;
  $('estado').textContent = h ? 'Audio listo. Pulsa Escuchar o usa este reproductor.' : t ? `Preparando el audio, ${Math.round(t.parte * 100)} %. Mientras, Escuchar toca un boceto en directo.` : cola.some(x => x.k === k) ? 'El audio se prepara en cuanto terminen los caminos. Mientras, Escuchar toca un boceto en directo.' : 'Escuchar toca un boceto en directo. Si no lo oyes, pulsa Preparar audio y tendrás un archivo normal.';
}
$('preparar').onclick = () => preparar(pieza(), true).then(() => avisar('El audio está listo. Pulsa Escuchar.'), () => avisar('No he podido preparar el audio en este navegador.'));
$('pista').addEventListener('play', () => { if (rep.el === $('pista')) return; const t = $('pista').currentTime; rep.parar(); rep.el = $('pista'); sonando = 'pieza'; st.cursor = t; marcar(); marco(); });
rep.alPausar = () => { if (sonando) parar(); };

// ---- escuchar ----
const marcar = () => { $('tocar').textContent = sonando === 'pieza' ? 'Parar' : 'Escuchar'; document.querySelectorAll('[data-oir]').forEach(b => b.textContent = sonando === 'c' + b.dataset.oir ? 'Parar' : 'Escuchar'); };
async function suena(o, quien, desde) { sonando = quien; mudos = 0; pico = -99; marcar(); try { const p = quien === 'pieza' ? pieza() : st.caminos[quien.slice(1)].partitura; await rep.tocar(o, { desde, neutro: st.neutro, url: hechos.get(clave(p))?.url, principal: quien === 'pieza' }); if (rep.directo && $('nivel').hidden) { $('nivel').hidden = false; medidor(); } } catch { sonando = null; marcar(); avisar('El navegador no me deja sacar sonido. Toca Escuchar otra vez.'); } }
const dentro = t => t > 0 && t < obra.seg - 1 ? t : 0; // nunca empezar pasado el final
function tocarPieza(desde) { mudos = 0; pico = -99; suena(obra, 'pieza', dentro(desde)).then(marco); }
let pico = -99, mudos = 0;
function parar() { if (sonando === 'pieza') st.cursor = dentro(rep.pos()); rep.parar(); sonando = null; marcar(); marco(); }
rep.alCortar = p => { if (sonando === 'pieza') st.cursor = dentro(p); sonando = null; marcar(); marco(); avisar('El equipo ha cortado el sonido. Pulsa Escuchar para seguir.'); };
rep.alAcabar = () => { st.cursor = 0; sonando = null; marcar(); marco(); };
$('tocar').onclick = () => sonando === 'pieza' ? parar() : tocarPieza(st.cursor || 0);
$('lienzo').onclick = e => { const r = e.currentTarget.getBoundingClientRect(), u = lim((e.clientX - r.left) / r.width, 0, .999); st.cursor = u * obra.seg; st.sel = obra.secc.findLastIndex(s => u * obra.total >= s.t); if (sonando === 'pieza') tocarPieza(st.cursor); tramos(); detalle(); asas(); marco(); };
for (const [id, v] of [['s-cs80', false], ['s-neutro', true]]) $(id).onclick = () => { st.neutro = v; sonidos(); estado(); if (sonando === 'pieza') tocarPieza(rep.pos()); recordar(); };
const sonidos = () => { $('s-cs80').setAttribute('aria-pressed', !st.neutro); $('s-neutro').setAttribute('aria-pressed', st.neutro); };

// ---- mesa ----
function pintar() {
  const p = pieza(); $('titulo').textContent = p.titulo; $('datos').textContent = `${M.esp(p.tonica)} ${MODO_ES(p.modo)}, ${p.bpm} pulsos por minuto, ${min(obra.seg)}${p.intencion ? '. ' + p.intencion : ''}`;
  $('deshacer').disabled = !st.pos; $('rehacer').disabled = st.pos >= st.hist.length - 1; sonidos(); paisaje(); tramos(); asas(); detalle(); musico(); versiones(); arcos(); estado(); marco();
}
function tramos() { $('tramos').replaceChildren(...obra.secc.map((s, i) => el('button', { type: 'button', title: s.nom, 'aria-pressed': String(i === st.sel), 'aria-label': s.nom, style: `flex-grow:${s.largo}`, onclick: () => { st.sel = i; st.cursor = s.t * obra.spb; if (sonando === 'pieza') tocarPieza(st.cursor); tramos(); detalle(); asas(); marco(); } }, s.nom))); }
function mover(i, d) { const q = copia(pieza()), s = q.secciones[i], a = s.intensidad ?? .5, b = s.intensidad_fin ?? a, e = lim(d, -Math.min(a, b), 1 - Math.max(a, b)); s.intensidad = +(a + e).toFixed(2); if (s.intensidad_fin != null) s.intensidad_fin = +(b + e).toFixed(2); return q; }
function asas() {
  const H = $('paisaje').clientHeight, foco = document.activeElement?.dataset?.asa;
  $('asas').replaceChildren(...obra.secc.map((s, i) => {
    const v = curva.en(s.t + s.largo / 2), b = el('button', { type: 'button', 'data-asa': i, 'aria-label': `Fuerza de ${s.nom}: ${Math.round(v * 100)} %. Flechas arriba y abajo para cambiarla`, style: `left:${(s.t + s.largo / 2) / obra.total * 100}%;top:${lim(H - 15 - H * .74 * v, 16, H - 16)}px` });
    b.onkeydown = e => { const d = { ArrowUp: .04, ArrowDown: -.04 }[e.key]; if (d) { e.preventDefault(); intento(() => aplicar(mover(i, d), `Fuerza de ${s.nom}`)); } };
    b.onpointerdown = e => {
      e.preventDefault(); b.focus(); try { b.setPointerCapture(e.pointerId); } catch { } const y0 = e.clientY, top0 = parseFloat(b.style.top), viejo = obra; let q = null; st.sel = i; tramos(); detalle();
      b.onpointermove = m => { if (Math.abs(m.clientY - y0) < 3 && !q) return; q = mover(i, -(m.clientY - y0) / (H * .74)); obra = { ...viejo, secc: viejo.secc.map((z, k) => k === i ? { ...z, i: q.secciones[k].intensidad, f: q.secciones[k].intensidad_fin ?? null } : z) }; curva = M.intensidad(obra); b.style.top = lim(top0 + m.clientY - y0, 14, H - 14) + 'px'; paisaje(); };
      b.onpointerup = b.onpointercancel = () => { b.onpointermove = b.onpointerup = b.onpointercancel = null; obra = viejo; curva = M.intensidad(obra); if (q) intento(() => aplicar(q, `Fuerza de ${s.nom}`)); };
    };
    return b;
  })); if (foco != null) document.querySelector(`[data-asa="${foco}"]`)?.focus();
}
function detalle() {
  const p = pieza(), i = st.sel, s = p.secciones[i], o = obra.secc[i], foco = document.activeElement?.id, capas = s.capas || ['pad', 'bajo', 'melodia'];
  const cambia = (que, fn) => () => intento(() => { const q = copia(p); fn(q, q.secciones[i]); aplicar(q, `${que} en ${o.nom}`); });
  const regla = (id, txt, v, pon) => el('div', {}, el('label', { htmlFor: id }, txt), el('input', { type: 'range', id, min: 0, max: 100, value: Math.round(v * 100), onchange: e => { const x = e.target.value / 100; cambia('Fuerza', (q, z) => { z.intensidad_fin ??= z.intensidad; z[pon] = x; })(); } }));
  $('detalle').replaceChildren(
    el('div', {}, el('h3', {}, `${o.nom}, de ${min(o.t * obra.spb)} a ${min((o.t + o.largo) * obra.spb)}`), s.sensacion ? el('p', {}, s.sensacion) : null, s.por_que ? el('p', { className: 'porque' }, s.por_que) : null),
    el('div', { className: 'chips', role: 'group', 'aria-label': 'Capas que suenan' }, ...Object.entries(CAPA).map(([k, [n, c]]) => { const on = k === 'flux' ? !!s.flux?.length : capas.includes(k), b = el('button', { type: 'button', id: 'capa-' + k, 'aria-pressed': String(on), onclick: () => intento(() => aplicar(T.conmutar(p, i, k, ideaDe()), `${on ? 'Quitar' : 'Añadir'} ${n.toLowerCase()} en ${o.nom}`)) }, n); if (on) b.style.cssText = `background:${c};border-color:${c};color:${['bajo', 'pad', 'pulso'].includes(k) ? '#fff' : '#1f090b'}`; return b; })),
    el('div', { className: 'plan' }, regla('ini', 'Fuerza al empezar', o.i, 'intensidad'), regla('fin', 'Fuerza al acabar', o.f ?? o.i, 'intensidad_fin')),
    el('div', { className: 'chips' }, ...[['acortar', 'Acortar', s.compases <= 2, () => cambia('Acortar', q => q.secciones[i] = T.medir(s, s.compases > 4 ? s.compases - 4 : s.compases - 2, q))()], ['alargar', 'Alargar', s.compases > 60, () => cambia('Alargar', q => q.secciones[i] = T.medir(s, s.compases + 4, q))()], ['antes', 'Mover antes', !i, () => { st.sel = i - 1; cambia('Mover', q => q.secciones.splice(i - 1, 0, ...q.secciones.splice(i, 1)))(); }], ['repetir', 'Repetir', false, cambia('Repetir', q => q.secciones.splice(i + 1, 0, { ...copia(s), nombre: `${o.nom} otra vez` }))], ['quitar', 'Quitar', p.secciones.length < 2, cambia('Quitar', q => q.secciones.splice(i, 1))]].map(([id, t, off, fn]) => el('button', { type: 'button', id: 'acc-' + id, disabled: off, onclick: fn }, t))));
  if (foco && $('detalle').querySelector('#' + CSS.escape(foco))) $(foco).focus();
}
$('deshacer').onclick = () => ir(st.pos - 1); $('rehacer').onclick = () => ir(st.pos + 1);
function versiones() { const n = st.hist.length; $('versiones').replaceChildren(...st.hist.map((h, k) => [h, k]).slice(-8).reverse().map(([h, k]) => el('li', {}, el('button', { type: 'button', 'aria-pressed': String(k === st.pos), onclick: () => ir(k) }, h.que)))); $('versiones').hidden = n < 2; }

// ---- intención ----
function mapa() {
  const b = $('punto'), c = T.cerca(st.luz, st.tension, st.matices); b.style.left = (st.luz + 1) * 50 + '%'; b.style.top = (1 - st.tension) * 50 + '%'; $('lectura').textContent = `Aquí vive ${c[0].nombre}, cerca de ${c[1].nombre}.`;
  $('chips').replaceChildren(...T.MATICES.map(m => el('button', { type: 'button', id: 'm-' + m, 'aria-pressed': String(st.matices.includes(m)), onclick: () => { st.matices = st.matices.includes(m) ? st.matices.filter(x => x !== m) : [...st.matices, m]; mapa(); $('m-' + m).focus(); recordar(); } }, m)));
}
{
  const m = $('mapa'), pon = e => { const r = m.getBoundingClientRect(); st.luz = lim((e.clientX - r.left) / r.width * 2 - 1, -.94, .94); st.tension = lim(1 - (e.clientY - r.top) / r.height * 2, -.88, .88); mapa(); };
  m.onpointerdown = e => { e.preventDefault(); $('punto').focus(); m.setPointerCapture(e.pointerId); pon(e); m.onpointermove = pon; }; m.onpointerup = m.onpointercancel = () => { m.onpointermove = null; recordar(); };
  $('punto').onkeydown = e => { const d = { ArrowLeft: [-.1, 0], ArrowRight: [.1, 0], ArrowUp: [0, .1], ArrowDown: [0, -.1] }[e.key]; if (d) { e.preventDefault(); st.luz = lim(st.luz + d[0], -.94, .94); st.tension = lim(st.tension + d[1], -.88, .88); mapa(); recordar(); } };
}
$('texto').oninput = e => { st.texto = e.target.value; recordar(); };

// ---- Claude ----
const FALLO = { rate_limited: 'Claude está al límite de uso ahora mismo. Prueba dentro de un rato.', session_expired: 'Tu sesión de Claude ha caducado. Entra otra vez y repite.', refused: 'Claude no ha querido responder a eso. Dilo de otra forma.', invalid_json: 'La respuesta ha llegado incompleta. Inténtalo otra vez.' };
const CERRADO = ['not_granted', 'sampling_disabled', 'not_declared', 'capability_disabled', 'capability_removed'];
async function preguntar(prompt, que) {
  if (ocupado) { avisar('Claude sigue con lo anterior. Páralo o espera a que termine.', 4000); setTimeout(() => ocupado?.pinta(), 4000); return null; }
  const ctl = new AbortController(), t0 = Date.now(), pinta = () => avisar(`${que} ${Math.round((Date.now() - t0) / 1000)} s. Suele tardar entre medio minuto y dos.`, 0, ['Parar', () => ctl.abort()]), r = setInterval(pinta, 1000); ocupado = { pinta }; pinta();
  try { return await sample.json(prompt, { signal: ctl.signal, cache: false }); } finally { clearInterval(r); ocupado = null; $('aviso').hidden = true; }
}
const contexto = () => `${diccionario.length ? 'Diccionario personal (qué significa cada palabra para estas personas):\n' + diccionario.map(d => `- ${d.palabra}: ${d.significa}`).join('\n') + '\n' : ''}Quien lo usa no es músico y quien lo toca lo hace de oído: habla claro, en español, sin teoría sin explicar.`;
const sitio = () => `luz ${st.luz.toFixed(1)} (de -1 oscuro a 1 luminoso), tensión ${st.tension.toFixed(1)} (de -1 calma a 1 tensión), cerca de ${T.cerca(st.luz, st.tension, st.matices).slice(0, 2).map(s => s.nombre).join(' y ')}${st.matices.length ? ', matices: ' + st.matices.join(', ') : ''}`;
const cinta = (x, n) => String(x ?? '').slice(0, n);
function valido(p) { const o = M.construir(p); if (o.seg > 1200 || Object.values(o.pistas).flat().some(x => x.some(v => !Number.isFinite(v)))) throw new M.ErrorMusical('Partitura fuera de medida'); return p; }
const recetas = n => T.cerca(st.luz, st.tension, st.matices).slice(0, n).map(s => s.camino());
$('intencion').onsubmit = async e => {
  e.preventDefault(); const b = $('proponer'); let caminos = null, origen;
  if (sample) {
    b.disabled = true;
    try {
      const r = await preguntar(`Eres compositor. Propón tres caminos musicales distintos entre sí para esta intención.
Intención: ${st.texto || '(sin texto: guíate por el mapa)'}
Mapa emocional: ${sitio()}
${contexto()}
${FORMATO_Y}
Cada camino es una idea de UNA sección llamada "Idea" de 8 a 12 compases, con melodía original y memorable (un motivo que vuelve y cambia), colchón y bajo, y arpegio si ayuda. Los tres deben diferir en armonía, tempo, modo y forma de la melodía, no solo en tonalidad. Evita que una nota larga de la melodía quede a un semitono de una nota del acorde. No cites artistas ni copies melodías existentes.
Responde solo con un array JSON de tres objetos {"nombre": título corto y concreto, "siente": una frase, "produce": qué decisión musical lo consigue, en una frase sin tecnicismos, "riesgo": una frase, "partitura": {...}}.`, 'Claude está componiendo tres caminos.');
      if (!r) { b.disabled = false; return; }
      let malos = 0; caminos = (Array.isArray(r) ? r : []).slice(0, 3).flatMap(c => { try { const p = c.partitura; p.titulo = cinta(c.nombre || p.titulo, 60); p.intencion = st.texto; valido(p); return [{ nombre: p.titulo, siente: cinta(c.siente, 200), produce: cinta(c.produce, 300), riesgo: cinta(c.riesgo, 200), partitura: p }]; } catch { malos++; return []; } });
      const faltan = 3 - caminos.length; caminos.push(...recetas(faltan)); origen = `Claude los ha escrito para «${st.texto || T.cerca(st.luz, st.tension, st.matices)[0].nombre}».` + (faltan ? ` ${faltan === 1 ? 'Uno no cuadraba y lo he cambiado' : faltan + ' no cuadraban y los he cambiado'} por recetas de la página, al final de la lista.` : '');
    } catch (x) { b.disabled = false; if (x.code === 'cancelled') return; if (CERRADO.includes(x.code)) sinClaude(); else { avisar(FALLO[x.code] || 'Claude no ha respondido. Inténtalo otra vez.'); return; } }
    b.disabled = false;
  }
  if (!caminos) { caminos = recetas(3); for (const c of caminos) c.partitura.intencion = st.texto; origen = 'Recetas de la página, elegidas por el punto del mapa y los matices. Sin Claude no puedo leer tu texto.'; }
  if (sonando?.startsWith('c')) parar(); st.caminos = caminos; st.origen = origen; caminos.forEach(c => preparar(c.partitura)); verCaminos(); recordar(); $('caminos').scrollIntoView();
};
const FORMATO_Y = T.FORMATO;
function sinClaude() { sample = null; $('retocar').hidden = true; document.querySelector('a[href="#retocar"]').hidden = true; }

function dibujo(p, k) {
  const o = M.construir(p), mel = o.pistas.melodia || [], [c, ...f] = [['#98291f', '#64191a', '#c9452f'], ['#35545e', '#24404a', '#4b7581'], ['#a8562f', '#7c3a20', '#d47d45']][k % 3], ns = 'http://www.w3.org/2000/svg', s = document.createElementNS(ns, 'svg'); s.setAttribute('viewBox', '0 0 300 104'); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('aria-hidden', 'true'); s.style.setProperty('--c', c);
  const pon = (t, a) => { const e = document.createElementNS(ns, t); for (const q in a) e.setAttribute(q, a[q]); s.append(e); }, X = b => b / o.total * 300;
  o.lista.forEach((l, i) => { const h = 22 + M.pc(l.a.bajo) * 3.6; pon('rect', { x: X(l.b), y: 104 - h, width: X(l.d) + .5, height: h, fill: f[i % 2] }); });
  if (mel.length) { const lo = Math.min(...mel.map(m => m[2])), hi = Math.max(...mel.map(m => m[2]), lo + 1); let d = '', fin = -9; for (const [b, l, m] of mel) { const y = (78 - (m - lo) / (hi - lo) * 62).toFixed(1); d += `${b - fin < .3 ? 'L' : 'M'}${X(b).toFixed(1)} ${y}L${X(b + l).toFixed(1)} ${y}`; fin = b + l; } pon('path', { d, fill: 'none', stroke: '#bdeaf0', 'stroke-width': 3, 'vector-effect': 'non-scaling-stroke', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }); }
  return s;
}
function verCaminos() {
  $('origen').textContent = st.origen;
  $('lista').replaceChildren(...st.caminos.map((c, i) => el('article', {}, dibujo(c.partitura, i), el('div', {}, el('h3', {}, c.nombre), el('p', {}, c.siente), el('p', {}, c.produce), el('p', { className: 'riesgo' }, 'Riesgo: ' + c.riesgo), el('div', { className: 'fila' },
    el('button', { type: 'button', 'data-oir': i, onclick: () => { if (sonando === 'c' + i) return parar(); parar(); suena(M.construir(c.partitura), 'c' + i, 0); } }, 'Escuchar'),
    el('button', { type: 'button', className: 'fuerte', onclick: () => intento(() => { parar(); st.cursor = 0; st.sel = 0; aplicar(T.desarrollar(c.partitura, st.arco, st.minutos, st.sinperc), `${c.nombre}, desarrollada`, c.partitura); preparar(pieza(), true); $('mesa').scrollIntoView(); }) }, 'Desarrollar')))))); marcar();
}
function arcos() {
  const foco = document.activeElement?.id;
  $('arcos').replaceChildren(...Object.entries(T.ARCOS).map(([k, [n, filas]]) => { const ns = 'http://www.w3.org/2000/svg', s = document.createElementNS(ns, 'svg'), d = document.createElementNS(ns, 'path'); let x = 0, t = 'M0 34'; for (const [, w, a, b] of filas) { t += `L${x} ${34 - a * 31}L${x += w} ${34 - b * 31}`; } s.setAttribute('viewBox', '0 0 100 34'); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('aria-hidden', 'true'); d.setAttribute('d', t + `L${x} 34Z`); d.setAttribute('fill', 'var(--teja)'); s.append(d);
    return el('button', { type: 'button', id: 'arco-' + k, 'aria-pressed': String(st.arco === k), onclick: () => { st.arco = k; rearmar(`Arco: ${n.toLowerCase()}`); } }, s, n); })); if (foco?.startsWith('arco-')) $(foco)?.focus();
  $('minutos').value = st.minutos; $('min-o').textContent = `unos ${String(st.minutos).replace('.', ',')} min`; $('sinperc').checked = st.sinperc;
}
// rehace la pieza entera desde su idea
function rearmar(que) { intento(() => { const idea = ideaDe(); st.sel = 0; st.cursor = 0; aplicar(T.desarrollar(idea, st.arco, st.minutos, st.sinperc), que, idea); avisar(`${que}. He rehecho la pieza a partir de su idea; los retoques a mano están en Deshacer.`, 7000, ['Deshacer', () => { ir(st.pos - 1); $('aviso').hidden = true; }]); }); arcos(); }
$('minutos').oninput = e => $('min-o').textContent = `unos ${e.target.value.replace('.', ',')} min`; $('minutos').onchange = e => { st.minutos = +e.target.value; rearmar(`Duración: ${e.target.value.replace('.', ',')} min`); };
$('sinperc').onchange = e => { st.sinperc = e.target.checked; rearmar(st.sinperc ? 'Sin percusión' : 'Con percusión'); };

// ---- retocar ----
const REACCION = { 'Demasiado triste': 'quitar terceras menores (sus2, quintas), subir el registro, acortar los descensos', 'Demasiado bonito': 'una nota extraña sostenida, quitar un acorde de paso, dejar una frase sin responder', 'Muy previsible': 'cambiar solo el último acorde de la vuelta, una frase de 3 o 5 compases, retrasar una entrada', 'No engancha': 'motivo más corto con ritmo propio, repetirlo antes, menos notas', 'Demasiado resuelto': 'acabar en el grado 2, 4 o 7, evitar V-I, tónica con otro bajo', 'Más ancho': 'separar bajo y melodía, menos notas en el centro, armonía más lenta', 'Más frío': 'quintas y cuartas, dinámica uniforme, flux más extraño', 'Más tensión': 'bajo fijo bajo acordes que cambian, acelerar la armonía, fragmentar el motivo', 'No llega a ningún sitio': 'vaciar justo antes del punto más alto, reservar la nota más aguda, bajo que camina', 'Suena a otra cosa': 'mantener el mecanismo y cambiar intervalo inicial, ritmo del motivo y progresión' };
async function retocar(dicho, pista) {
  if (!sample) return; const p = pieza(), idea = st.hist[st.pos].idea;
  try {
    const r = await preguntar(`Eres compositor y revisas una partitura con quien la ha encargado. Reacción: «${dicho}».${pista ? `\nRecursos que suelen funcionar, en este orden: ${pista}.` : ''}
${contexto()}
${FORMATO_Y}
Cambia entre una y tres cosas, las que más se noten, y conserva todo lo demás igual: secciones, motivos y nombres. ${p.secciones.some(s => s.percusion) ? '' : 'No añadas percusión. '}No copies melodías existentes.
Partitura actual: ${JSON.stringify(p)}
Responde solo con JSON: {"cambios": [una frase clara por cambio, diciendo dónde está y qué se nota], "secciones": {"<índice desde 0>": sección completa ya cambiada, solo las que cambian}, "motivos": {...} solo si cambian, "bpm": solo si cambia}.`, 'Claude está retocando la pieza.');
    if (!r) return; if (pieza() !== p) { avisar('Has cambiado la pieza mientras Claude pensaba, así que no he aplicado su propuesta. Pídela otra vez.'); return; }
    const q = copia(p); for (const [i, s] of Object.entries(r.secciones || {})) { if (!q.secciones[i]) throw new M.ErrorMusical('índice'); q.secciones[i] = s; } if (r.motivos) q.motivos = { ...q.motivos, ...r.motivos }; if (r.bpm) q.bpm = r.bpm;
    if (JSON.stringify(q) === JSON.stringify(p)) { avisar('Claude no ha cambiado nada. Dile algo más concreto.'); return; }
    valido(q); const que = (Array.isArray(r.cambios) ? r.cambios : []).map(x => cinta(x, 240)).join(' ') || dicho; aplicar(q, `«${dicho}». ${que}`, idea); avisar(que, 16000, ['Deshacer', () => { ir(st.pos - 1); $('aviso').hidden = true; }]); $('retoque').value = '';
  } catch (x) { if (x.code === 'cancelled') return; if (CERRADO.includes(x.code)) { sinClaude(); avisar('Sin permiso para usar Claude, los retoques con palabras no están. El resto de la mesa funciona igual.'); } else avisar(FALLO[x.code] || (x.code ? 'Claude no ha respondido. Inténtalo otra vez.' : 'La propuesta de Claude no cuadraba musicalmente y la he descartado. Inténtalo otra vez.')); }
}
$('reacciones').replaceChildren(...Object.entries(REACCION).map(([k, v]) => el('button', { type: 'button', onclick: () => retocar(k, v) }, k)));
$('f-retoque').onsubmit = e => { e.preventDefault(); const t = $('retoque').value.trim(); if (t) retocar(t); };

// ---- para tocar ----
function musico() {
  const p = pieza(), C = obra.C, esc = M.MODOS[p.modo].map((s, i) => M.deletrear(p.tonica, s, i)), nota = m => { const e = esc.find(n => M.pc(n) === m % 12); return M.esp(e || ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B'][m % 12]); };
  const mel = obra.pistas.melodia || [], pri = []; for (const n of mel) { if (pri.length && n[0] - (pri.at(-1)[0] + pri.at(-1)[1]) > .6) break; pri.push(n); if (pri.length > 9) break; }
  $('tono').textContent = `${M.esp(p.tonica)} ${MODO_ES(p.modo)}, ${C} tiempos por compás, ${p.bpm} pulsos por minuto. Notas de la escala: ${esc.map(M.esp).join(', ')}.` + (pri.length ? ` El tema empieza con ${pri.map(n => nota(n[2])).join(', ')}.` : '');
  const grupos = new Map(); obra.secc.forEach((s, i) => {
    let a = obra.lista.filter(l => l.i === i); for (let n = 1; n <= a.length / 2; n++) if (a.length % n === 0 && a.every((x, k) => x.a.simbolo === a[k % n].a.simbolo && Math.abs(x.d - a[k % n].d) < 1e-6)) { a = a.slice(0, n); break; }
    const k = a.map(x => x.a.simbolo + x.d).join('|'); grupos.has(k) ? grupos.get(k).s.push(i) : grupos.set(k, { s: [i], a });
  });
  const dur = d => d === 1 ? '1 compás' : `${String(+d.toFixed(2)).replace('.', ',')} compases`;
  $('acordes').replaceChildren(...[...grupos.values()].map(g => el('div', { 'data-s': g.s.join(' ') }, el('h3', {}, g.s.map(i => obra.secc[i].nom).join(', ')), el('ol', {}, ...g.a.map(l => el('li', {}, el('b', {}, l.a.simbolo), el('span', {}, l.a.nombres.map(M.esp).join(' ')), el('small', {}, `Mano izquierda: ${M.esp(l.a.bajo)}`), el('small', {}, dur(l.d / C))))))));
  mudo = -1; const av = M.revisar(obra); $('avisos').replaceChildren(...[...av.slice(-1), ...av.slice(0, -1).slice(0, 6)].map(x => el('li', {}, x)));
}

// ---- llevárselo ----
async function copiar(t, que) { $('copiado').value = t; try { await navigator.clipboard.writeText(t); avisar(que); } catch { $('manual').open = true; $('copiado').focus(); $('copiado').select(); avisar('El navegador no me deja copiar. Te he dejado el texto seleccionado para que lo copies tú.'); } }
const nomArch = () => (pieza().titulo.normalize('NFD').replace(/[^\w ]/g, '').trim().replace(/ +/g, '_').toLowerCase() || 'pieza').slice(0, 50);
$('suno').onclick = () => copiar(T.suno(pieza(), st.neutro), 'Copiado. Pega cada bloque en su campo de Suno.');
$('encargo').onclick = () => copiar(`Usa la skill taller-compositivo con esta partitura, que viene de la interfaz. Guárdala como ${nomArch()}.json y genera con componer.py: sonido ${st.neutro ? 'neutro' : 'cs80'}, con stems. Después analiza la mezcla y haz el mastering de trabajo con master.py. No cambies la música sin preguntarme. Lo que más me importa es el audio: entrégame primero el WAV del máster y el de la maqueta, para escucharlos. Después los stems, el MIDI y la ficha.${diccionario.length ? '\n\nNuestro diccionario:\n' + diccionario.map(d => `- ${d.palabra}: ${d.significa}`).join('\n') : ''}\n\n\`\`\`json\n${JSON.stringify(pieza())}\n\`\`\``, 'Copiado. Pégalo en una conversación de Claude con la skill activada.');
function ficha() {
  const p = pieza(); return `# ${p.titulo}\n\n${p.intencion || ''}\n\n${$('tono').textContent}\n\n| Sección | Empieza | Compás | Fuerza | Qué se siente | Por qué |\n|---|---|---|---|---|---|\n${obra.secc.map(s => `| ${s.nom} | ${min(s.t * obra.spb)} | ${s.t / obra.C + 1} | ${Math.round(s.i * 100)} % a ${Math.round((s.f ?? s.i) * 100)} % | ${s.s.sensacion || ''} | ${s.s.por_que || ''} |`).join('\n')}\n\n## Acordes\n\n${[...$('acordes').children].map(d => `**${d.querySelector('h3').textContent}**\n\n${[...d.querySelectorAll('li')].map(l => `- ${l.querySelector('b').textContent}: ${l.querySelector('span').textContent}. ${[...l.querySelectorAll('small')].map(x => x.textContent).join('. ')}`).join('\n')}`).join('\n\n')}\n\n## Ableton\n\n1. Pon el tempo a ${p.bpm} antes de importar.\n2. Arrastra el .mid a la vista Arrangement: sale una pista por capa.\n3. La maqueta completa en WAV la genera la skill.\n`;
}
async function bajar(b, soloAudio) {
  const t = b.textContent; b.disabled = true;
  try {
    const p = pieza(), n = nomArch(), f = soloAudio ? [] : [{ nombre: n + '.mid', datos: M.midi(p, obra) }, { nombre: n + '.json', datos: JSON.stringify(p, null, 1) }, { nombre: 'ficha.md', datos: ficha() }, { nombre: 'suno.txt', datos: T.suno(p, st.neutro) }];
    if (soloAudio) { b.textContent = 'Generando audio'; const r = setInterval(() => { if (haciendo) b.textContent = `Generando audio, ${Math.round(haciendo.parte * 100)} %`; }, 300); try { const h = await preparar(p, true); f.push(h.wav ? { nombre: n + '.wav', datos: h.wav } : { nombre: n + '.mp3', datos: new Uint8Array(await (await fetch(h.url)).arrayBuffer()) }); } finally { clearInterval(r); } }
    const z = M.zip(f); b.textContent = 'Guardando';
    if (downloads) await downloads.save({ filename: n + (soloAudio ? '_wav' : '') + '.zip', data: z }); else { const a = el('a', { href: URL.createObjectURL(z), download: n + (soloAudio ? '_wav' : '') + '.zip' }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1e4); }
    avisar(soloAudio ? 'Guardado. Abre el .zip y dentro tienes el audio.' : 'Paquete guardado.');
  } catch (x) { if (x.code !== 'declined') avisar(x.code === 'rate_limited' ? 'Ya hay una descarga esperando respuesta.' : 'Aquí no puedo guardar archivos. Abre la página en un navegador, o usa Copiar encargo, que lleva la partitura entera.'); }
  b.disabled = false; b.textContent = t;
}
$('wav').onclick = e => bajar(e.currentTarget, true); $('bajar').onclick = e => bajar(e.currentTarget, false);
$('abrir').onclick = () => { let p; try { p = JSON.parse($('pegar').value.replace(/^[^{]*/, '').replace(/[^}]*$/, '')); } catch { return avisar('Ese texto no es una partitura. Pega el archivo .json entero.'); } intento(() => { valido(p); st.sel = 0; st.cursor = 0; aplicar(p, `${p.titulo}, abierta`, null); $('pegar').value = ''; $('mesa').scrollIntoView(); }); };

// ---- memoria ----
const local = (k, v) => { try { if (v) localStorage.setItem('taller-' + k, JSON.stringify(v)); return JSON.parse(localStorage.getItem('taller-' + k) || '[]'); } catch { return v || []; } };
const nuevoId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
async function guardar(col, d) { if (db) await db.doc(`${col}/${d.id}`).set(d); else { const l = [...(col === 'piezas' ? piezas : diccionario).filter(x => x.id !== d.id), d]; local(col, l); col === 'piezas' ? piezas = l : diccionario = l; memoria(); } }
async function borrar(col, id) { try { if (db) await db.doc(`${col}/${id}`).delete(); else { const l = (col === 'piezas' ? piezas : diccionario).filter(x => x.id !== id); local(col, l); col === 'piezas' ? piezas = l : diccionario = l; memoria(); } } catch { avisar('No he podido borrarlo. Puede que no tengas permiso para editar.'); } }
function memoria() {
  $('dicc').replaceChildren(...[...diccionario].sort((a, b) => cinta(a.palabra).localeCompare(cinta(b.palabra))).map(d => el('div', {}, el('span', {}, el('dt', {}, cinta(d.palabra, 40)), el('dd', {}, cinta(d.significa, 200))), el('button', { type: 'button', 'aria-label': `Borrar ${cinta(d.palabra, 40)}`, onclick: () => borrar('diccionario', d.id).then(() => avisar(`«${cinta(d.palabra, 40)}» borrada.`, 9000, ['Recuperar', () => { $('aviso').hidden = true; guardar('diccionario', d); }])) }, 'Borrar'))));
  $('piezas').replaceChildren(...[...piezas].sort((a, b) => (b.fecha || 0) - (a.fecha || 0)).map(d => el('li', {}, el('span', {}, `${cinta(d.titulo, 60)}, ${new Date(d.fecha || 0).toLocaleDateString('es')}`), el('button', { type: 'button', onclick: () => intento(() => { const p = valido(JSON.parse(d.partitura)); st.sel = 0; st.cursor = 0; aplicar(p, `${p.titulo}, guardada`, null); $('mesa').scrollIntoView(); }) }, 'Abrir'), el('button', { type: 'button', 'aria-label': `Borrar ${cinta(d.titulo, 60)}`, onclick: () => borrar('piezas', d.id).then(() => avisar(`«${cinta(d.titulo, 60)}» borrada.`, 9000, ['Recuperar', () => { $('aviso').hidden = true; guardar('piezas', d); }])) }, 'Borrar'))));
  $('donde').textContent = db ? 'Se guardan en esta página. Quien tenga acceso a ella también las ve.' : 'De momento se guardan solo en este navegador.';
}
$('f-dicc').onsubmit = async e => { e.preventDefault(); const a = $('palabra'), b = $('significa'); if (!a.value.trim() || !b.value.trim()) return avisar('Faltan la palabra o lo que significa.'); try { const ya = diccionario.find(d => cinta(d.palabra).toLowerCase() === a.value.trim().toLowerCase()); await guardar('diccionario', { id: ya?.id || nuevoId(), palabra: a.value.trim(), significa: b.value.trim() }); a.value = b.value = ''; a.focus(); } catch { avisar('No he podido guardarlo. Puede que no tengas permiso para editar.'); } };
$('guardar').onclick = async () => { try { await guardar('piezas', { id: nuevoId(), titulo: pieza().titulo, fecha: Date.now(), partitura: JSON.stringify(pieza()) }); avisar('Pieza guardada.'); } catch { avisar('No he podido guardarla. Puede que no tengas permiso para editar.'); } };

// los marcos que no admiten envíos de formulario no avisan: se atienden el botón y la tecla Intro
for (const f of document.querySelectorAll('form')) { const va = e => { e.preventDefault(); f.onsubmit(e); }, b = f.querySelector('.fuerte'); b.type = 'button'; b.onclick = va; f.querySelectorAll('input').forEach(i => i.addEventListener('keydown', e => { if (e.key === 'Enter') va(e); })); }

// ---- arranque ----
function empezar(previo) {
  let g = previo?.hist ? previo : null; if (!g) try { g = JSON.parse(localStorage.getItem('taller')); } catch { }
  if (g?.hist?.length) { const antes = st; try { st = { ...st, ...g }; g.hist.forEach(h => M.construir(h.p)); st.caminos.forEach(c => M.construir(c.partitura)); } catch { st = antes; } }
  $('texto').value = st.texto; diccionario = local('diccionario'); piezas = local('piezas'); mapa(); ver(); verCaminos(); memoria(); if (!window.claude) sinClaude();
  new ResizeObserver(() => { paisaje(); asas(); }).observe($('paisaje'));
}
addEventListener('visibilitychange', () => { if (!document.hidden) marco(); });
window.claude?.hot?.snapshot?.(() => st); window.claude?.hot?.ready ? window.claude.hot.ready(empezar) : empezar(window.claude?.hot?.data);
window.claude?.use?.('sample').then(s => s ? sample = s : sinClaude()).catch(sinClaude);
window.claude?.use?.('downloads').then(d => downloads = d).catch(() => { });
window.claude?.use?.('db').then(d => {
  if (!d) return; const llega = (col, pon) => d.collection(col).onSnapshot(s => { pon(s.docs.map(x => x.data())); db = d; memoria(); }, () => avisar('No he podido leer lo guardado en la página.'));
  llega('diccionario', v => diccionario = v); llega('piezas', v => piezas = v);
}).catch(() => { });
}
