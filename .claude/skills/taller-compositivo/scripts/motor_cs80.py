"""Motor de sonido 'cs80': metal analógico estilo CS-80, capa fría estilo Soma Flux y muralla de sintetizadores.

Todo sale de la intensidad de cada sección (0-1): nivel y brillo de las capas, trémolo, acordes de potencia
(a partir de ~0.65) y saturación (a partir de ~0.8). No usa muestras: es síntesis, inspirada en esos instrumentos.
"""
import os
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy import signal as S
from scipy.ndimage import gaussian_filter1d as G, uniform_filter1d

from sonido import _percusion
from teoria import nota_pc

SR, SB, TAU = 44100, 22050, 2 * np.pi  # SB: los solistas se calculan a media frecuencia
BLQ = 441
CORTES = np.geomspace(150, 10000, 9)
X = (.1, .2, .35, .55, .8, 1)
NIVEL = {  # dB según intensidad
    "pad": (-32, -30, -27, -21, -18, -13.5), "pulso": (-44, -42, -34, -23, -17.5, -13), "arpegio": (-31, -30, -28, -25, -24, -21.5),
    "bajo": (-25, -22, -20, -16, -13, -8.5), "muro": (-90, -90, -90, -60, -23, -11.5), "aire": (-49, -52, -54, -52, -36, -32)}
BRILLO = {  # Hz
    "pad": (230, 300, 550, 1250, 2400, 5800), "pulso": (350, 400, 650, 1700, 3000, 7000),
    "arpegio": (400, 420, 950, 1800, 2600, 3500), "muro": (200, 200, 250, 300, 1200, 4000)}
SALA = {"pad": .45, "pulso": .6, "muro": .3, "arpegio": .8, "bajo": .03, "aire": .3, "solistas": 1.05, "flux": .35, "percusion": .8}
CORTE_BAJO = {"bajo": 0, "percusion": 0, "pad": 70, "muro": 70, "flux": 220}


def hz(m):
    return 440 * 2 ** ((np.asarray(m, float) - 69) / 12)


def _deriva(n, fs, ritmo, semilla):
    r = np.random.default_rng(semilla)
    m = int(n / fs * ritmo * 4) + 8
    return np.interp(np.arange(n) / fs * ritmo * 4, np.arange(m), G(r.standard_normal(m), 1.2))


# ---------- capas de masa ----------
def _sierra(f, n, fase):
    d = f / SR
    p = (fase + np.arange(n) * d) % 1
    y = 2 * p - 1
    a = p < d
    t = p[a] / d
    y[a] -= 2 * t - t * t - 1
    b = p > 1 - d
    t = (p[b] - 1) / d
    y[b] -= t * t + 2 * t + 1
    return y


def _filtro(x, fc):
    """Paso bajo que se mueve: banco de cortes fijos con fundido entre vecinos."""
    pos = np.clip(np.interp(np.log(fc), np.log(CORTES), np.arange(len(CORTES))), 0, len(CORTES) - 1)
    y = np.zeros_like(x)
    for k, c in enumerate(CORTES):
        w = np.clip(1 - np.abs(pos - k), 0, 1).astype(np.float32)
        if w.max() > 0:
            y += w * S.sosfilt(S.butter(2, c, fs=SR, output="sos"), x, axis=-1)
    return y


def _nivelar(x, db, activa):
    p = (x.astype(float) ** 2).mean(0)[::BLQ]
    r = np.sqrt(np.maximum(uniform_filter1d(p, 400), 0))
    r = np.maximum(r, r.max() * .03 + 1e-9)
    g = np.interp(np.arange(x.shape[1]), np.arange(len(r)) * BLQ, r)
    return x / g * 10 ** (db / 20) * activa


