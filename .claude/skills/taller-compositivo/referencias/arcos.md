# Arcos de pieza

## Muralla (post-rock)
Empezar casi sin nada, crecer por capas, replegarse, llegar a una masa de sonido y volver a bajar. Ejemplo completo:
`../ejemplos/muralla.json` (5:13, sin percusión). Partir de él y cambiar tonalidad, acordes, motivo y duraciones; no
reutilizar su melodía en otra pieza.

| Sección | Parte de la pieza | Intensidad | Qué hace |
|---|---|---|---|
| Niebla | 8 % | 0.10-0.15 | Un acorde quieto, flux. Todavía no hay tema |
| Primera voz | 8 % | 0.20 | El motivo, solo y con silencios |
| Tejido | 17 % | 0.28 → 0.40 | Bucle de acordes; cada vuelta suma **una** capa (arpegio, tema, contra) |
| Primera ola | 9 % | 0.48 → 0.60 | Entra el trémolo. Cima falsa |
| Repliegue | 9 % | 0.22 | Se va el pulso y cambian los acordes. Flux extraño |
| Ascenso | 17 % | 0.36 → 0.84 | `bajo_pedal`, motivo troceado que sube, metal de flux. Acaba en `vacio_final` |
| Muralla | 17 % | 0.96 → 1 | Se suelta el bajo, tema una octava arriba, nota más aguda en la segunda vuelta |
| Derrumbe | 4 % | 0.70 → 0.30 | Se retiran las capas; última nota larga |
| Lo que queda | 11 % | 0.15 → 0.10 | El motivo solo. No resolver del todo |

Lo que lo hace funcionar:
- **La armonía se repite; lo que cambia es la masa.** Cuatro acordes bastan.
- **El repliegue no es opcional:** la muralla se percibe grande por comparación.
- **Reservar cosas para la muralla:** la octava alta, el bajo liberado, los acordes de potencia.
- **Medio compás de vacío** antes impacta más que cualquier golpe.
- **Sin percusión**, el pulso sale del arpegio (`paso` 0.5) y del trémolo (`pulso` con `paso` 0.25 y `octava` 1).

Ajustes: «más corta», recortar Tejido y Ascenso antes que la Muralla · «más brutal», bajar el Repliegue y alargar el vacío,
porque subir la Muralla por encima de 1 no es posible · «tarda en arrancar», unir Niebla y Primera voz ·
«no distingo el tema», menos notas en la contra y el arpegio de la Muralla.

Para Suno: pedir "no drums, no percussion" en el estilo **y** excluir batería; «post-rock» la atrae.

## Otros arcos
- **Ola única:** 0.2 → 0.85 al 70 % → 0.2. Para piezas de 2 a 3 minutos (`llegar_tarde.json`).
- **Meseta:** 0.4 casi constante con cambios de color. Para fondos; avisar de que puede sonar plana.
- **Caída:** empieza en 0.8 y se deshace. Para duelo o final de una historia.
- **Dos montañas:** la segunda, distinta (más aguda, más lenta o sin bajo), nunca solo más fuerte.
