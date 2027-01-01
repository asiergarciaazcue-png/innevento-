// node pruebas/paridad.mjs — compara las notas de musica.js con las de la skill en Python.
import { execFileSync } from 'node:child_process'; import { readFileSync, readdirSync } from 'node:fs'; import { fileURLToPath } from 'node:url';
const raiz = fileURLToPath(new URL('../../', import.meta.url)), sk = raiz + '.claude/skills/taller-compositivo/';
await import('../musica.js');
const py = `import sys,json
sys.dont_write_bytecode=True
sys.path.insert(0,sys.argv[1]+'scripts')
import componer as C
p=json.load(open(sys.argv[2]));a,s,l,t=C.construir(p)
print(json.dumps(dict(pistas=a,total=t,ac=[x[3].simbolo+' '+x[3].grado(p['tonica'])+' '+' '.join(x[3].nombres) for x in l],flux=[[b,e.get('puntos') or e['nota']] for b,e in p['_flux']])))`;
let fallos = 0;
for (const f of readdirSync(sk + 'ejemplos')) {
  const p = JSON.parse(readFileSync(sk + 'ejemplos/' + f)), a = JSON.parse(execFileSync('python3', ['-c', py, sk, sk + 'ejemplos/' + f], { maxBuffer: 1e8 })), o = Musica.construir(p);
  let n = 0, mal = a.total !== o.total || JSON.stringify(a.ac) !== JSON.stringify(o.lista.map(l => `${l.a.simbolo} ${l.a.grado(p.tonica)} ${l.a.nombres.join(' ')}`)) || a.flux.length !== o.flux.length || a.flux.some((x, i) => JSON.stringify(x) !== JSON.stringify([o.flux[i].inicio, o.flux[i].puntos || o.flux[i].nota]));
  if (Object.keys(a.pistas).join() !== Object.keys(o.pistas).join()) mal = true;
  for (const k in a.pistas) a.pistas[k].forEach((x, i) => { n++; if (x.some((v, j) => Math.abs(v - (o.pistas[k]?.[i]?.[j] ?? NaN)) > 1e-6 || o.pistas[k]?.[i] === undefined)) { if (!mal) console.log(k, i, x, o.pistas[k]?.[i]); mal = true; } });
  console.log(mal ? 'FALLO' : 'OK   ', f, n, 'notas'); fallos += mal;
}
process.exit(fallos ? 1 : 0);