def _env(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.clip((n / SR - t) / r, 0, 1) ** 1.5


def _masa(notas, N, a, r, des, octavas=(0,), semilla=1):
    rng, x = np.random.default_rng(semilla), np.zeros((2, N), np.float32)
    for t0, d, m in notas:
        i = int(t0 * SR)
        n = min(int((d + r) * SR), N - i)
        e = _env(n, a, r)
        for c in (0, 1):
            for o in octavas:
                for s in (-1, 1):
                    x[c, i:i + n] += _sierra(float(hz(m + o + s * des * rng.uniform(.6, 1.3))), n, rng.uniform()) * e
    return x


# ---------- solistas ----------
def _cadena(f, lp, hp, ql, qh, pw, semilla):
    """Una de las dos cadenas del CS-80: oscilador -> paso alto -> paso bajo, resonantes. Aditivo, sin aliasing."""
    st, xi = 64, np.arange(len(f))
    ph = TAU * np.cumsum(f) / SB + np.random.default_rng(semilla).uniform(0, 6)
    o, f_, l_, h_ = np.zeros(len(f)), f[::st], lp[::st], hp[::st]
    for k in range(1, max(1, int(min(60, 9500 / f.max()))) + 1):
        a = 1 / k if pw is None else np.sin(np.pi * k * pw[::st]) / k
        r, h = f_ * k / l_, f_ * k / h_
        g = a / np.sqrt((1 - r * r) ** 2 + (r / ql) ** 2) * h * h / np.sqrt((1 - h * h) ** 2 + (h / qh) ** 2)
        if abs(g).max() > 3e-4:
            o += np.interp(xi, xi[::st], g) * np.sin(k * ph)
    return o


def _cs80(notas, vel, semilla):
    """Frase con portamento, filtro que arranca cerrado y rebasa, vibrato tardío. notas: [(midi, segundos)]"""
    cola, T = 2.4, sum(d for _, d in notas)
    n = int((T + cola) * SB)
    t = np.arange(n) / SB
    p, fe, am, vb, chispa, c = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), 0.0
    for i, (m, d) in enumerate(notas):
        i0, i1 = int(c * SB), n if i == len(notas) - 1 else int((c + d) * SB)
        u, at = t[i0:i1] - c, min(.55, d * .6)
        sube = np.sin(np.clip(u / at, 0, 1) * np.pi / 2) ** 2
        p[i0:i1] = m
        fe[i0:i1] = np.where(u < at, -.75 + 1.95 * sube, 1.2 * np.exp(-np.maximum(0, u - at) / 1.4)) + .55 * np.clip((u - 1.7) / 2.2, 0, 1) * (d >= 3)
        am[i0:i1], vb[i0:i1], chispa[i0:i1] = .65 + .35 * sube, np.clip((u - .9) / 1.3, 0, 1), np.exp(-u / .09)
        c += d
    p, fe, am, vb = G(p, .05 * SB), G(fe, .02 * SB), G(am, .025 * SB), G(vb, .05 * SB)
    p = p + .14 * vb * np.sin(TAU * (5.2 * t + .1 * np.sin(TAU * .29 * t))) + .03 * _deriva(n, SB, .6, semilla)
    e = np.sin(np.clip(t / .12, 0, 1) * np.pi / 2) ** 2 * np.clip((T + cola - t) / cola, 0, 1) ** 1.7 * am
    lp1, lp2 = np.clip(780 * vel * 2 ** (1.55 * fe), 200, 7500), np.clip(1050 * vel * 2 ** (1.25 * fe), 200, 8000)
    sn, rm, out = np.sin(TAU * np.cumsum(hz(p)) / SB), np.sin(TAU * np.cumsum(hz(p) * 1.41) / SB), []
    for ch in (-1, 1):
        ens = ch * .045 + .035 * np.sin(TAU * .55 * t + ch * 1.4)
        x = _cadena(hz(p + ens), lp1, np.full(n, 90.), 1.25, .7, None, 1 + ch)
        x += .85 * _cadena(hz(p - ens * 1.2), lp2, np.clip(210 * 2 ** (.5 * fe), 90, 900), 1.5, 1.1, .33 + .07 * np.sin(TAU * .45 * t + ch), 5 + ch)
        out.append(np.tanh(.8 * (x + .3 * sn) * (1 + .5 * chispa * rm)) * e)
    return S.resample_poly(np.array(out), 2, 1, axis=-1)


