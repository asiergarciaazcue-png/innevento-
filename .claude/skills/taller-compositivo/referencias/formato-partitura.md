# Formato de la partitura JSON

Mira `../ejemplos/llegar_tarde.json`: es una pieza completa. Todo se mide en **pulsos**, salvo los acordes y la sección,
que van en **compases**.

```json
{
  "titulo": "…", "intencion": "…",
  "tonica": "D", "modo": "mayor", "bpm": 66, "pulsos_compas": 4,
  "octava_melodia": 4, "octava_contra": 3, "reverb": 2.8,
  "motivos": { "M": [[5,1],[10,2],[9,1]] },
  "secciones": [{
    "nombre": "Tema", "compases": 4, "intensidad": 0.4,
    "sensacion": "qué se busca", "por_que": "qué lo produce, en llano",
    "acordes": [["Dmaj7",1],["iv6",1],["D/F#",2]],
    "capas": ["pad","bajo","melodia"],
    "melodia": [{"motivo":"M","inicio":0},{"motivo":"M","inicio":8,"transponer":-1}]
  }]
}
```

- **Modos:** mayor, dorico, frigio, lidio, mixolidio, menor, locrio, menor_armonica, menor_melodica, frigio_dominante, lidio_dominante, doble_armonica.
- **Acordes:** cifrado (`F#m9`, `D/F#`) o grados (`i9`, `bVI`, `V7sus4`, `iv/b3`). En los grados, las alteraciones van **siempre
  respecto a la escala mayor**: en La menor, Fa es `bVI`. El ciclo se repite hasta llenar la sección, y debe caber exacto.
- **Notas:** grado del modo (1-7; 8 es la octava; 0 es el séptimo por debajo), `"b6"`/`"#4"` alteran el grado del modo,
  `"F#4"` es una nota absoluta (Do central = C4) y `"r"` es silencio.
- **Frases** (`melodia` y `contra`): `motivo` o `notas`, `inicio`, y transformaciones: `transponer` (grados), `octava`, `invertir`,
  `retrogradar`, `aumentar` (2 = el doble de lento) y `fragmento` `[desde, hasta)`.
- **Capas:** melodia, contra, pad, bajo, arpegio, pulso, percusion. `arpegio`: `{"orden":[0,2,1,3],"paso":0.5}`; `pulso`: `{"paso":1}`.
- **`bajo_pedal`:** `"A"` deja el bajo quieto toda la sección. Con intensidad ≥ 0.7 el bajo dobla a la octava.
- **`percusion`:** patrones de un compás (`"bombo":"x...x..."`, `X` acentúa) y `"golpe":[1,5]`, compases donde cae un golpe de cine.
- El programa enlaza los acordes con el menor movimiento de voces y varía la fuerza según la intensidad y el arco de cada frase.

Límites de la beta: un solo tempo y un compás x/4 por pieza; tonalidad fija (se modula escribiendo los acordes en cifrado y las notas absolutas).
