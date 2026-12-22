#!/usr/bin/env python3
"""
Collage animado: los dibujos se van "pegando" sobre un tablero, uno tras otro,
girados y solapándose, con una colocación aleatoria pero equilibrada.

    python3 make_collage.py CARPETA_DIBUJOS [-o collage.mp4] [opciones]

Ejemplos:
    python3 make_collage.py ./dibujos --logo logo.webp
    python3 make_collage.py ./dibujos --board "#1c3f7a" --size 0.3 --height 1080 --width 1920

Requisitos: ffmpeg, Pillow y numpy.
"""

import argparse
import math
import random
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageOps

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:
    pass

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif"}


def natural_key(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def ease_out_back(t, s=1.4):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- tablero ----

def make_board(W, H, color, rnd):
    base = np.array(ImageColor.getrgb(color), np.float32)
    noise = np.asarray(Image.effect_noise((W, H), 40).filter(ImageFilter.GaussianBlur(0.8)), np.float32)
    grain = (noise - noise.mean()) * 0.12  # textura tipo fieltro
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    vignette = 1 - 0.28 * np.clip(d - 0.35, 0, 1) ** 1.5  # bordes más oscuros
    img = np.clip(base[None, None, :] * vignette[..., None] + grain[..., None], 0, 255)
    return Image.fromarray(img.astype(np.uint8)).convert("RGBA")


# --------------------------------------------------------------- tarjetas ----

def make_card(path, width, rnd):
    """Dibujo con borde de papel y cinta adhesiva."""
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    h = int(width * img.height / img.width)
    if h > width * 1.35:  # dibujos muy verticales: que no sean gigantes
        h = int(width * 1.35)
        width = int(h * img.width / img.height)
    img = img.resize((width, h), Image.LANCZOS)
    pad = max(4, width // 60)
    card = Image.new("RGBA", (width + 2 * pad, h + 2 * pad), (252, 252, 248, 255))
    card.paste(img, (pad, pad))

    # cinta adhesiva semitransparente (arriba centrada o en dos esquinas)
    tw, th = int(width * 0.26), max(10, int(width * 0.07))
    tape_color = rnd.choice([(245, 235, 200), (235, 235, 235), (250, 220, 220), (215, 235, 245)])
    canvas = Image.new("RGBA", (card.width + tw, card.height + tw), (0, 0, 0, 0))
    ox, oy = tw // 2, tw // 2
    canvas.alpha_composite(card, (ox, oy))
    spots = [(card.width / 2, 0, rnd.uniform(-8, 8))] if rnd.random() < 0.55 else \
        [(0, 0, -40 + rnd.uniform(-6, 6)), (card.width, 0, 40 + rnd.uniform(-6, 6))]
    for cx, cy, ang in spots:
        t = Image.new("RGBA", (tw, th), tape_color + (170,))
        td = ImageDraw.Draw(t)
        for x in range(0, tw, 3):  # bordes dentados
            td.line([(x, 0), (x, rnd.randint(0, 2))], fill=(0, 0, 0, 0))
            td.line([(x, th - 1), (x, th - 1 - rnd.randint(0, 2))], fill=(0, 0, 0, 0))
        t = t.rotate(ang, expand=True, resample=Image.BICUBIC)
        canvas.alpha_composite(t, (int(ox + cx - t.width / 2), int(oy + cy - t.height / 2)))
    return canvas


def shadow_of(card, blur):
    a = card.split()[3].point(lambda v: int(v * 0.55))
    sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
    sh.putalpha(a)
    pad = blur * 3
    big = Image.new("RGBA", (card.width + 2 * pad, card.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(sh, (pad, pad))
    return big.filter(ImageFilter.GaussianBlur(blur)), pad


def composite_at(dst, im, x, y):
    """alpha_composite que admite que la imagen se salga del lienzo."""
    sx, sy = max(0, -x), max(0, -y)
    ex, ey = min(im.width, dst.width - x), min(im.height, dst.height - y)
    if ex <= sx or ey <= sy:
        return
    dst.alpha_composite(im, (x + sx, y + sy), (sx, sy, ex, ey))


# ------------------------------------------------------ colocación ----------

def choose_spot(cov, recent, cw, ch, W, H, rnd, overhang, tries=60):
    """Elige el centro de la tarjeta: zona menos cubierta y lejos de las últimas."""
    gs = cov.shape[1] / W
    best, best_score = None, 1e9
    mx, my = cw * (0.5 - overhang), ch * (0.5 - overhang)
    for _ in range(tries):
        x = rnd.uniform(mx, W - mx)
        y = rnd.uniform(my, H - my)
        x0, x1 = int(max(0, (x - cw / 2) * gs)), int(min(cov.shape[1], (x + cw / 2) * gs))
        y0, y1 = int(max(0, (y - ch / 2) * gs)), int(min(cov.shape[0], (y + ch / 2) * gs))
        score = cov[y0:y1, x0:x1].mean() if x1 > x0 and y1 > y0 else 99
        for k, (rx, ry) in enumerate(reversed(recent[-3:])):
            dist = math.hypot((x - rx) / W, (y - ry) / H)
            score += (1.2 - 0.3 * k) * math.exp(-(dist / 0.3) ** 2)
        score += rnd.uniform(0, 0.15)
        if score < best_score:
            best, best_score = (x, y), score
    x, y = best
    x0, x1 = int(max(0, (x - cw / 2) * gs)), int(min(cov.shape[1], (x + cw / 2) * gs))
    y0, y1 = int(max(0, (y - ch / 2) * gs)), int(min(cov.shape[0], (y + ch / 2) * gs))
    cov[y0:y1, x0:x1] += 1
    return best


# ------------------------------------------------------------------ main -----

def main():
    ap = argparse.ArgumentParser(description="Collage animado de dibujos pegándose en un tablero")
    ap.add_argument("folder", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=Path("collage.mp4"))
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--board", default="#1c3f7a", help="Color del tablero (def. azul marino)")
    ap.add_argument("--size", type=float, default=0.27, help="Ancho de cada dibujo respecto a la pantalla (def. 0.27)")
    ap.add_argument("--max-rotation", type=float, default=12, help="Giro máximo en grados (def. 12)")
    ap.add_argument("--interval", type=float, default=0.5, help="Segundos entre dibujo y dibujo, constante (def. 0.5)")
    ap.add_argument("--stick", type=float, default=0.45, help="Duración del gesto de pegar (def. 0.45)")
    ap.add_argument("--overhang", type=float, default=0.2, help="Cuánto pueden salirse por el borde (def. 0.2)")
    ap.add_argument("--limit", type=int, help="Usar solo los N primeros dibujos")
    ap.add_argument("--shuffle", action="store_true", help="Orden aleatorio")
    ap.add_argument("--logo", type=Path, help="Logo para el cierre (se muestra en blanco)")
    ap.add_argument("--logo-color", default="#ffffff")
    ap.add_argument("--hold", type=float, default=1.5, help="Segundos con el collage completo antes del cierre")
    ap.add_argument("--fade", type=float, default=1.5, help="Segundos del fundido de los dibujos al tablero vacío")
    ap.add_argument("--outro", type=float, default=2.5, help="Segundos con el logo totalmente visible")
    ap.add_argument("--tail", type=float, default=0.4, help="Segundos de tablero vacío al final (enlaza con el inicio)")
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()

    W, H, fps = a.width, a.height, a.fps
    rnd = random.Random(a.seed)
    paths = sorted((p for p in a.folder.iterdir() if p.suffix.lower() in EXTS), key=natural_key)
    if a.shuffle:
        rnd.shuffle(paths)
    if a.limit:
        paths = paths[:a.limit]
    if not paths:
        sys.exit(f"No hay imágenes en {a.folder}")
    n = len(paths)

    # Momentos de llegada: ritmo constante
    times = [0.6 + i * a.interval for i in range(n)]
    end_build = times[-1] + a.stick
    # Cierre en bucle: fundido al tablero vacío, entra el logo, sale el logo,
    # y el último fotograma es el tablero vacío igual que el primero.
    LOGO_IN_AT, LOGO_IN, LOGO_OUT = 0.6, 1.2, 1.0
    out0 = end_build + a.hold
    if a.logo:
        logo_out_at = out0 + LOGO_IN_AT + LOGO_IN + a.outro
        total_t = logo_out_at + LOGO_OUT + a.tail
    else:
        total_t = out0 + a.fade + a.tail
    total = int(total_t * fps)
    print(f"{n} dibujos · duración {int(total_t // 60)}:{int(total_t % 60):02d} · {W}x{H}")

    # Preparar tarjetas y posiciones
    cov = np.zeros((H // 8, W // 8))
    recent, items = [], []
    blur = max(3, W // 220)
    for i, p in enumerate(paths):
        cw = int(W * a.size * rnd.uniform(0.88, 1.12))
        card = make_card(p, cw, rnd)
        rot = rnd.uniform(-a.max_rotation, a.max_rotation)
        rc = card.rotate(rot, expand=True, resample=Image.BICUBIC)
        x, y = choose_spot(cov, recent, rc.width * 0.8, rc.height * 0.8, W, H, rnd, a.overhang)
        recent.append((x, y))
        items.append(dict(card=card, rot=rot, x=x, y=y, t0=times[i],
                          spin=rnd.choice([-1, 1]) * rnd.uniform(6, 14)))
        if (i + 1) % 10 == 0 or i + 1 == n:
            print(f"\r  Preparando dibujos {i + 1}/{n}", end="", flush=True)
    print()

    board = make_board(W, H, a.board, rnd)
    settled = board.copy()
    baked = 0

    def render_card(dst, it, prog):
        """prog 0..1: 0 = en el aire, 1 = pegado."""
        e = ease_out_back(prog) if prog < 1 else 1.0
        scale = 1.28 - 0.28 * e
        rot = it["rot"] + it["spin"] * (1 - e)
        lift = (1 - smooth(prog))  # altura sobre el tablero
        alpha = smooth(prog / 0.25)
        card = it["card"]
        if scale != 1.0:
            card = card.resize((max(1, int(card.width * scale)), max(1, int(card.height * scale))), Image.BILINEAR)
        rc = card.rotate(rot, expand=True, resample=Image.BICUBIC)
        sh, pad = shadow_of(rc, int(blur * (1 + 2.5 * lift)))
        off = int(W * 0.004 + W * 0.03 * lift)
        if alpha < 1:
            for im in (rc, sh):
                im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
        x, y = it["x"], it["y"]
        composite_at(dst, sh, int(x - sh.width / 2 + off), int(y - sh.height / 2 + off * 1.3))
        composite_at(dst, rc, int(x - rc.width / 2), int(y - rc.height / 2))

    # Logo de cierre
    logo_img = None
    if a.logo:
        lg = Image.open(a.logo).convert("RGBA")
        solid = Image.new("RGBA", lg.size, ImageColor.getrgb(a.logo_color) + (255,))
        solid.putalpha(lg.split()[3])
        logo_img = ImageOps.contain(solid, (int(W * 0.5), int(H * 0.62)), Image.LANCZOS)

    proc = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(a.output),
    ], stdin=subprocess.PIPE)

    for f in range(total):
        t = f / fps
        # Fijar al tablero los que ya están pegados
        while baked < n and t >= items[baked]["t0"] + a.stick:
            render_card(settled, items[baked], 1.0)
            baked += 1
        frame = settled.copy()
        for it in items[baked:]:
            if it["t0"] > t:
                break
            render_card(frame, it, (t - it["t0"]) / a.stick)

        # Cierre: los dibujos se funden con el tablero vacío (mismo azul del inicio)
        if t > out0:
            p = smooth((t - out0) / a.fade)
            frame = board.copy() if p >= 1 else Image.blend(frame, board, p)
            if logo_img is not None:
                q_in = smooth((t - out0 - LOGO_IN_AT) / LOGO_IN)
                q_out = smooth((t - logo_out_at) / LOGO_OUT)
                q = q_in * (1 - q_out)
                if q > 0:
                    s = 0.92 + 0.08 * q_in + 0.04 * q_out
                    lg = logo_img.resize((int(logo_img.width * s), int(logo_img.height * s)), Image.LANCZOS)
                    lg.putalpha(lg.split()[3].point(lambda v: int(v * q)))
                    frame.alpha_composite(lg, ((W - lg.width) // 2, (H - lg.height) // 2))

        proc.stdin.write(frame.convert("RGB").tobytes())
        if (f + 1) % fps == 0 or f + 1 == total:
            print(f"\r  Renderizando {f + 1}/{total}", end="", flush=True)

    proc.stdin.close()
    proc.wait()
    print(f"\nListo: {a.output}")


if __name__ == "__main__":
    main()