def _flux_voz(dur, puntos, extraneza, semilla):
    """Tono continuo, casi vocal y sin vibrato: FM inarmónica con formantes. puntos: [(segundo, midi)]"""
    n = int(dur * SB)
    t = np.arange(n) / SB
    x, y = zip(*puntos)
    p = G(np.interp(t, x, y), .09 * SB, mode="nearest")
    I = np.interp(t, [0, dur * .7, dur], [.3, .3 + 4.5 * extraneza, .3 + 2.5 * extraneza])
    ratio = 1.414 if extraneza < .5 else 2.756
    ph, out = TAU * np.cumsum(hz(p)) / SB, []
    v = np.interp(t, [0, min(.5, dur / 3), dur - min(.4, dur / 3), dur], [0, 1, 1, 0]) * (.75 + .25 * np.clip(_deriva(n, SB, 1.1, semilla), -2, 2))
    for ch in (-1, 1):
        m = np.sin(ph * ratio + .8 * I * np.sin(ph * ratio * 2.03 + ch * .4) + ch * .25)
        x = np.sin(ph + I * m) + .4 * np.sin(ph * 2.003 + .7 * I * m)
        f = lambda a, b: S.sosfilt(S.butter(2, [a, b], "band", fs=SB, output="sos"), x)
        w = .5 + .5 * np.sin(TAU * .23 * t + ch + semilla)
        out.append(np.tanh(1.5 * ((f(420, 900) + .9 * f(1500, 2300) + .5 * f(2900, 3900)) * (1 - .5 * w) + f(950, 1500) * w)) * v)
    return S.resample_poly(np.array(out), 2, 1, axis=-1)


def _flux_metal(dur, m, semilla):
    """Metal frotado que crece, tiembla cada vez más deprisa y se corta en seco."""
    n = int(dur * SB)
    t, r, out = np.arange(n) / SB, np.random.default_rng(semilla), np.zeros((2, n))
    for j, q in enumerate((1, 2.756, 4.07, 5.404, 7.13, 8.933)):
        f = float(hz(m)) * q * 2 ** (.25 * _deriva(n, SB, .25, semilla * 9) / 12)
        if f.max() > 9000:
            break
        for c in (0, 1):
            out[c] += np.sin(TAU * np.cumsum(f) / SB + r.uniform(0, 6)) * np.clip(.45 + .8 * _deriva(n, SB, 1.6, semilla * 50 + j * 2 + c), 0, 2) / (1 + j * .55)
    tiembla = G(.55 + .45 * np.sign(np.sin(TAU * np.cumsum(np.interp(t, [0, dur], [7, 27])) / SB)), .003 * SB)
    k = np.clip((t / dur - .45) / .4, 0, 1)
    out *= (1 - k + k * tiembla) * np.sin(np.clip(t / dur / .9, 0, 1) * np.pi / 2) ** 2 * np.clip((dur - t) / .04, 0, 1)
    return S.resample_poly(np.tanh(out), 2, 1, axis=-1)


# ---------- reparto del trabajo ----------
_C = {}


def _iniciar(ctx):
    _C.update(ctx)


def _curva(tabla):
    return np.interp(np.arange(_C["N"]), np.arange(len(_C["I"])) * BLQ, np.interp(_C["I"], X, tabla)).astype(np.float32)


