#!/usr/bin/env python3
"""
Fotomosaico: construye un logotipo con las fotos de una carpeta.

Genera:
  - una imagen fija del mosaico en 4K (PNG)
  - una animación 16:9 (MP4) en la que las fotos van apareciendo hasta formar
    el logo, la cámara se aleja y al final se revela el logo nítido encima.

Dos modos:
  - color (por defecto): toda la pantalla es mosaico; cada casilla es una foto
    teñida con el color del logo en ese punto (mosaico clásico).
  - shape: las fotos solo rellenan la silueta del logo, sobre un fondo liso.

Uso:
    python3 make_mosaic.py CARPETA_FOTOS LOGO.png [-o mosaico] [opciones]

Ejemplos:
    python3 make_mosaic.py ./fotos logo.png
    python3 make_mosaic.py ./fotos logo.png --mode shape --bg "#0b1a33"
    python3 make_mosaic.py ./fotos logo.png --cols 80 --tint 0.7

Requisitos: ffmpeg, Pillow y numpy.
"""

import argparse
import random
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageOps

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:
    pass

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif"}


def natural_key(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def load_tiles(folder: Path, size: int):
    paths = sorted((p for p in folder.iterdir() if p.suffix.lower() in EXTS), key=natural_key)
    if not paths:
        sys.exit(f"No hay imágenes en {folder}")
    tiles = []
    for i, p in enumerate(paths, 1):
        if i % 10 == 0 or i == len(paths):
            print(f"\r  Cargando fotos {i}/{len(paths)}", end="", flush=True)
        img = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        img = ImageOps.fit(img, (size, size), Image.LANCZOS)
        tiles.append(np.asarray(img, dtype=np.float32))
    print()
    return tiles


def load_logo(path: Path, W: int, H: int, scale: float, bg, color=None):
    """Devuelve el logo sobre el lienzo (RGB) y su máscara (0..1)."""
    logo = Image.open(path).convert("RGBA")
    if color:  # recolorea el logo (p. ej. logo blanco -> azul corporativo)
        solid = Image.new("RGBA", logo.size, ImageColor.getrgb(color) + (255,))
        solid.putalpha(logo.split()[3])
        logo = solid
    logo = ImageOps.contain(logo, (int(W * scale), int(H * scale)), Image.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(logo, ((W - logo.width) // 2, (H - logo.height) // 2), logo)
    alpha = np.asarray(canvas.split()[3], dtype=np.float32) / 255.0
    if alpha.min() > 0.99:
        # Logo sin transparencia: lo que se parezca al color de la esquina es fondo
        rgb = np.asarray(canvas.convert("RGB"), dtype=np.float32)
        corner = rgb[0, 0]
        alpha = np.clip(np.abs(rgb - corner).sum(axis=2) / 90.0, 0, 1)
    flat = Image.new("RGB", (W, H), bg)
    flat.paste(canvas, (0, 0), canvas)
    return flat, canvas, alpha


def assign(targets, tile_means, cols, rows, usage_penalty, seed):
    """Elige una foto para cada casilla: color parecido, reparto equilibrado
    y sin repetir la misma foto junto a sí misma."""
    rng = random.Random(seed)
    n = len(tile_means)
    usage = np.zeros(n)
    grid = -np.ones((rows, cols), dtype=int)
    order = [(r, c) for r in range(rows) for c in range(cols)]
    rng.shuffle(order)
    avg_use = rows * cols / n
    for r, c in order:
        d = np.linalg.norm(tile_means - targets[r, c], axis=1)
        d = d + usage_penalty * 40.0 * usage / avg_use
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < rows and 0 <= cc < cols and grid[rr, cc] >= 0:
                d[grid[rr, cc]] += 1e6
        k = int(np.argmin(d))
        grid[r, c] = k
        usage[k] += 1
    return grid


def main():
    ap = argparse.ArgumentParser(description="Fotomosaico que forma un logotipo")
    ap.add_argument("folder", type=Path, help="Carpeta con las fotos")
    ap.add_argument("logo", type=Path, help="Logotipo (PNG con transparencia recomendado)")
    ap.add_argument("-o", "--output", default="mosaico", help="Nombre base de salida (def. mosaico)")
    ap.add_argument("--mode", choices=["color", "shape"], default="color")
    ap.add_argument("--cols", type=int, default=64, help="Columnas de la cuadrícula (def. 64 → 64x36 casillas)")
    ap.add_argument("--logo-scale", type=float, default=0.8, help="Tamaño del logo respecto a la pantalla (def. 0.8)")
    ap.add_argument("--bg", default="#ffffff", help="Color de fondo detrás del logo (def. blanco)")
    ap.add_argument("--tint", type=float, default=0.75, help="Cuánto se tiñen las fotos con el color del logo, 0-1 (def. 0.75)")
    ap.add_argument("--bg-tint", type=float, help="Tinte de las fotos fuera del logo (def. igual que --tint). "
                    "Bajo = las fotos del fondo conservan sus colores")
    ap.add_argument("--logo-color", help='Recolorea el logo, p. ej. "#1d3461" (útil si el logo es blanco)')
    ap.add_argument("--overlay", type=float, default=0.25, help="Opacidad del logo nítido revelado al final, 0-1 (def. 0.25)")
    ap.add_argument("--build", type=float, default=5.0, help="Segundos que tarda en montarse (def. 5)")
    ap.add_argument("--reveal", type=float, default=1.5, help="Segundos del revelado del logo (def. 1.5)")
    ap.add_argument("--hold", type=float, default=3.0, help="Segundos con el mosaico final quieto (def. 3)")
    ap.add_argument("--zoom", type=float, default=1.35, help="Zoom inicial de cámara (1 = sin zoom; def. 1.35)")
    ap.add_argument("--order", choices=["random", "center", "left"], default="random",
                    help="Orden en que aparecen las fotos (def. random)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--no-video", action="store_true", help="Solo genera la imagen fija")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    OUT_W, OUT_H = 1920, 1080
    W, H = OUT_W * 2, OUT_H * 2  # se compone en 4K para que el zoom sea nítido
    cols = a.cols
    tile = W // cols
    rows = H // tile
    W, H = cols * tile, rows * tile
    bg = ImageColor.getrgb(a.bg)

    tiles = load_tiles(a.folder, tile)
    flat, logo_rgba, alpha = load_logo(a.logo, W, H, a.logo_scale, bg, a.logo_color)
    bg_tint = a.tint if a.bg_tint is None else a.bg_tint
    flat_np = np.asarray(flat, dtype=np.float32)

    # Color objetivo y "cuánto logo" hay en cada casilla
    targets = flat_np.reshape(rows, tile, cols, tile, 3).mean(axis=(1, 3))
    cover = alpha.reshape(rows, tile, cols, tile).mean(axis=(1, 3))
    active = cover > 0.5 if a.mode == "shape" else np.ones((rows, cols), bool)

    print(f"  Cuadrícula {cols}x{rows} = {rows * cols} casillas con {len(tiles)} fotos "
          f"(cada foto se usa ~{rows * cols / len(tiles):.0f} veces)")

    means = np.array([t.mean(axis=(0, 1)) for t in tiles])
    grid = assign(targets, means, cols, rows, usage_penalty=1.0, seed=a.seed)

    # Componer el mosaico final
    mosaic = np.empty((H, W, 3), np.float32)
    mosaic[:] = bg
    cells = []
    for r in range(rows):
        for c in range(cols):
            if not active[r, c]:
                continue
            t = tiles[grid[r, c]]
            shifted = np.clip(t - t.mean(axis=(0, 1)) + targets[r, c], 0, 255)
            k = bg_tint + (a.tint - bg_tint) * min(1.0, cover[r, c] * 1.5)
            out = t * (1 - k) + shifted * k
            mosaic[r * tile:(r + 1) * tile, c * tile:(c + 1) * tile] = out
            cells.append((r, c))
    mosaic_img = Image.fromarray(mosaic.astype(np.uint8))

    # Versión final con el logo nítido superpuesto
    logo_layer = logo_rgba.copy()
    logo_layer.putalpha(logo_rgba.split()[3].point(lambda v: int(v * a.overlay)))
    final_img = mosaic_img.copy()
    final_img.paste(logo_layer, (0, 0), logo_layer)
    final_img.save(f"{a.output}.png")
    mosaic_img.save(f"{a.output}_sin_logo.png")
    print(f"  Imagen: {a.output}.png (y {a.output}_sin_logo.png)")
    if a.no_video:
        return

    # ---- Animación ----
    rng = random.Random(a.seed)
    if a.order == "random":
        rng.shuffle(cells)
    elif a.order == "center":
        cr, cc = rows / 2, cols / 2
        cells.sort(key=lambda rc: (rc[0] - cr) ** 2 + ((rc[1] - cc) * 0.56) ** 2 + rng.random() * 4)
    else:
        cells.sort(key=lambda rc: rc[1] + rng.random() * 6)

    fps = a.fps
    n_build = int(a.build * fps)
    n_reveal = int(a.reveal * fps)
    n_hold = int(a.hold * fps)
    total = n_build + n_reveal + n_hold
    zoom_frames = n_build + n_reveal

    canvas = Image.new("RGB", (W, H), bg)
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{OUT_W}x{OUT_H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", f"{a.output}.mp4",
    ], stdin=subprocess.PIPE)

    placed = 0
    for f in range(total):
        # Aparición de casillas con aceleración suave (ease-in-out)
        if f < n_build:
            p = (f + 1) / n_build
            ease = p * p * (3 - 2 * p)
            want = int(round(ease * len(cells)))
            for r, c in cells[placed:want]:
                box = (c * tile, r * tile, (c + 1) * tile, (r + 1) * tile)
                canvas.paste(mosaic_img.crop(box), box[:2])
            placed = want
            frame = canvas
        elif f < n_build + n_reveal:
            p = (f - n_build + 1) / n_reveal
            frame = Image.blend(mosaic_img, final_img, p * p * (3 - 2 * p))
        else:
            frame = final_img

        # Cámara: se aleja de zoom inicial a 1
        p = min(1.0, f / max(1, zoom_frames - 1))
        z = a.zoom - (a.zoom - 1) * (1 - (1 - p) ** 3)
        cw, ch = W / z, H / z
        x0, y0 = (W - cw) / 2, (H - ch) / 2
        out = frame.resize((OUT_W, OUT_H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        proc.stdin.write(out.tobytes())
        if (f + 1) % fps == 0 or f + 1 == total:
            print(f"\r  Animación {f + 1}/{total}", end="", flush=True)

    proc.stdin.close()
    proc.wait()
    print(f"\n  Vídeo: {a.output}.mp4 ({total / fps:.1f}s)")


if __name__ == "__main__":
    main()
