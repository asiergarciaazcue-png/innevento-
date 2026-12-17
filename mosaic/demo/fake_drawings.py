#!/usr/bin/env python3
"""
Genera dibujos infantiles FICTICIOS (estilo cera sobre papel) para probar
el mosaico sin necesitar el material real.

    python3 fake_drawings.py CARPETA_SALIDA [-n 110]
"""

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

CRAYONS = [
    (220, 30, 40), (30, 90, 200), (40, 160, 70), (250, 200, 30), (240, 120, 30),
    (150, 70, 190), (120, 70, 40), (30, 30, 30), (240, 120, 170), (70, 190, 220),
    (200, 160, 100), (245, 190, 160),
]
WORDS = ["YO TE CUIDO", "GRACIAS", "ESKERRIK ASKO", "TE QUIERO", "ENFERMERA",
         "ERIZAINA", "MAITE ZAITUT", "MI AMA", "SUPER HEROE", "GRACIAS AITA"]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def jitter(pts, amt, rnd):
    return [(x + rnd.uniform(-amt, amt), y + rnd.uniform(-amt, amt)) for x, y in pts]


def crayon(draw, pts, color, width, rnd, passes=3):
    """Trazo de cera: varias pasadas temblorosas semitransparentes."""
    for _ in range(passes):
        draw.line(jitter(pts, width * 0.35, rnd), fill=color + (rnd.randint(140, 220),),
                  width=max(2, int(width * rnd.uniform(0.6, 1.0))), joint="curve")


def scribble_fill(draw, box, color, rnd, density=7):
    """Relleno a rayajos, como colorean los niños."""
    x0, y0, x1, y1 = box
    y = y0
    while y < y1:
        pts = [(x0 + rnd.uniform(-5, 5), y), (x1 + rnd.uniform(-5, 5), y + rnd.uniform(-density, density))]
        draw.line(pts, fill=color + (rnd.randint(90, 170),), width=rnd.randint(4, 8))
        y += density


def ellipse_pts(cx, cy, rx, ry, rnd, n=28):
    a0 = rnd.uniform(0, 6.28)
    return [(cx + rx * math.cos(a0 + 2 * math.pi * i / n), cy + ry * math.sin(a0 + 2 * math.pi * i / n))
            for i in range(n + 2)]


def sun(d, rnd, W, H):
    cx, cy, r = rnd.uniform(60, W - 60), rnd.uniform(50, 140), rnd.uniform(30, 55)
    scribble_fill(d, (cx - r * .7, cy - r * .7, cx + r * .7, cy + r * .7), (250, 200, 30), rnd)
    crayon(d, ellipse_pts(cx, cy, r, r, rnd), (250, 190, 20), 7, rnd)
    for i in range(10):
        a = 2 * math.pi * i / 10
        crayon(d, [(cx + r * 1.2 * math.cos(a), cy + r * 1.2 * math.sin(a)),
                   (cx + r * 1.8 * math.cos(a), cy + r * 1.8 * math.sin(a))], (245, 170, 20), 5, rnd, 2)


def person(d, rnd, cx, base, h, nurse=True):
    head = h * 0.16
    skin = (245, 190, 160)
    body = rnd.choice([(30, 90, 200), (70, 190, 220), (255, 255, 255), (40, 160, 70)]) if nurse else rnd.choice(CRAYONS)
    top = base - h
    # cabeza
    scribble_fill(d, (cx - head * .7, top, cx + head * .7, top + head * 1.6), skin, rnd, 6)
    crayon(d, ellipse_pts(cx, top + head * .8, head * .8, head * .85, rnd), (30, 30, 30), 4, rnd)
    d.ellipse((cx - head * .35 - 4, top + head * .6, cx - head * .35 + 4, top + head * .6 + 8), fill=(30, 30, 30))
    d.ellipse((cx + head * .35 - 4, top + head * .6, cx + head * .35 + 4, top + head * .6 + 8), fill=(30, 30, 30))
    crayon(d, [(cx - head * .4, top + head * 1.1), (cx, top + head * 1.35), (cx + head * .4, top + head * 1.1)],
           (200, 40, 40), 3, rnd, 2)
    # pelo
    hair = rnd.choice([(250, 200, 30), (120, 70, 40), (30, 30, 30), (240, 120, 30)])
    for i in range(7):
        x = cx - head * .8 + i * head * .27
        crayon(d, [(x, top + head * .3), (x + rnd.uniform(-8, 8), top - head * .3)], hair, 4, rnd, 1)
    # cuerpo (bata / vestido trapezoidal)
    ny = top + head * 1.7
    by = base - h * 0.32
    scribble_fill(d, (cx - h * .2, ny, cx + h * .2, by), body, rnd, 5)
    crayon(d, [(cx - h * .1, ny), (cx - h * .22, by), (cx + h * .22, by), (cx + h * .1, ny), (cx - h * .1, ny)],
           (30, 30, 30), 4, rnd)
    if nurse:  # cruz roja en el pecho
        my = ny + (by - ny) * .35
        crayon(d, [(cx - 12, my), (cx + 12, my)], (220, 30, 40), 6, rnd, 2)
        crayon(d, [(cx, my - 12), (cx, my + 12)], (220, 30, 40), 6, rnd, 2)
    # brazos y piernas
    for s in (-1, 1):
        crayon(d, [(cx + s * h * .12, ny + 15), (cx + s * h * .38, ny + rnd.uniform(-30, 30))], skin, 7, rnd)
        crayon(d, [(cx + s * h * .08, by), (cx + s * h * .1, base)], skin, 7, rnd)
        crayon(d, [(cx + s * h * .1, base), (cx + s * h * .18, base)], (30, 30, 30), 6, rnd, 2)


