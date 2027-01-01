// node pruebas/taller.mjs — recetas × arcos × duraciones, y una muestra por el componer.py de la skill.
import { execFileSync } from 'node:child_process'; import { mkdtempSync, writeFileSync, readFileSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { fileURLToPath } from 'node:url';
await import('../musica.js'); await import('../ejemplos.js'); await import('../taller.js');
const sk = fileURLToPath(new URL('../../.claude/skills/taller-compositivo/', import.meta.url)), tmp = mkdtempSync(tmpdir() + '/taller-'); let n = 0, fallos = 0; const muestra = [];
const ve = (que, fn) => { n++; try { const p = fn(), o = Musica.construir(p); if (Object.values(o.pistas).flat().some(x => x.some(v => !Number.isFinite(v)))) throw Error('número no válido'); return [p, o]; } catch (e) { fallos++; console.log('FALLO', que, e.message); } };
const ideas = [...Taller.SENSACIONES.map(s => s.camino()), ...EJEMPLOS.caminos, { nombre: 'muralla', partitura: Taller.extraerIdea(EJEMPLOS.muralla) }];
for (const c of ideas) {
  const r = ve(c.nombre, () => c.partitura); if (r) for (const a of Musica.revisar(r[1])) if (/roza/.test(a)) console.log('  roce', c.nombre, '·', a);
  for (const a of Object.keys(Taller.ARCOS)) for (const m of [1.5, 4, 6]) for (const s of [true, false]) { const q = ve(`${c.nombre} ${a} ${m}`, () => Taller.desarrollar(c.partitura, a, m, s)); if (q && m === 4) { if (Math.abs(q[1].seg - 240) > 50) console.log('  dura', c.nombre, a, Math.round(q[1].seg)); if (!s && a === 'muralla') muestra.push(q[0]); } }
  const g = Taller.desarrollar(c.partitura, 'muralla', 3, true);
  g.secciones.forEach((s, i) => { for (const k of [...Musica.CAPAS, 'flux']) { const x = ve(`${c.nombre} ${s.nombre} ${k}`, () => Taller.conmutar(g, i, k, c.partitura)); if (x) ve('vuelta ' + k, () => Taller.conmutar(x[0], i, k, c.partitura)); } for (const d of [2, 4, 12, 24]) ve(`${c.nombre} medir ${d}`, () => { const q = structuredClone(g); q.secciones[i] = Taller.medir(s, d, q); return q; }); });
}
await Promise.all(muestra.map(async (p, i) => { const f = `${tmp}/${i}.json`; writeFileSync(f, JSON.stringify(p)); try { execFileSync('python3', ['-B', sk + 'scripts/componer.py', f, '--sin-audio', '--salida', `${tmp}/s${i}`], { stdio: 'pipe' }); } catch (e) { fallos++; console.log('FALLO skill', p.titulo, String(e.stderr).slice(-300)); } }));
console.log(n, 'piezas,', muestra.length, 'pasadas por la skill,', fallos, 'fallos'); process.exit(fallos ? 1 : 0);
