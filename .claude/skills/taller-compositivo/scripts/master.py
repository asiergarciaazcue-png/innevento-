#!/usr/bin/env python3
"""Análisis y mastering de trabajo.

    python3 master.py analizar mezcla.wav [--referencia ref.wav]
    python3 master.py masterizar mezcla.wav -o master.wav [--referencia ref.wav] [--lufs -14] [--techo -1] [--eq 0.5] [--comp suave|no]

Lee cualquier formato si hay ffmpeg; WAV sin él. Nunca sobrescribe la mezcla.
"""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from scipy import signal as S
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, uniform_filter1d

BANDAS = [("subgrave", 25, 60), ("grave", 60, 150), ("medio-grave", 150, 400), ("medio", 400, 1500), ("presencia", 1500, 5000), ("brillo", 5000, 10000), ("aire", 10000, 16000)]


def leer(ruta):
    ruta = Path(ruta)
    if not ruta.is_file():
        sys.exit(f"No existe el archivo: {ruta}")
    with tempfile.TemporaryDirectory() as tmp:
        if shutil.which("ffmpeg"):
            w = Path(tmp) / "x.wav"
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ruta, "-vn", "-ac", "2", "-c:a", "pcm_f32le", w], capture_output=True, text=True)
            if r.returncode:
                sys.exit(f"No se puede leer {ruta}: {r.stderr.strip()[:200]}")
            sr, x = wavfile.read(w)
        else:
            sr, x = wavfile.read(ruta)
    if x.dtype.kind in "iu":
        x = x / np.iinfo(x.dtype).max
    x = np.atleast_2d(x.astype(float).T)
    if len(x) == 1:
        x = np.vstack([x, x])
    if x.shape[1] < sr * 3 or np.abs(x).max() < 1e-5:
        sys.exit("El audio dura menos de 3 s o está en silencio")
    return sr, x


