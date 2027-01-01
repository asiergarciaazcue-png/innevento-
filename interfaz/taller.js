// De la sensación a la idea, y de la idea a la pieza entera. Sin tocar la pantalla.
{
// luz y tension van de -1 a 1. rasgos: matices que acercan la receta.
const f = (inicio, ...notas) => ({ inicio, notas });
const idea = (siente, produce, tonica, modo, bpm, acordes, melodia, mas = {}) => {
  const C = mas.pulsos || 4, compases = acordes.reduce((a, x) => a + x[1], 0);
  return { titulo: '', tonica, modo, bpm, pulsos_compas: C, secciones: [{ nombre: 'Idea', compases, intensidad: mas.i ?? .4, sensacion: siente, por_que: produce, acordes, capas: ['pad', 'bajo', ...(mas.arpegio ? ['arpegio'] : []), ...(mas.pulso ? ['pulso'] : []), 'melodia'], ...(mas.pedal ? { bajo_pedal: mas.pedal } : {}), ...(mas.arpegio ? { arpegio: { orden: mas.arpegio, paso: .5 } } : {}), ...(mas.pulso ? { pulso: { paso: mas.pulso } } : {}), melodia }] };
};
const u = (...a) => a.map(x => [x, 1]);
const SENSACIONES = [
  ['nostalgia cálida', .45, -.35, 'nostálgico íntimo', 'El verano de otro', 'Un recuerdo feliz que ya no vuelve.', 'Un acorde alegre se vuelve menor en el tercer compás: cambia una nota y la melodía parece otra.', 'Puede empalagar si se adorna.', ['F', 'mayor', 66, u('Fmaj9', 'Bbmaj7', 'Bbm6', 'F/A', 'Dm7', 'Gm9', 'Bbm6', 'Bbmaj7'), [f(0, [3, 1], [8, 2], [7, 1], [6, 2], [5, 2]), f(16, [8, 1], [10, 2], [9, 1], [9, 1], [8, 1], [6, 2]), f(28, [6, 2], [8, 2])]]],
  ['pérdida', -.5, -.2, 'nostálgico frágil', 'La silla vacía', 'Algo se va y no se puede sujetar.', 'El bajo desciende y cada frase de la melodía cae con él.', 'Puede caer en el melodrama.', ['A', 'menor', 58, u('Am', 'G', 'Fmaj7', 'E7sus4', 'Am', 'G6', 'Fmaj7', 'Dm9'), [f(0, [8, 1], [7, 1], [5, 2], [7, 1], [5, 1], [4, 2]), f(16, [10, 2], [9, 1], [8, 1], [9, 3], [7, 1]), f(24, [8, 2], [7, 1], [5, 1], [4, 4])]]],
  ['vacío', -.4, -.85, 'frío inmenso', 'Nadie en casa', 'Un espacio grande donde falta alguien.', 'Los acordes no dicen si son alegres o tristes y la melodía casi no habla.', 'Que parezca que no pasa nada.', ['D', 'dorico', 50, [['Dsus2', 2], ['Csus2', 2], ['Dsus2', 2], ['Gsus2', 2]], [f(2, [5, 2], [9, 3]), f(18, [8, 1], [5, 4]), f(26, [4, 2], [5, 3])], { pedal: 'D', i: .28 }]],
  ['inmensidad', .5, .2, 'inmenso', 'Desde muy arriba', 'Asombro ante algo enorme.', 'Aparece un acorde de otra tonalidad, como si se abriera una puerta, y las notas son muy largas.', 'Puede sonar a épica de tráiler.', ['D', 'lidio', 60, [['Dmaj7', 2], ['E/D', 2], ['F#m7', 1], ['Bbmaj7', 2], ['Aadd9', 1]], [f(0, [5, 2], [8, 2], [9, 4]), f(8, [11, 3], [9, 5]), f(16, [10, 2], [12, 2], [12, 2], [8, 6]), f(28, [9, 4])], { i: .5 }]],
  ['inquietud', -.7, .75, 'extraño mecánico', 'Detrás de la pared', 'Algo no encaja y no sabes qué.', 'Dos notas pegadas se rozan sin parar sobre un bajo que no se mueve.', 'Puede sonar a cliché de terror.', ['E', 'frigio', 84, u('Em', 'F', 'Em', 'Fmaj7', 'Em', 'F', 'Dm', 'Em'), [f(0, [1, .5], [2, .5], [1, 2]), f(8, [5, .5], [6, .5], [5, 2]), f(16, [5, .5], [6, .5], [5, 1], [3, 2], [2, 3]), f(28, [8, 3])], { pedal: 'E', arpegio: [0, 2, 1, 2], i: .5 }]],
  ['extrañeza fría', -.35, .25, 'frío extraño mecánico', 'Copia exacta', 'Precisión sin nadie dentro.', 'El mismo acorde salta siempre la misma distancia, sin casa a la que volver.', 'Puede resultar demasiado distante.', ['C', 'dorico', 72, u('Csus4', 'Ebsus4', 'F#sus4', 'Asus4', 'Csus4', 'Ebsus4', 'F#sus4', 'Asus4'), [f(0, ['G4', 1], ['C5', 1], ['F5', 2], ['Bb4', 1], ['Eb5', 1], ['Ab5', 2]), f(16, ['G4', 1], ['C5', 1], ['F5', 2], ['Ab5', 4])], { arpegio: [0, 1, 2, 3], i: .42 }]],
  ['anhelo', .15, .45, 'nostálgico inevitable', 'Casi', 'Estar a punto, una y otra vez.', 'La armonía pide llegar a casa y nunca llega; la melodía sube y se queda en la puerta.', 'Puede frustrar si no cede nunca.', ['G', 'mayor', 70, u('Cmaj7', 'D7sus4', 'Em7', 'D/F#', 'Cmaj7', 'D7sus4', 'Bm7', 'Cadd9'), [f(0, [5, 1], [8, 1], [9, 2], [10, 3], [9, 1]), f(16, [5, 1], [8, 1], [9, 2], [10, 1], [11, 1], [12, 2]), f(28, [12, 4])], { i: .5 }]],
  ['esperanza', .85, .05, 'inmenso', 'Primera claridad', 'Algo empieza a ir bien.', 'Empieza en menor y acaba en mayor; cada frase llega un poco más arriba.', 'Puede sonar a anuncio.', ['C', 'mayor', 84, u('Am7', 'Fmaj7', 'C', 'G/B', 'Am7', 'Abmaj7', 'Bb6', 'Cadd9'), [f(0, [5, 2], [6, 2], [8, 3], [5, 1]), f(8, [10, 2], [9, 1], [8, 1], [9, 4]), f(16, [10, 2], [12, 2], [12, 3], [8, 1]), f(24, [9, 2], [12, 2], [10, 4])], { arpegio: [0, 1, 2, 3], i: .5 }]],
  ['ternura', .7, -.75, 'íntimo frágil', 'En voz baja', 'Cuidar sin hacer ruido.', 'Se balancea de tres en tres y la melodía da pasos pequeños.', 'Puede parecer una nana.', ['D', 'mayor', 92, [['Dadd9', 2], ['G/D', 2], ['Em7', 2], ['Gmaj7', 2]], [f(0, [3, 2], [2, 1], [1, 3]), f(6, [4, 2], [3, 1], [2, 3]), f(12, [5, 2], [4, 1], [2, 3]), f(18, [3, 6])], { pulsos: 3, arpegio: [0, 1, 2], i: .3 }]],
  ['fatalidad', -.9, .4, 'inevitable mecánico', 'Ya estaba escrito', 'Avanzar sin poder elegir.', 'Un motivo corto insiste sobre un latido que no se detiene.', 'Puede hacerse monótono.', ['F', 'menor', 76, u('Fm', 'Dbmaj7', 'Fm', 'Ebsus4', 'Fm', 'Dbmaj7', 'Bbm', 'Cm7'), [f(0, [5, 1], [6, .5], [5, .5], [3, 2], [5, 1], [4, .5], [3, .5], [1, 2]), f(16, [5, 1], [6, .5], [5, .5], [3, 2], [5, 1], [4, .5], [3, .5], [1, 2]), f(24, [6, 2], [4, 2], [5, 4])], { pulso: 1, i: .55 }]],
  ['euforia', .9, .85, 'inmenso', 'Todo a la vez', 'El cuerpo va por delante.', 'Cambia de acorde en cada compás y la melodía salta fuera del tiempo fuerte.', 'Puede quedarse en la superficie.', ['E', 'mixolidio', 122, u('E', 'Dadd9', 'A', 'E/G#', 'E', 'Dadd9', 'A', 'E/G#'), [0, 16].map(k => f(k, [5, .5], [8, 1], [9, .5], [10, 2], [9, 1], [8, 1], [7, 2], [8, 2], [11, 2], [12, 3], [10, 1])), { arpegio: [0, 2, 1, 3], pulso: .5, i: .75 }]],
  ['misterio', -.1, -.25, 'extraño íntimo', 'Una luz al fondo', 'Curiosidad sin respuesta.', 'Frases que preguntan y silencios donde tocaría contestar.', 'Puede quedar indefinido.', ['B', 'dorico', 63, [['Bm9', 2], ['Eadd9', 2], ['Gmaj7', 2], ['F#m7', 2]], [f(3, [5, 1], [7, 1], [9, 3]), f(11, [8, 1], [6, 4]), f(19, [7, 1], [5, 1], [3, 3]), f(27, [4, 1], [2, 4])], { i: .35 }]],
].map(([nombre, luz, tension, rasgos, titulo, siente, produce, riesgo, r]) => ({ nombre, luz, tension, rasgos: rasgos.split(' '), camino: () => ({ nombre: titulo, siente, produce, riesgo, partitura: { ...structuredClone(idea(siente, produce, ...r)), titulo } }) }));
const MATICES = ['Nostálgico', 'Frío', 'Íntimo', 'Inmenso', 'Extraño', 'Inevitable', 'Mecánico', 'Frágil'];
const cerca = (luz, tension, matices = []) => SENSACIONES.map(s => ({ s, d: Math.hypot(s.luz - luz, s.tension - tension) - .4 * matices.filter(m => s.rasgos.includes(m.toLowerCase())).length })).sort((a, b) => a.d - b.d).map(x => x.s);

// [nombre, parte, intensidad, intensidad final, capas, qué se siente, por qué]
// p colchón, b bajo, a arpegio, u pulso, m melodía, s solo la primera frase, M melodía una octava arriba, c segunda voz, x percusión, f flux, v vacío final
const ARCOS = {
  muralla: ['Muralla', [
    ['Niebla', 8, .1, .15, 'pf', 'Todavía no hay nadie', 'Solo el colchón y una voz extraña'], ['La primera voz', 8, .2, .2, 'ps', 'Alguien aparece', 'El tema, solo y suave'], ['Tejido', 17, .28, .4, 'pbam', 'Empieza a moverse', 'Entran el bajo y el arpegio'],
    ['Primera ola', 9, .48, .6, 'pbauMc', 'Parece que va a llegar', 'Un primer pico que no es el definitivo'], ['Repliegue', 9, .22, .22, 'psf', 'Se retira', 'Vaciar aquí hace más grande lo que viene'], ['Ascenso', 17, .36, .84, 'pbaucfv', 'Ya no se puede parar', 'Crece sin melodía y se corta un instante'],
    ['Muralla', 17, .96, 1, 'pbauMcx', 'Todo a la vez', 'Todas las capas y el tema en lo más alto'], ['Derrumbe', 4, .7, .3, 'pb', 'Cae', 'Se apaga por capas'], ['Lo que queda', 11, .15, .1, 'ps', 'El mismo sitio, sin nadie', 'Vuelve la primera frase, sola']]],
  ola: ['Una sola ola', [['Orilla', 15, .2, .25, 'ps', 'Calma', 'El tema se presenta solo'], ['Mar adentro', 25, .3, .45, 'pbam', 'Te vas alejando', 'El suelo empieza a moverse'], ['Subida', 25, .5, .8, 'pbaumc', 'Ya no haces pie', 'Cada vuelta añade algo'], ['Cresta', 15, .85, .85, 'pbauMcx', 'Arriba', 'El punto más alto, hacia dos tercios de la pieza'], ['Espuma', 20, .35, .2, 'pmf', 'Vuelve el agua', 'Se queda la melodía']]],
  meseta: ['Meseta', [['Llegada', 15, .32, .38, 'pbf', 'Entrar en un lugar', 'Se monta el ambiente'], ['Estancia', 30, .4, .42, 'pbam', 'Estar', 'Nada empuja hacia delante'], ['Otra luz', 25, .42, .4, 'pbmc', 'El mismo sitio a otra hora', 'Cambian las capas, no la fuerza'], ['Salida', 30, .38, .28, 'psf', 'Marcharse despacio', 'Se vacía sin conclusión']]],
  caida: ['Caída', [['De golpe', 20, .85, .8, 'pbauMcx', 'Empieza en lo más alto', 'Sin preparación'], ['Grietas', 30, .65, .5, 'pbaum', 'Algo cede', 'Se pierde una capa'], ['Descenso', 25, .42, .28, 'pbmf', 'Ya no se sujeta', 'Queda el esqueleto'], ['Suelo', 25, .2, .1, 'ps', 'Silencio casi', 'Una frase y nada más']]],
  montanas: ['Dos montañas', [['Base', 12, .2, .25, 'ps', 'Antes de empezar', 'El tema, solo'], ['Primera subida', 18, .35, .6, 'pbam', 'Hay un camino', 'Crece con paso firme'], ['Primera cima', 12, .68, .68, 'pbaumc', 'Parecía la meta', 'Un clímax que se queda corto'], ['Valle', 16, .22, .25, 'pmf', 'Respirar', 'Hay que bajar para volver a subir'], ['Segunda subida', 18, .4, .8, 'pbaucv', 'Con lo que queda', 'Sube sin melodía'], ['Segunda cima', 14, .95, .95, 'pbauMcx', 'Ahora sí', 'El tema vuelve más agudo'], ['Bajada', 10, .3, .12, 'ps', 'Mirar atrás', 'La primera frase otra vez']]],
};
const largoDe = (ev, p) => (ev.notas || p.motivos?.[ev.motivo] || []).slice(...(ev.fragmento || [0])).reduce((a, n) => a + n[1], 0) * (ev.aumentar ?? 1);
// repite o recorta la vuelta de acordes hasta llenar n compases
function llenar(acordes, n) { const o = []; let falta = n; for (let k = 0; falta > 1e-6; k++) { const [x, d] = acordes[k % acordes.length], q = Math.min(d, falta); o.push([x, q]); falta -= q; } return o; }
function frases(evs, ciclo, largo, p, extra = {}) {
  const o = []; for (let t = 0; t < largo; t += ciclo) for (const e of evs) { const i = t + (e.inicio || 0); if (i + largoDe(e, p) <= largo + 1e-6) o.push({ ...structuredClone(e), ...extra, inicio: i }); }
  if (!o.length && evs.length && largoDe(evs[0], p) <= largo) o.push({ ...structuredClone(evs[0]), ...extra, inicio: 0 });
  return o;
}
// segunda voz: una nota larga del acorde por cambio, moviéndose lo menos posible
function segundaVoz(acordes, p) {
  let prev = 60; const notas = acordes.map(([x, d]) => {
    const a = new Musica.Acorde(x, p.tonica), c = a.nombres.slice(0, 3).flatMap(n => [3, 4].map(o => [n + o, Musica.gradoAMidi(n + o, p.tonica, p.modo, 4)])).filter(c => c[1] >= 53 && c[1] <= 67).sort((m, n) => Math.abs(m[1] - prev) - Math.abs(n[1] - prev))[0];
    prev = c[1]; return [c[0], d * (p.pulsos_compas || 4)];
  });
  return [{ notas, inicio: 0 }];
}
const percusion = (p, fuerte) => { const C = p.pulsos_compas || 4, pat = (...k) => Array.from({ length: C * 2 }, (_, i) => k.includes(i) ? 'x' : '.').join(''); return { bombo: pat(0, C + 1), caja: pat(C), ...(fuerte ? { hat: 'x'.repeat(C * 2), golpe: [1] } : {}) }; };
const gestoVoz = largo => ({ tipo: 'voz', inicio: largo * .25, dur: largo * .7, puntos: [[0, 1], [largo * .4, 5], [largo * .7, 4]], extraneza: .5, octava: 0, volumen: .7 });
// la idea de una pieza ya hecha: la sección con más melodía
function extraerIdea(p) {
  const s = [...p.secciones].filter(x => x.melodia?.length).sort((a, b) => b.melodia.length - a.melodia.length)[0] || p.secciones[0], q = structuredClone(p), ciclo = s.acordes.reduce((a, x) => a + x[1], 0);
  const s2 = { nombre: 'Idea', compases: ciclo, intensidad: .45, sensacion: s.sensacion || '', por_que: s.por_que || '', acordes: structuredClone(s.acordes), capas: ['pad', 'bajo'] }, C = p.pulsos_compas || 4;
  const mel = (s.melodia || []).filter(e => (e.inicio || 0) + largoDe(e, p) <= ciclo * C + 1e-6).map(e => ({ ...structuredClone(e), octava: 0 })); if (mel.length) { s2.melodia = mel; s2.capas.push('melodia'); }
  for (const k of ['arpegio', 'bajo_pedal']) if (s[k]) s2[k] = structuredClone(s[k]);
  q.secciones = [s2]; return q;
}
function desarrollar(ideaP, arco, minutos, sinPerc) {
  const base = ideaP.secciones[0], p = structuredClone(ideaP), C = p.pulsos_compas || 4, ciclo = base.acordes.reduce((a, x) => a + x[1], 0), total = minutos * p.bpm / C, mel = base.melodia || [];
  p.secciones = ARCOS[arco][1].map(([nombre, parte, i, j, capas, sensacion, por_que]) => {
    const q = total * parte / 100, n = Math.max(2, q >= 6 ? 4 * Math.round(q / 4) : 2 * Math.round(q / 2)), largo = n * C, t = x => capas.includes(x), s = { nombre, compases: n, intensidad: i, intensidad_fin: j, sensacion, por_que, acordes: llenar(base.acordes, n), capas: ['pad'] };
    if (t('b')) s.capas.push('bajo'); if (base.bajo_pedal) s.bajo_pedal = base.bajo_pedal;
    if (t('a')) { s.capas.push('arpegio'); s.arpegio = structuredClone(base.arpegio || { orden: [0, 2, 1, 3], paso: .5 }); }
    if (t('u')) { s.capas.push('pulso'); s.pulso = { paso: .5 }; }
    const solo = frases(mel, ciclo * C, largo, p).slice(0, 1), m = t('s') ? solo : t('M') ? frases(mel, ciclo * C, largo, p, { octava: 1 }) : t('m') ? frases(mel, ciclo * C, largo, p) : [];
    if (m.length) { s.capas.push('melodia'); s.melodia = m; }
    if (t('c')) { s.capas.push('contra'); s.contra = segundaVoz(s.acordes, p); }
    if (t('x') && !sinPerc) { s.capas.push('percusion'); s.percusion = percusion(p, true); }
    if (t('v')) s.vacio_final = Math.min(2, largo / 4);
    if (t('f')) s.flux = [t('v') ? { tipo: 'metal', inicio: largo * .5, dur: largo * .5 - 2, nota: 1, extraneza: .6, volumen: .8 } : gestoVoz(largo)];
    return s;
  });
  return p;
}
function medir(s, n, p) { // cambia los compases de una sección y deja dentro solo lo que cabe
  const C = p.pulsos_compas || 4, largo = n * C, o = structuredClone(s), antes = s.compases * C; o.compases = n; o.acordes = llenar(s.acordes, n);
  for (const k of ['melodia', 'contra']) if (o[k]) { o[k] = k === 'contra' && s.contra.length === 1 && s.contra[0].notas ? segundaVoz(o.acordes, p) : frases(s[k], antes, largo, p); if (!o[k].length) { delete o[k]; o.capas = o.capas.filter(c => c !== k); } }
  if (o.flux) { o.flux = o.flux.filter(e => (e.inicio || 0) + e.dur <= largo); if (!o.flux.length) delete o.flux; }
  if (o.percusion?.golpe) o.percusion.golpe = o.percusion.golpe.filter(c => c <= n); if (o.vacio_final >= largo) delete o.vacio_final; return o;
}
function conmutar(p, i, capa, idea) { // enciende o apaga una capa; devuelve la pieza nueva
  const q = structuredClone(p), s = q.secciones[i], C = q.pulsos_compas || 4, largo = s.compases * C; s.capas ||= ['pad', 'bajo', 'melodia'];
  if (capa === 'flux') { if (s.flux?.length) delete s.flux; else s.flux = [gestoVoz(largo)]; return q; }
  if (s.capas.includes(capa)) { s.capas = s.capas.filter(c => c !== capa); if (['melodia', 'contra', 'percusion'].includes(capa)) delete s[capa]; return q; }
  if (capa === 'melodia') {
    const b = idea?.secciones[0]; let m = b?.melodia ? frases(b.melodia.map(e => e.motivo ? { ...e, motivo: undefined, notas: idea.motivos[e.motivo] } : e), b.acordes.reduce((a, x) => a + x[1], 0) * C, largo, idea) : []; m = JSON.parse(JSON.stringify(m));
    if (!m.length) m = [{ inicio: 0, notas: [[5, Math.min(largo, 4)]] }]; s.melodia = m;
  } else if (capa === 'contra') s.contra = segundaVoz(llenar(s.acordes, s.compases), q); else if (capa === 'percusion') s.percusion = percusion(q, s.intensidad > .6);
  s.capas.push(capa); return q;
}
const INGLES = { mayor: 'major', jonico: 'major', menor: 'minor', eolico: 'minor', dorico: 'dorian', frigio: 'phrygian', lidio: 'lydian', mixolidio: 'mixolydian', locrio: 'locrian', menor_armonica: 'harmonic minor', menor_melodica: 'melodic minor', frigio_dominante: 'phrygian dominant', lidio_dominante: 'lydian dominant', doble_armonica: 'double harmonic' };
function suno(p, neutro) {
  const S = p.secciones, perc = S.some(s => s.percusion), flux = S.some(s => s.flux), tope = Math.max(...S.map(s => Math.max(s.intensidad, s.intensidad_fin ?? 0))), k = S.findIndex(s => Math.max(s.intensidad, s.intensidad_fin ?? 0) === tope);
  const estilo = ['instrumental', tope > .85 ? 'cinematic post-rock dynamics' : 'cinematic ambient', neutro ? 'warm analog synthesizers' : 'vintage 1980s analog polysynth, expressive brass-like lead with slow filter swells', flux && 'cold uncanny gliding electronic textures, metallic resonances', 'long dark hall reverb', perc ? 'slow heavy drums at the peaks' : 'no drums', tope > .85 && 'slow build from near silence to a massive wall of sound', `${p.bpm} BPM`, `${p.tonica} ${INGLES[p.modo]}`, `${p.pulsos_compas || 4}/4`].filter(Boolean).join(', ');
  const nom = { pad: 'soft pads', bajo: 'deep bass', arpegio: 'arpeggio', pulso: 'pulsing chords', melodia: 'lead theme', contra: 'counter melody', percusion: 'drums' };
  const est = S.map((s, i) => { const a = s.intensidad, b = s.intensidad_fin ?? a, t = i === k ? 'Climax' : i === 0 ? 'Intro' : i === S.length - 1 ? 'Outro' : b - a > .2 ? 'Build' : a < .3 ? 'Breakdown' : s.melodia ? 'Theme' : 'Interlude'; return `[${t}: ${(s.capas || []).map(c => nom[c]).join(', ')}${b - a > .1 ? ', growing' : a - b > .1 ? ', fading' : ''}${s.vacio_final ? ', sudden silence at the end' : ''}]`; }).join('\n');
  return `STYLE\n${estilo}\n\nEXCLUDE\nvocals, choir${perc ? '' : ', drums, percussion'}, trailer hits, synthwave drum machine\n\nSTRUCTURE\n${est}`;
}
const FORMATO = `FORMATO DE PARTITURA (JSON). Campos: titulo, intencion, tonica ("F#"), modo (${Object.keys(Musica.MODOS).join('|')}), bpm, pulsos_compas, motivos (opcional: {"M":[[grado,pulsos],...]}), secciones.
Sección: nombre, compases, intensidad (0-1), intensidad_fin (0-1, opcional), vacio_final (pulsos de silencio al final, opcional), sensacion, por_que, acordes [["Am9",compases],...], capas (de: melodia, contra, pad, bajo, arpegio, pulso, percusion), melodia y contra: [{"inicio":pulso,"motivo":"M" o "notas":[[grado,pulsos],...],"transponer","octava","aumentar"}], arpegio {"orden":[0,2,1,3],"paso":0.5}, pulso {"paso":0.5}, bajo_pedal, percusion {"bombo":"x...","caja","hat","golpe":[compases]}, flux [{"tipo":"voz","inicio","dur","puntos":[[pulso,grado],...],"extraneza":0-1,"octava","volumen"} o {"tipo":"metal","inicio","dur","nota"}]. Ningún otro campo.
Grados: 1-7 de la escala, 8 = octava, 9-12 siguen subiendo, "b6" o "#4" alteran, "r" silencio, "F#4" nota absoluta.
Reglas que se comprueban solas: los compases de los acordes suman exactamente los de la sección (o un divisor exacto); las frases de una misma voz no se pisan ni se salen de compases × pulsos_compas; melodia, contra y percusion tienen contenido si y solo si están en capas.
Acordes: letra + tipo + bajo opcional (G/B). Tipos: ${Object.keys(Musica.CALIDAD).filter(Boolean).join(' ')} (sin tipo = mayor).`;
globalThis.Taller = { SENSACIONES, MATICES, cerca, ARCOS, desarrollar, extraerIdea, medir, conmutar, suno, FORMATO };
}