def _activa(tramos):
    """1 donde la capa suena; entra en 50 ms y se va en unos 2 s."""
    k = np.zeros(len(_C["I"]))
    for a, b in tramos:
        k[int(a * SR / BLQ):int(b * SR / BLQ)] = 1
    sale = np.exp(-BLQ / SR / .7)
    y = 0.0
    for i, v in enumerate(k):
        y = y + (v - y) * .2 if v > y else max(v, y * sale)
        k[i] = y
    return np.interp(np.arange(_C["N"]), np.arange(len(k)) * BLQ, k).astype(np.float32)


def _trabajo(t):
    tipo, clave, arg = t
    N = _C["N"]
    if tipo == "voz":
        return clave, arg[0], _cs80(arg[1], arg[2], arg[4]) * arg[3]
    if tipo == "flux":
        t0, e, gan, sem = arg
        x = _flux_voz(e["dur"], e["puntos"], e["extraneza"], sem) * .035 if e["tipo"] == "voz" else _flux_metal(e["dur"], e["nota"], sem) * .075
        return clave, t0, x * gan
    notas, tramos = arg
    if clave == "pad":
        x = _masa(notas, N, .9, 2.2, .07)
    elif clave == "muro":
        x = np.tanh(_masa(notas, N, .35, 2.5, .10, semilla=4) * .55)
    elif clave == "pulso":  # trémolo: notas tenidas con reataques, distintos a cada lado
        x = _masa(notas, N, .05, .3, .05, (0, 12), 9)
        fase = np.interp(np.arange(N) / SR, *_C["fase_pulso"])
        for c, des in enumerate((0, .5)):
            u = (fase + des) % 1
            x[c] *= .22 + .78 * np.minimum(1, u / .12) * np.exp(-u * 1.7)
    elif clave == "arpegio":
        x, rng = np.zeros((2, N), np.float32), np.random.default_rng(3)
        for j, (t0, d, m, v) in enumerate(notas):
            i = int(t0 * SR)
            n = min(int(1.3 * SR), N - i)
            tt = np.arange(n) / SR
            y = (_sierra(float(hz(m + .05)), n, rng.uniform()) + _sierra(float(hz(m - .05)), n, .3)) * np.minimum(1, tt / .018) * np.exp(-tt / .33) * v / 100
            pan = .45 * np.sin(j * .9)
            x[0, i:i + n] += y * (1 - pan)
            x[1, i:i + n] += y * (1 + pan)
    elif clave == "bajo":
        x, rng = np.zeros((2, N), np.float32), np.random.default_rng(2)
        for t0, d, m in notas:
            i, f = int(t0 * SR), float(hz(m))
            n = min(int((d + 1.2) * SR), N - i)
            tt = np.arange(n) / SR
            y = np.sin(TAU * f * tt) * (1 + .25 * np.sin(TAU * .16 * tt + 1)) + .7 * np.sin(TAU * 2.004 * f * tt) + .45 * np.sin(TAU * (f + .6) * tt)
            y += .35 * S.sosfilt(S.butter(2, 380, fs=SR, output="sos"), _sierra(f * 2.004, n, rng.uniform()) + _sierra(f * 1.994, n, .2))
            x[:, i:i + n] += y * _env(n, .35, 1.2)
    else:  # aire
        x = S.sosfilt(S.butter(1, [500, 5000], "band", fs=SR, output="sos"), np.random.default_rng(8).standard_normal((2, N)), axis=1)
    if clave in BRILLO:
        x = _filtro(x, _curva(BRILLO[clave]))
    f = Path(_C["tmp"]) / f"{clave}.npy"
    np.save(f, _nivelar(x, _curva(NIVEL[clave]), _activa(tramos)).astype(np.float32))
    return clave, None, str(f)


