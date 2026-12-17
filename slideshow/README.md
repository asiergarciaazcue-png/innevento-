# Slideshow 16:9 desde una carpeta de fotos

```bash
python3 slideshow/make_slideshow.py RUTA/A/FOTOS -o slideshow.mp4
```

Por defecto: 1920x1080, 30 fps, 3,5 s por foto, fundido de 0,8 s, zoom suave,
fotos no 16:9 encajadas enteras sobre fondo desenfocado, orden por nombre.

| Opción | Qué hace |
|---|---|
| `-d 4` | segundos por foto |
| `-t 1` / `-t 0` | duración del fundido / corte seco |
| `--effect slideleft` | otra transición (fade, fadeblack, dissolve, smoothleft...) |
| `--fit crop` | recorta para llenar la pantalla en vez de fondo desenfocado |
| `--no-zoom` | imágenes estáticas |
| `--shuffle` | orden aleatorio |
| `--music cancion.mp3` | añade música con fade in/out |
| `--outro mosaico.mp4` | encadena otro vídeo al final con fundido |

100 fotos × 3,5 s ≈ 5:50 de vídeo.
