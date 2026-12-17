#!/usr/bin/env python3
"""
Genera un vídeo 16:9 (1920x1080) a partir de una carpeta de imágenes.

Cada imagen se muestra ~3,5 s (configurable), con un fundido cruzado entre
imágenes y un zoom suave opcional (efecto Ken Burns). Las fotos que no son
16:9 (verticales, cuadradas...) se encajan sin recortar sobre un fondo
desenfocado de la propia foto.

Uso:
    python3 make_slideshow.py CARPETA_FOTOS [-o salida.mp4] [opciones]

Ejemplos:
    python3 make_slideshow.py ./fotos
    python3 make_slideshow.py ./fotos -d 4 -t 1 --music musica.mp3
    python3 make_slideshow.py ./fotos --fit crop --no-zoom --shuffle

Requisitos: ffmpeg y Pillow (pip install pillow; para HEIC: pip install pillow-heif).
"""

import argparse
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

try:  # Fotos HEIC de iPhone (opcional)
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:
    pass

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif"}


def natural_key(p: Path):
    """Orden natural: foto2 < foto10."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def prepare_frame(src: Path, dst: Path, w: int, h: int, fit: str, scale: int) -> None:
    """Normaliza una foto a un lienzo w x h (x scale para que el zoom sea suave)."""
    W, H = w * scale, h * scale
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")

    if fit == "crop":
        canvas = ImageOps.fit(img, (W, H), Image.LANCZOS)
    else:  # "blur": encaja entera sobre fondo desenfocado
        bg = ImageOps.fit(img, (W // 8, H // 8), Image.BILINEAR)
        bg = bg.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
        bg = Image.blend(bg, Image.new("RGB", (W, H), "black"), 0.35)
        fg = ImageOps.contain(img, (W, H), Image.LANCZOS)
        bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
        canvas = bg

    canvas.save(dst, "JPEG", quality=95)


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.exit(f"Error ejecutando ffmpeg:\n{' '.join(cmd)}\n\n{r.stderr[-3000:]}")


def make_clip(frame: Path, out: Path, idx: int, a) -> None:
    """Convierte una imagen fija en un clip de (duración + transición) segundos."""
    clip_len = a.duration + a.transition
    frames = round(clip_len * a.fps)
    if a.zoom:
        z = a.zoom_amount
        # Alterna zoom in / zoom out para dar variedad
        if idx % 2 == 0:
            zexpr = f"1+{z}*on/{frames}"
        else:
            zexpr = f"{1 + z}-{z}*on/{frames}"
        vf = (
            f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={frames}:s={a.width}x{a.height}:fps={a.fps},"
            f"format=yuv420p"
        )
    else:
        vf = f"scale={a.width}:{a.height},fps={a.fps},format=yuv420p"
    run([
        "ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(frame),
        "-vf", vf, "-t", f"{clip_len:.3f}", "-r", str(a.fps),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-an", str(out),
    ])


def xfade_join(inputs, lengths, out: Path, a) -> float:
    """Une varios clips con fundido cruzado. Devuelve la duración final."""
    if len(inputs) == 1:
        shutil.copy(inputs[0], out)
        return lengths[0]
    T = a.transition
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for p in inputs:
        cmd += ["-i", str(p)]
    parts, prev, acc = [], "[0:v]", lengths[0]
    for i in range(1, len(inputs)):
        offset = acc - T
        label = f"[v{i}]"
        parts.append(
            f"{prev}[{i}:v]xfade=transition={a.effect}:duration={T}:offset={offset:.3f}{label}"
        )
        prev, acc = label, acc + lengths[i] - T
    cmd += [
        "-filter_complex", ";".join(parts), "-map", prev,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(a.fps), "-an", str(out),
    ]
    run(cmd)
    return acc


def main():
    ap = argparse.ArgumentParser(description="Slideshow 16:9 a partir de una carpeta de fotos")
    ap.add_argument("folder", type=Path, help="Carpeta con las imágenes")
    ap.add_argument("-o", "--output", type=Path, default=Path("slideshow.mp4"))
    ap.add_argument("-d", "--duration", type=float, default=3.5, help="Segundos por imagen (def. 3.5)")
    ap.add_argument("-t", "--transition", type=float, default=0.8, help="Segundos de fundido (def. 0.8; 0 = corte seco)")
    ap.add_argument("--effect", default="fade", help="Transición xfade: fade, fadeblack, slideleft, smoothleft, dissolve... (def. fade)")
    ap.add_argument("--fit", choices=["blur", "crop"], default="blur",
                    help="blur = foto entera sobre fondo desenfocado; crop = recorta para llenar 16:9")
    ap.add_argument("--no-zoom", dest="zoom", action="store_false", help="Desactiva el zoom suave")
    ap.add_argument("--zoom-amount", type=float, default=0.08, help="Intensidad del zoom (def. 0.08 = 8%%)")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--shuffle", action="store_true", help="Orden aleatorio (por defecto: orden por nombre)")
    ap.add_argument("--music", type=Path, help="Audio opcional (se recorta y hace fade out al final)")
    ap.add_argument("--outro", type=Path, help="Vídeo a encadenar al final con fundido (p. ej. el mosaico)")
    ap.add_argument("--batch", type=int, default=20, help="Clips por lote al unir (def. 20)")
    ap.add_argument("--jobs", type=int, default=4, help="Procesos en paralelo (def. 4)")
    a = ap.parse_args()

    if a.transition <= 0:
        a.transition, a.effect = 0.04, "fade"  # prácticamente corte seco
    if a.transition >= a.duration:
        sys.exit("La transición debe ser más corta que la duración por imagen.")

    images = sorted((p for p in a.folder.iterdir() if p.suffix.lower() in EXTS), key=natural_key)
    if not images:
        sys.exit(f"No hay imágenes en {a.folder}")
    if a.shuffle:
        random.shuffle(images)
    n = len(images)
    est = n * a.duration + a.transition
    print(f"{n} imágenes · {a.duration}s cada una · duración estimada {int(est // 60)}:{int(est % 60):02d}")

    work = Path(tempfile.mkdtemp(prefix="slideshow_"))
    try:
        scale = 2 if a.zoom else 1
        frames = [work / f"frame_{i:04d}.jpg" for i in range(n)]
        clips = [work / f"clip_{i:04d}.mp4" for i in range(n)]

        def job(i):
            prepare_frame(images[i], frames[i], a.width, a.height, a.fit, scale)
            make_clip(frames[i], clips[i], i, a)
            return i

        with ThreadPoolExecutor(max_workers=a.jobs) as ex:
            for k, _ in enumerate(ex.map(job, range(n)), 1):
                print(f"\r  Preparando clips {k}/{n}", end="", flush=True)
        print()

        clip_len = a.duration + a.transition
        batches, blens = [], []
        for b in range(0, n, a.batch):
            chunk = clips[b:b + a.batch]
            out = work / f"batch_{b // a.batch:03d}.mp4"
            print(f"  Uniendo lote {b // a.batch + 1}/{(n + a.batch - 1) // a.batch}")
            blens.append(xfade_join(chunk, [clip_len] * len(chunk), out, a))
            batches.append(out)

        print("  Montaje final")
        video = work / "video.mp4"
        total = xfade_join(batches, blens, video, a)

        if a.outro:
            print("  Añadiendo outro")
            olen = float(subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "csv=p=0", str(a.outro)], capture_output=True, text=True).stdout)
            outro = work / "outro.mp4"
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(a.outro), "-vf",
                 f"scale={a.width}:{a.height}:force_original_aspect_ratio=decrease,"
                 f"pad={a.width}:{a.height}:(ow-iw)/2:(oh-ih)/2,fps={a.fps},format=yuv420p",
                 "-c:v", "libx264", "-crf", "16", "-an", str(outro)])
            joined = work / "video_outro.mp4"
            total = xfade_join([video, outro], [total, olen], joined, a)
            video = joined

        if a.music:
            fade_start = max(0.0, total - 3)
            run([
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
                "-stream_loop", "-1", "-i", str(a.music),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-af", f"afade=t=in:d=1,afade=t=out:st={fade_start:.2f}:d=3",
                "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}",
                "-movflags", "+faststart", str(a.output),
            ])
        else:
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
                 "-c", "copy", "-movflags", "+faststart", str(a.output)])

        print(f"Listo: {a.output} ({int(total // 60)}:{int(total % 60):02d})")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