def _intensidad(secc, sp, n):
    """Sube de golpe cuando cambia de sección y cae en unos segundos, como una ola que se retira."""
    t, y = np.arange(n) * BLQ / SR, np.zeros(n)
    for _, t0, l, i, s in secc:
        k = (t >= t0 * sp) & (t < (t0 + l) * sp)
        u = (t[k] - t0 * sp) / (l * sp)
        y[k] = i + (float(s.get("intensidad_fin", i)) - i) * u
    y[t >= (secc[-1][1] + secc[-1][2]) * sp] = float(secc[-1][4].get("intensidad_fin", secc[-1][3]))
    baja = .22 * BLQ / SR  # por segundo
    for i in range(1, n):
        y[i] = max(y[i], y[i - 1] - baja)
    return y


def _frases(notas):
    fr = []
    for b, d, m, _ in notas:
        d /= .98
        if fr and abs(fr[-1][0] + sum(x[1] for x in fr[-1][1]) - b) < .05 and len(fr[-1][1]) < 4:
            fr[-1][1].append((m, d))
        else:
            fr.append((b, [(m, d)]))
    return fr


def renderizar(p, pistas, secc, lista, total):
    """-> (mezcla, stems). La saturación es del conjunto: los stems van limpios y no suman exactamente la mezcla."""
    sp = 60 / p["bpm"]
    N = int((total * sp + 7) * SR)
    I = _intensidad(secc, sp, N // BLQ + 2)
    en = lambda b: float(I[min(int(b * sp * SR / BLQ) + 20, len(I) - 1)])
    tramos = lambda c: [(t * sp, (t + l) * sp) for _, t, l, _, s in secc if c in s.get("capas", ["pad", "bajo", "melodia"])]
    px, py = [0.0], [0.0]
    for _, t, l, _, s in secc:
        px.append((t + l) * sp)
        py.append(py[-1] + l / s.get("pulso", {}).get("paso", 1))
    T = []
    for c in ("pad", "bajo", "arpegio"):
        if c in pistas:
            T.append(("masa", c, ([(b * sp, d * sp, m) + ((v,) if c == "arpegio" else ()) for b, d, m, v in pistas[c]], tramos(c))))
    if "pulso" in pistas:
        ten = {}
        for b, d, m, _ in pistas["pulso"]:  # une los reataques en notas tenidas, acorde a acorde
            k = next(i for i, (_, cb, cd, _a) in enumerate(lista) if b < cb + cd * p.get("pulsos_compas", 4) - 1e-6)
            ten.setdefault((k, m), (lista[k][1] * sp, lista[k][2] * p.get("pulsos_compas", 4) * sp, m))
        T.append(("masa", "pulso", (list(ten.values()), tramos("pulso"))))
    if I.max() > .6:
        muro = [(b * sp, d * p.get("pulsos_compas", 4) * sp, m) for i, b, d, a in lista
                if max(secc[i][3], float(secc[i][4].get("intensidad_fin", 0))) > .6 and "pad" in secc[i][4].get("capas", ["pad"])
                for r in [40 + (nota_pc(a.raiz) - 40) % 12] for m in (r, r + 7, r + 12, r + 19, r + 24)]
        if muro:
            T.append(("masa", "muro", (muro, [(t * sp, (t + l) * sp) for _, t, l, i, s in secc if max(i, float(s.get("intensidad_fin", 0))) > .6])))
    T.append(("masa", "aire", ([], [(0, total * sp)])))
    sem = 0
    for capa, g in (("melodia", 1), ("contra", .62)):
        for b, ns in _frases(pistas.get(capa, [])):
            i = en(b)
            amp, vel = np.interp(i, X, (.11, .13, .16, .18, .22, .35)) * g, np.interp(i, X, (.5, .55, .75, .9, 1.1, 1.33)) * (1 if g == 1 else .8)
            ns = [(m, d * sp) for m, d in ns]
            sem += 1
            T.append(("voz", "solistas", (b * sp, ns, vel, amp, sem)))
            if capa == "melodia" and i > .9:  # en la muralla el tema se dobla una octava por debajo
                T.append(("voz", "solistas", (b * sp, [(m - 12, d) for m, d in ns], vel * .9, amp * .6, sem + 500)))
    for k, (b, e) in enumerate(p.get("_flux", [])):
        e = {**e, "dur": e["dur"] * sp, "puntos": [(x * sp, m) for x, m in e.get("puntos", [])]}
        T.append(("flux", "flux", (b * sp, e, float(np.interp(en(b), X, (4.2, 4.4, 4.2, 4.6, 5, 11))) * e["volumen"], k + 1)))
    stems = {}
    with tempfile.TemporaryDirectory() as tmp:
        ctx = dict(N=N, I=I, tmp=tmp, fase_pulso=(px, py))
        with Pool(min(4, os.cpu_count() or 1), _iniciar, (ctx,)) as pool:
            for clave, t0, x in pool.imap_unordered(_trabajo, T, chunksize=1):
                if t0 is None:
                    stems[clave] = np.load(x)
                    continue
                z = stems.setdefault(clave, np.zeros((2, N), np.float32))
                i = int(t0 * SR)
                n = min(x.shape[1], N - i)
                z[:, i:i + n] += x[:, :n]
    if "percusion" in pistas:
        z = np.zeros((2, N), np.float32)
        for b, d, m, v in pistas["percusion"]:
            x, i = _percusion(m, v / 127) * (v / 127) ** 1.4 * .45, int(b * sp * SR)
            z[:, i:i + len(x)] += x[:N - i]
        stems["percusion"] = z
    # vacío: todo contiene la respiración justo antes de la sección siguiente; la sala sigue sonando
    vac, tt = np.zeros(len(I)), np.arange(len(I)) * BLQ / SR
    for _, t, l, _, s in secc:
        if s.get("vacio_final"):
            fin = (t + l) * sp
            vac = np.minimum(vac, np.interp(tt, [fin - s["vacio_final"] * sp - .3, fin - s["vacio_final"] * sp, fin - .05, fin], [0, -16, -16, 0]))
    vac = np.interp(np.arange(N), np.arange(len(vac)) * BLQ, 10 ** (vac / 20)).astype(np.float32)
    r, n = np.random.default_rng(99), int(7 * SR)
    t, ir = np.arange(n) / SR, []
    for _ in (0, 1):
        h = sum(S.sosfilt(S.butter(2, b, "band", fs=SR, output="sos"), r.standard_normal(n)) * 10 ** (-3 * t / rt)
                for b, rt in (([120, 300], 4.5), ([300, 1200], 6), ([1200, 3500], 4.5), ([3500, 9000], 2.2))) * np.minimum(1, t / .08)
        ir.append(np.concatenate([np.zeros(1543), h / np.sqrt((h ** 2).sum())]))
    mezcla, final = np.zeros((2, N)), np.clip((N / SR - np.arange(N) / SR) / 6, 0, 1) ** 1.4
    for k in stems:
        x = stems[k] * vac
        hp = CORTE_BAJO.get(k, 110)
        if hp:
            x = S.sosfilt(S.butter(2, hp, "high", fs=SR, output="sos"), x)
        x = x + .75 * SALA[k] * np.array([S.fftconvolve(x[c], ir[c])[:N] for c in (0, 1)])
        m, s = x.mean(0), (x[0] - x[1]) / 2 * .62
        stems[k] = (np.array([m + s, m - s]) * final).astype(np.float32)
        mezcla += stems[k]
    ref = np.percentile(np.abs(mezcla), 99.9)
    aprieta = np.interp(np.arange(N), np.arange(len(I)) * BLQ, 10 ** (np.interp(I, (.5, .8, 1), (-4, 0, 5.5)) / 20))
    y = np.tanh(mezcla / ref * aprieta) / np.maximum(1, aprieta ** .75)
    if not np.isfinite(y).all():
        raise RuntimeError("El motor ha producido valores no válidos")
    return S.sosfilt(S.butter(2, 28, "high", fs=SR, output="sos"), y), stems