def house(d, rnd, x, base, w):
    h = w * .8
    c = rnd.choice(CRAYONS)
    scribble_fill(d, (x, base - h, x + w, base), c, rnd, 8)
    crayon(d, [(x, base), (x, base - h), (x + w, base - h), (x + w, base), (x, base)], (30, 30, 30), 4, rnd)
    crayon(d, [(x - 15, base - h), (x + w / 2, base - h - w * .55), (x + w + 15, base - h)], (220, 30, 40), 7, rnd)
    crayon(d, [(x + w * .4, base), (x + w * .4, base - h * .45), (x + w * .6, base - h * .45), (x + w * .6, base)],
           (120, 70, 40), 4, rnd)


def heart(d, rnd, cx, cy, r, color):
    pts = [(cx + r * 16 * math.sin(t) ** 3 / 16,
            cy - r * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16)
           for t in [i * 2 * math.pi / 40 for i in range(42)]]
    scribble_fill(d, (cx - r * .6, cy - r * .5, cx + r * .6, cy + r * .6), color, rnd, 6)
    crayon(d, pts, color, 6, rnd)


def flower(d, rnd, x, base):
    h = rnd.uniform(60, 120)
    crayon(d, [(x, base), (x + rnd.uniform(-10, 10), base - h)], (40, 160, 70), 6, rnd)
    c = rnd.choice(CRAYONS[:6] + [(240, 120, 170)])
    for i in range(6):
        a = 2 * math.pi * i / 6
        crayon(d, ellipse_pts(x + 18 * math.cos(a), base - h + 18 * math.sin(a), 12, 12, rnd, 12), c, 5, rnd, 2)
    d.ellipse((x - 8, base - h - 8, x + 8, base - h + 8), fill=(250, 200, 30))


def text(img, rnd, word, W):
    """Letras grandes y torcidas, cada una de un color."""
    size = rnd.randint(46, 70)
    font = ImageFont.truetype(FONT, size)
    x, y = rnd.uniform(20, 60), rnd.uniform(20, 70)
    for ch in word:
        if ch == " ":
            x += size * .5
            if x > W * .45 and rnd.random() < .6:
                x, y = rnd.uniform(20, 60), y + size * 1.2
            continue
        layer = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((size * .4, size * .3), ch, font=font,
                                   fill=rnd.choice(CRAYONS[:10]) + (230,))
        layer = layer.rotate(rnd.uniform(-18, 18), resample=Image.BICUBIC)
        img.alpha_composite(layer, (int(x), int(y + rnd.uniform(-8, 8))))
        x += size * rnd.uniform(.7, .95)
        if x > W - size:
            x, y = rnd.uniform(20, 60), y + size * 1.2


def drawing(seed, W=768, H=674):
    rnd = random.Random(seed)
    paper = rnd.choice([(250, 249, 244), (246, 244, 238), (252, 252, 250), (244, 242, 236)])
    img = Image.new("RGBA", (W, H), paper + (255,))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    base = H - rnd.uniform(40, 90)

    if rnd.random() < .5:  # suelo de hierba
        crayon(d, [(0, base + 10)] + [(x, base + rnd.uniform(-6, 6)) for x in range(40, W, 60)], (40, 160, 70), 9, rnd)
    if rnd.random() < .55:
        sun(d, rnd, W, H)
    if rnd.random() < .35:
        house(d, rnd, rnd.uniform(30, W * .55), base, rnd.uniform(140, 200))
    for _ in range(rnd.choice([1, 1, 2, 2, 3])):
        person(d, rnd, rnd.uniform(W * .3, W * .85), base, rnd.uniform(260, 420), nurse=rnd.random() < .7)
    for _ in range(rnd.randint(0, 3)):
        heart(d, rnd, rnd.uniform(60, W - 60), rnd.uniform(120, H * .6), rnd.uniform(25, 50),
              rnd.choice([(220, 30, 40), (240, 120, 170)]))
    for _ in range(rnd.randint(0, 3)):
        flower(d, rnd, rnd.uniform(30, W - 30), base + 5)

    # textura de cera: se "comen" trozos del trazo con ruido de papel
    noise = Image.effect_noise((W, H), 90).point(lambda v: 255 if v > 95 else 140)
    layer.putalpha(ImageChops.multiply(layer.split()[3], noise))
    img.alpha_composite(layer)
    if rnd.random() < .75:
        text(img, rnd, rnd.choice(WORDS), W)
    img = img.convert("RGB").filter(ImageFilter.GaussianBlur(.6))
    return img.rotate(rnd.uniform(-1.5, 1.5), resample=Image.BICUBIC, fillcolor=paper)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("-n", type=int, default=110)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for i in range(a.n):
        drawing(i).save(a.out / f"dibujo_{i + 1:03d}.jpg", quality=90)
    print(f"{a.n} dibujos ficticios en {a.out}")


if __name__ == "__main__":
    main()
