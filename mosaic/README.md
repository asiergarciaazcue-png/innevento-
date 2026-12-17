# Mosaico de fotos que forma un logotipo

## Colegio de Enfermería de Bizkaia (configuración guardada)

```bash
bash mosaic/run_colegio.sh RUTA/A/DIBUJOS
```

Logo en azul marino `#1c3f7a` sobre fondo blanco, cuadrícula 80x45, ~11,5 s.
Para probar sin material real: `python3 mosaic/demo/fake_drawings.py dibujos_prueba`.

## Uso general

```bash
python3 mosaic/make_mosaic.py RUTA/A/FOTOS logo.png -o mosaico
```

Genera `mosaico.png` (4K, con el logo revelado), `mosaico_sin_logo.png` y
`mosaico.mp4` (1920x1080, ~9,5 s): las fotos aparecen hasta formar el logo,
la cámara se aleja y al final se revela el logo nítido por encima.

Con 100-120 fotos y la cuadrícula por defecto (64x36 = 2304 casillas) cada foto
se repite unas 20 veces, colocadas de forma que nunca quede una junto a sí misma.

| Opción | Qué hace |
|---|---|
| `--mode color` | (def.) toda la pantalla es mosaico, teñido con los colores del logo |
| `--mode shape --bg "#0b1a33"` | las fotos solo rellenan la silueta del logo, sobre fondo liso |
| `--cols 80` | más casillas = logo más definido, fotos más pequeñas |
| `--tint 0.6` | menos tinte = fotos más reconocibles, logo menos marcado |
| `--logo-color "#1c3f7a"` | recolorea el logo (para logos blancos) |
| `--bg-tint 0.1` | las fotos fuera del logo apenas se tiñen y conservan sus colores |
| `--overlay 0` | sin logo nítido encima al final |
| `--logo-scale 0.6` | logo más pequeño en pantalla |
| `--build 6 --hold 4` | duración del montaje y del plano final |
| `--order center` | las fotos aparecen desde el centro (o `left`, `random`) |
| `--no-video` | solo la imagen |

El logo mejor en PNG con fondo transparente. Si no lo tiene, se toma como fondo
el color de la esquina.

Para ponerlo al final del slideshow:

```bash
python3 slideshow/make_slideshow.py RUTA/A/FOTOS -o final.mp4 --outro mosaico.mp4
```
