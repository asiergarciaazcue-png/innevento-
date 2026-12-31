"""Síntesis ligera para escuchar la composición. Paletas: neutro (juzgar notas) y neon (metal analógico)."""
import numpy as np
from scipy import signal as S

SR = 44100
TAU = 2 * np.pi


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def _env(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.clip((n / SR - t) / r, 0, 1) ** 1.5


def _neutro(m, dur, vel, capa):
    """Piano eléctrico suave; pad, bajo y pulso son variantes del mismo timbre para no distraer."""
    cola = {"pad": 1.2, "bajo": .35, "pulso": .25}.get(capa, .9)
    n = int((dur + cola) * SR)
    t, f = np.arange(n) / SR, hz(m)
    if capa == "pad":
        x = sum(a * np.sin(TAU * f * k * t * (1 + d)) for k, a, d in ((1, 1, 0), (1, .6, .0015), (2, .25, -.001), (3, .1, .001)))
        return x * _env(n, .18, cola) * .5
    if capa == "bajo":
        x = np.sin(TAU * f * t) + .45 * np.sin(TAU * 2 * f * t) + .15 * np.sin(TAU * 3 * f * t)
        return x * _env(n, .012, cola) * (.55 + .45 * np.exp(-t / .9)) * .9
    dec = np.exp(-t / (1.1 if capa in ("arpegio", "pulso") else 2.2))
    x = np.sin(TAU * f * t + (.5 + vel) * np.exp(-t / .35) * np.sin(TAU * f * t)) + .12 * np.exp(-t / .12) * np.sin(TAU * f * 4 * t)
    return x * dec * _env(n, .006, cola)


def _neon(m, dur, vel, capa):
    """Dos osciladores desafinados y filtro que se abre: aditivo, sin aliasing."""
    a, cola, base, cima = {"pad": (.7, 1.8, 350, 900), "bajo": (.03, .4, 160, 420), "arpegio": (.005, .5, 500, 2200),
                           "pulso": (.005, .25, 300, 1300)}.get(capa, (.14, 1.4, 450, 2600))
    n = int((dur + cola) * SR)
    t, f, st = np.arange(n) / SR, hz(m), 128
    u = t[::st]
    fc = base + cima * (.4 + .8 * vel) * np.minimum(1, u / max(a, .02) / 2) * (.45 + .55 * np.exp(-u / (.35 if a < .02 else 1.8)))
    vib = 0 if capa != "melodia" else .0045 * np.clip((t - .7) / 1, 0, 1) * np.sin(TAU * 5.2 * t)
    ph = TAU * np.cumsum(np.full(n, f) * (1 + vib)) / SR
    x = np.zeros(n)
    for k in range(1, int(min(28, 9000 / f)) + 1):
        r = f * k / fc
        g = 1 / k / np.sqrt((1 - r * r) ** 2 + (r / 1.2) ** 2)
        if g.max() > 2e-3:
            x += np.interp(t, u, g) * (np.sin(k * ph * 1.0012) + np.sin(k * ph * .9986 + k))
    return np.tanh(.6 * x) * _env(n, a, cola) * .8


def _percusion(nota, vel):
    n = int(.6 * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(nota).standard_normal(n)
    if nota == 36:
        return np.sin(TAU * np.cumsum(48 + 110 * np.exp(-t / .03)) / SR) * np.exp(-t / .16)
    if nota == 38:
        return (.5 * np.sin(TAU * 185 * t) * np.exp(-t / .07) + .5 * S.sosfilt(S.butter(2, [900, 7000], "band", fs=SR, output="sos"), r) * np.exp(-t / .1))
    if nota == 41:  # golpe grave de cine
        n = int(4 * SR); t = np.arange(n) / SR; r = np.random.default_rng(1).standard_normal(n)
        return np.tanh(1.6 * np.sin(TAU * np.cumsum(42 * (1 + np.exp(-t / .05))) / SR)) * np.exp(-t / .8) + S.sosfilt(S.butter(2, 350, fs=SR, output="sos"), r) * np.exp(-t / .3)
    return .35 * S.sosfilt(S.butter(2, 7000, "high", fs=SR, output="sos"), r) * np.exp(-t / .035)


GAN = {"melodia": .30, "contra": .19, "pad": .085, "bajo": .26, "arpegio": .12, "pulso": .11, "percusion": .38}
SALA = {"melodia": .35, "contra": .45, "pad": .4, "bajo": .04, "arpegio": .4, "pulso": .2, "percusion": .15}
PAN = {"contra": -.3, "arpegio": .3, "pulso": -.15}


def _ir(rt):
    n, rng = int(rt * 1.1 * SR), np.random.default_rng(5)
    t = np.arange(n) / SR
    out = []
    for _ in range(2):
        h = sum(S.sosfilt(S.butter(2, b, "band", fs=SR, output="sos"), rng.standard_normal(n)) * 10 ** (-3 * t / (rt * k))
                for b, k in (([150, 900], 1), ([900, 3500], .7), ([3500, 9000], .35)))
        h *= np.minimum(1, t / .03)
        out.append(h / np.sqrt((h ** 2).sum()))
    return out


def renderizar(pistas, seg_total, paleta="neutro", reverb=2.2):
    """pistas: {capa: [(inicio_s, dur_s, midi, vel 1-127)]} -> {capa: estéreo}, todas alineadas desde 0."""
    fn = {"neutro": _neutro, "neon": _neon}[paleta]
    N, ir, salida = int((seg_total + reverb + 1) * SR), _ir(reverb), {}
    for capa, notas in pistas.items():
        buf, cache = np.zeros(N), {}
        for t0, d, m, v in notas:
            vv = v / 127
            clave = (m, round(d, 2), round(vv, 1))
            if clave not in cache:
                cache[clave] = _percusion(m, vv) if capa == "percusion" else fn(m, d, vv, capa)
            x, i = cache[clave], int(t0 * SR)
            x = x[: N - i]
            buf[i:i + len(x)] += x * vv ** 1.4
        buf *= GAN[capa]
        p = PAN.get(capa, 0)
        salida[capa] = np.array([buf * g + SALA[capa] * 1.2 * S.fftconvolve(buf, h)[:N] for g, h in zip((1 - p, 1 + p), ir)])
    return salida