def _k(x, sr):
    """Ponderación K de ITU-R BS.1770, recalculada para cualquier frecuencia de muestreo."""
    f0, G, Q = 1681.974450955533, 3.999843853973347, .7071752369554196
    K, Vh = np.tan(np.pi * f0 / sr), 10 ** (G / 20); Vb = Vh ** .4996667741545416; a0 = 1 + K / Q + K * K
    x = S.lfilter([(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0], [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0], x)
    f0, Q = 38.13547087602444, .5003270373238773; K = np.tan(np.pi * f0 / sr); a0 = 1 + K / Q + K * K
    return S.lfilter([1, -2, 1], [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0], x)


def _bloques(x, sr, dur, paso):
    c = np.concatenate([[0], np.cumsum((_k(x, sr) ** 2).sum(0))]); n, h = int(dur * sr), int(paso * sr)
    i = np.arange(0, len(c) - n, h)
    return np.maximum((c[i + n] - c[i]) / n, 1e-12)


def lufs(x, sr):
    db = lambda z: -.691 + 10 * np.log10(z)
    b = _bloques(x, sr, .4, .1); b = b[db(b) > -70]
    return float(db(b[db(b) > db(b.mean()) - 10].mean())) if len(b) else -70.0


def rango(x, sr):
    st = -.691 + 10 * np.log10(_bloques(x, sr, 3, .1)); v = st[st > -70]
    v = v[v > 10 * np.log10(np.mean(10 ** (v / 10))) - 20]
    return float(np.percentile(v, 95) - np.percentile(v, 10)), float(st.max())


def pico_real(x):
    return float(20 * np.log10(max(np.abs(S.resample_poly(x, 4, 1, axis=1)).max(), 1e-9)))


def espectro(x, sr):
    f, P = S.welch(x, sr, nperseg=8192, axis=1); return f, P.mean(0) + 1e-16


def bandas(x, sr):
    f, P = espectro(x, sr); v = np.array([10 * np.log10(P[(f >= a) & (f < b)].sum()) for _, a, b in BANDAS]); return v - 10 * np.log10(P[(f > 25) & (f < 16000)].sum())


def medir(x, sr):
    lra, st = rango(x, sr); m, s = x.mean(0), (x[0] - x[1]) / 2
    lp = S.butter(2, 120, fs=sr, output="sos"); g = S.sosfilt(lp, x, axis=1); gs = (g[0] - g[1]) / 2
    corr = float((x[0] * x[1]).mean() / np.sqrt((x[0] ** 2).mean() * (x[1] ** 2).mean() + 1e-20))
    return {"lufs": lufs(x, sr), "st_max": st, "lra": lra, "pico": pico_real(x), "corr": corr,
            "anchura": 10 * np.log10((s ** 2).mean() / ((m ** 2).mean() + 1e-20) + 1e-9),
            "lado_grave": 10 * np.log10((gs ** 2).mean() / ((g.mean(0) ** 2).mean() + 1e-20) + 1e-9),
            "clip": int((np.abs(x) >= .9999).sum()), "dc": float(np.abs(x.mean(1)).max()), "bandas": bandas(x, sr)}


def diagnostico(m, ref=None):
    d = []
    if m["clip"] > 20: d.append(f"La mezcla ya llega saturada ({m['clip']} muestras al máximo). Eso no lo arregla el máster: vuelve a exportarla más baja.")
    if m["pico"] > -1: d.append("Poco margen antes de masterizar: mejor exportar con picos sobre -6 dB y sin limitador en el máster.")
    if m["corr"] < 0: d.append("Fase muy abierta: en mono (móvil, algunas salas) desaparecerán cosas.")
    if m["lado_grave"] > -12: d.append("Hay graves abiertos en estéreo: pierden pegada; conviene centrarlos.")
    if m["lra"] < 4: d.append("Dinámica muy estrecha: no conviene comprimir más.")
    if m["dc"] > .003: d.append("Hay desplazamiento de continua: se corrige con el filtro de graves.")
    if ref is not None:
        for (n, *_), a in zip(BANDAS, m["bandas"] - ref["bandas"]):
            if abs(a) > 4: d.append(f"{n.capitalize()}: {abs(a):.0f} dB {'por encima' if a > 0 else 'por debajo'} de la referencia. Si supera 6 dB, se arregla en la mezcla.")
    return d or ["Nada preocupante en las mediciones."]


def tabla(cols):
    F = [("Volumen integrado (LUFS)", "lufs", 1), ("Volumen máximo a 3 s (LUFS)", "st_max", 1), ("Rango dinámico (LU)", "lra", 1), ("Pico real (dBTP)", "pico", 1), ("Correlación estéreo", "corr", 2)]
    L = ["| Medida | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    L += [f"| {n} | " + " | ".join(f"{m[k]:.{d}f}" for m in cols.values()) + " |" for n, k, d in F]
    L += [f"| {n} {a}-{b} Hz (dB rel.) | " + " | ".join(f"{m['bandas'][i]:.1f}" for m in cols.values()) + " |" for i, (n, a, b) in enumerate(BANDAS)]
    return "\n".join(L)


def eq_referencia(x, sr, ref, sr_ref, cantidad, tope=3):
    """EQ de fase lineal hacia la referencia, muy suavizada y limitada a ±3 dB."""
    ejes = np.geomspace(30, 15000, 60); curva = []
    for y, s in ((x, sr), (ref, sr_ref)):
        f, P = espectro(y, s); c = np.interp(ejes, f, 10 * np.log10(P)); curva.append(gaussian_filter1d(c, 4))
    d = curva[1] - curva[0]; d = np.clip((d - np.median(d)) * cantidad, -tope, tope)
    fr = np.linspace(0, sr / 2, 1025); g = 10 ** (np.interp(fr, ejes, d, left=0, right=d[-1]) / 20)
    h = S.firwin2(4095, fr, g, fs=sr)
    return S.fftconvolve(x, h[None], mode="full", axes=1)[:, 2047:2047 + x.shape[1]], d


def compresor(x, sr, ratio=1.6):
    e = np.sqrt(uniform_filter1d((S.sosfilt(S.butter(1, 100, "high", fs=sr, output="sos"), x, axis=1) ** 2).mean(0), int(.08 * sr))); db = 20 * np.log10(e + 1e-9)
    um = np.percentile(db, 75); red = -np.maximum(0, db - um) * (1 - 1 / ratio); red = np.maximum(red, -3)
    red = gaussian_filter1d(red[::32], .05 * sr / 32); red = np.interp(np.arange(x.shape[1]), np.arange(len(red)) * 32, red)
    return x * 10 ** (red / 20), float(-red.min())


def limitador(x, sr, techo):
    """Anticipativo, midiendo pico real a 4x."""
    lim = 10 ** ((techo - .1) / 20); up = np.abs(S.resample_poly(x, 4, 1, axis=1)).max(0)
    p = up[:len(up) // 4 * 4].reshape(-1, 4).max(1); p = np.pad(p, (0, x.shape[1] - len(p)), mode="edge")
    n = int(.005 * sr) | 1
    red = np.maximum(0, 20 * np.log10(np.maximum(p, 1e-9) / lim)); red = maximum_filter1d(red, 2 * n + 1)
    # liberación exponencial y suavizado que cabe dentro de la anticipación
    k, r, y = np.exp(-32 / (.12 * sr)), red[:len(red) // 32 * 32].reshape(-1, 32).max(1), 0.0; out = np.empty_like(r)
    for i, v in enumerate(r):
        y = max(v, y * k); out[i] = y
    red = np.maximum(red, np.interp(np.arange(len(red)), np.arange(len(out)) * 32 + 16, out)); red = uniform_filter1d(red, n)
    return x * 10 ** (-red / 20), float(red.max()), float((red > 1).mean())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accion", choices=("analizar", "masterizar")); ap.add_argument("mezcla"); ap.add_argument("-o", "--salida")
    ap.add_argument("--referencia"); ap.add_argument("--lufs", type=float, default=-14); ap.add_argument("--techo", type=float, default=-1)
    ap.add_argument("--eq", type=float, default=.5, help="0-1: cuánto acercarse a la referencia"); ap.add_argument("--comp", choices=("suave", "no"), default="no")
    a = ap.parse_args()
    sr, x = leer(a.mezcla); antes = medir(x, sr); ref = None; cols = {"Mezcla": antes}
    if a.referencia:
        sr_r, r = leer(a.referencia); ref = medir(r, sr_r); cols["Referencia"] = ref
    diag = "\n".join("- " + d for d in diagnostico(antes, ref))
    if a.accion == "analizar":
        print(tabla(cols) + "\n\n" + diag); return
    sal = Path(a.salida or Path(a.mezcla).with_name(Path(a.mezcla).stem + "_master.wav"))
    if sal.suffix.lower() != ".wav": sys.exit("La salida tiene que ser .wav")
    if sal.resolve() in {Path(q).resolve() for q in (a.mezcla, a.referencia) if q}: sys.exit("La salida no puede ser el mismo archivo que la mezcla o la referencia")
    pasos = ["Corte por debajo de 25 Hz"]; x = S.sosfiltfilt(S.butter(2, 25, "high", fs=sr, output="sos"), x, axis=1)
    m, s = x.mean(0), (x[0] - x[1]) / 2; s = S.sosfiltfilt(S.butter(2, 110, "high", fs=sr, output="sos"), s); x = np.array([m + s, m - s]); pasos.append("Graves por debajo de 110 Hz centrados en mono")
    if ref is not None and a.eq > 0:
        x, d = eq_referencia(x, sr, r, sr_r, a.eq); pasos.append(f"EQ hacia la referencia al {a.eq*100:.0f} %, entre {d.min():+.1f} y {d.max():+.1f} dB")
    if a.comp == "suave":
        x, gr = compresor(x, sr); pasos.append(f"Compresión suave, máximo {gr:.1f} dB")
    g = a.lufs - lufs(x, sr); base = x
    for _ in range(6):  # el limitador resta volumen: se compensa, pero sin pasar de 6 dB de reducción
        y, gr, fr = limitador(base * 10 ** (g / 20), sr, a.techo); e = a.lufs - lufs(y, sr)
        if abs(e) < .1 or (gr > 6 and e > 0): break
        g += e
    if gr > 6:
        g -= gr - 6; y, gr, fr = limitador(base * 10 ** (g / 20), sr, a.techo)
    pasos.append(f"Ganancia {g:+.1f} dB y limitador a {a.techo} dBTP: máximo {gr:.1f} dB, activo más de 1 dB el {fr*100:.1f} % del tiempo")
    q = 2 ** 23 - 1; ruido = (np.random.default_rng(0).random(y.shape) - np.random.default_rng(1).random(y.shape)) / q
    sal.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(sr), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", sal], input=(y + ruido).T.astype("<f8").tobytes(), check=True)
    else:
        wavfile.write(sal, sr, y.T.astype(np.float32))
    des = medir(y, sr); cols["Máster"] = des
    fin = [f"# Informe de mastering: {sal.name}", "", tabla(cols), "", "## Qué se ha hecho", ""] + ["- " + z for z in pasos] + ["", "## Observaciones sobre la mezcla", "", diag]
    if abs(des["lufs"] - a.lufs) > .3: fin += ["", f"**No se ha llegado a {a.lufs} LUFS** (se queda en {des['lufs']:.1f}): exigía limitar más de 6 dB y aplastaría los golpes. Para subir más, controla los picos en la mezcla."]
    sal.with_suffix(".informe.md").write_text("\n".join(fin) + "\n", encoding="utf-8"); print("\n".join(fin))


if __name__ == "__main__":
    main()
