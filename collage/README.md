# Collage: dibujos pegándose en un tablero

```bash
bash collage/run_colegio.sh RUTA/A/DIBUJOS            # configuración del Colegio (720p)
python3 collage/make_collage.py RUTA/A/DIBUJOS --logo LOGO -o collage.mp4
```

Tablero azul con textura; cada dibujo llega desde "arriba" (más grande, girado,
con sombra lejana) y se pega con un pequeño rebote y cinta adhesiva. La posición
es aleatoria pero equilibrada: se elige la zona menos cubierta y lejos de los
últimos dibujos. El ritmo empieza lento y se acelera. Cierre opcional: el tablero
se oscurece y aparece el logo en blanco.

| Opción | Qué hace |
|---|---|
| `--width 1920 --height 1080` | resolución (def. 1280x720) |
| `--board "#1c3f7a"` | color del tablero |
| `--size 0.27` | tamaño de cada dibujo respecto al ancho |
| `--max-rotation 12` | giro máximo en grados |
| `--first-interval 1.0 --last-interval 0.22` | ritmo al principio / al final |
| `--limit 40` | usar solo los N primeros dibujos |
| `--shuffle` | orden aleatorio |
| `--logo LOGO --outro 4` | cierre con logo |
| `--seed 5` | otra colocación aleatoria |
