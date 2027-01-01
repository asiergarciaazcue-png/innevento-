#!/usr/bin/env python3
"""Partitura JSON -> MIDI por pistas, audio de escucha, stems alineados y ficha doble (llana + técnica).

    python3 componer.py pieza.json -o salida [--sonido neutro|neon|cs80] [--stems] [--sin-audio]

El formato está en referencias/formato-partitura.md. Aquí no se decide nada musical: se ejecuta y se comprueba.
"""
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from teoria import MODOS, Acorde, ErrorMusical, en_espanol, grado_a_midi, nota_pc, voces  # noqa: E402

CAPAS = ("melodia", "contra", "pad", "bajo", "arpegio", "pulso", "percusion")
PROGRAMA = {"melodia": 81, "contra": 48, "pad": 89, "bajo": 38, "arpegio": 4, "pulso": 4}  # General MIDI, base 0
PERC = {"bombo": 36, "caja": 38, "hat": 42, "golpe": 41}
CAMPOS = {"nombre", "compases", "intensidad", "acordes", "capas", "melodia", "contra", "arpegio", "pulso", "percusion", "sensacion", "por_que", "bajo_pedal",
          "intensidad_fin", "vacio_final", "flux"}


def desarrollar(ev, motivos, pieza, oct_base):
    """Aplica las transformaciones a un motivo. Devuelve [(midi|None, pulsos)]."""
    if "notas" in ev:
        notas = ev["notas"]
    elif ev.get("motivo") in motivos:
        notas = motivos[ev["motivo"]]
    else:
        raise ErrorMusical(f"Motivo desconocido: {ev.get('motivo')!r}. Definidos: {', '.join(motivos) or 'ninguno'}")
    notas = [list(n) for n in notas]
    if ev.get("retrogradar"):
        notas.reverse()
    if "fragmento" in ev:  # [desde, hasta) en número de notas
        notas = notas[slice(*ev["fragmento"])]
    eje = next((n[0] for n in notas if isinstance(n[0], int)), 1)
    out = []
    for g, d in notas:
        d = d * ev.get("aumentar", 1)
        if d <= 0:
            raise ErrorMusical("Hay una nota con duración cero o negativa")
        if g == "r":
            out.append((None, d))
            continue
        if isinstance(g, str) and not re.fullmatch(r"[A-G].*", g):
            alt = g.rstrip("0123456789-"); num = int(g[len(alt):])
        elif isinstance(g, str):
            alt, num = None, g
        else:
            alt, num = "", int(g)
        if alt is not None:
            if ev.get("invertir"):
                num = 2 * eje - num
            num += ev.get("transponer", 0)
            num = f"{alt}{num}" if alt else num
        elif ev.get("invertir") or ev.get("transponer"):
            raise ErrorMusical("'invertir' y 'transponer' necesitan grados (5, 'b6'), no notas absolutas")
        out.append((grado_a_midi(num, pieza["tonica"], pieza["modo"], oct_base) + 12 * ev.get("octava", 0), d))
    return out


def leer_flux(nom, s, t, largo, p):
    """Gestos de la capa fría: fuera del MIDI porque se deslizan entre las notas."""
    out = []
    for e in s.get("flux", []):
        malos = set(e) - {"tipo", "inicio", "dur", "puntos", "nota", "extraneza", "desafinado", "octava", "volumen"}
        if malos:
            raise ErrorMusical(f"{nom}: campos de flux desconocidos: {', '.join(sorted(malos))}")
        if e.get("tipo") not in ("voz", "metal") or not e.get("dur", 0) > 0:
            raise ErrorMusical(f"{nom}: cada gesto de flux necesita 'tipo' (voz o metal) y 'dur' en pulsos")
        ini, midi = e.get("inicio", 0), lambda g: grado_a_midi(g, p["tonica"], p["modo"], 4 + e.get("octava", 0)) + e.get("desafinado", .35)
        if not 0 <= ini < largo:
            raise ErrorMusical(f"{nom}: un gesto de flux empieza fuera de la sección")
        d = dict(tipo=e["tipo"], dur=float(e["dur"]), extraneza=float(np.clip(e.get("extraneza", .4), 0, 1)), volumen=float(e.get("volumen", 1)))
        if e["tipo"] == "voz":
            if not e.get("puntos") or any(b[0] <= a[0] for a, b in zip(e["puntos"], e["puntos"][1:])):
                raise ErrorMusical(f"{nom}: la voz de flux necesita 'puntos' [[pulso, grado], …] en orden")
            d["puntos"] = [(x, midi(g)) for x, g in e["puntos"]]
        else:
            d["nota"] = midi(e.get("nota", 1))
        out.append((t + ini, d))
    return out


def construir(p):
    p["_flux"] = []
    for k in ("titulo", "tonica", "modo", "bpm", "secciones"):
        if k not in p:
            raise ErrorMusical(f"Falta el campo '{k}'")
    if p["modo"] not in MODOS:
        raise ErrorMusical(f"Modo desconocido: {p['modo']}. Opciones: {', '.join(MODOS)}")
    pc = p.get("pulsos_compas", 4)
    pistas = {c: [] for c in CAPAS}  # (inicio, dur, midi, vel) en pulsos
    secc, lista, avisos, previo, t = [], [], [], None, 0.0
    for i, s in enumerate(p["secciones"]):
        nom = s.get("nombre", f"Sección {i+1}")
        if set(s) - CAMPOS:
            raise ErrorMusical(f"{nom}: campos desconocidos: {', '.join(sorted(set(s) - CAMPOS))}")
        largo, inten = s["compases"] * pc, float(s.get("intensidad", .5))
        prox = float(p["secciones"][i + 1].get("intensidad", inten)) if i + 1 < len(p["secciones"]) else inten * .7
        if not 0 <= inten <= 1 or not 0 <= float(s.get("intensidad_fin", inten)) <= 1:
            raise ErrorMusical(f"{nom}: la intensidad va de 0 a 1")
        if not 0 <= s.get("vacio_final", 0) < largo:
            raise ErrorMusical(f"{nom}: 'vacio_final' se mide en pulsos y debe caber en la sección")
        p["_flux"] += leer_flux(nom, s, t, largo, p)
        capas = s.get("capas", ["pad", "bajo", "melodia"])
        malas = set(capas) - set(CAPAS)
        if malas:
            raise ErrorMusical(f"{nom}: capas desconocidas: {', '.join(malas)}")
        for c in ("melodia", "contra", "percusion"):
            if c in capas and c not in s:
                raise ErrorMusical(f"{nom}: la capa '{c}' está activada pero no tiene contenido")
            if c in s and c not in capas:
                raise ErrorMusical(f"{nom}: hay contenido para '{c}' pero no está en 'capas'")
        ciclo = sum(d for _, d in s["acordes"]) * pc
        if ciclo <= 0 or abs(largo / ciclo - round(largo / ciclo)) > 1e-6:
            raise ErrorMusical(f"{nom}: los acordes suman {ciclo/pc:g} compases y la sección tiene {s['compases']}")
        fin_i = s.get("intensidad_fin")
        curva = lambda u: inten + (fin_i - inten) * u if fin_i is not None else inten + (prox - inten) * .5 * u ** 2
        vel = lambda b, base=0: int(np.clip(38 + 72 * curva((b - t) / largo) + base, 20, 122))
        acs, b = [], t
        while b < t + largo - 1e-6:
            for txt, d in s["acordes"]:
                a = Acorde(txt, p["tonica"])
                acs.append((b, d * pc, a)); lista.append((i, b, d, a)); b += d * pc
        for b, d, a in acs:
            previo = v = voces(a, previo)
            if "pad" in capas:
                pistas["pad"] += [(b, d * .98, m, vel(b, -14)) for m in v]
            if "bajo" in capas:
                raiz = nota_pc(s.get("bajo_pedal") or a.bajo)
                m = 28 + (raiz - 28) % 12
                pistas["bajo"].append((b, d * .97, m, vel(b, -2)))
                if inten >= .7:
                    pistas["bajo"].append((b, d * .97, m + 12, vel(b, -20)))
            if "arpegio" in capas:
                orden, paso = s.get("arpegio", {}).get("orden", [0, 2, 1, 3]), s.get("arpegio", {}).get("paso", .5)
                pistas["arpegio"] += [(b + k * paso, paso * 1.6, v[orden[k % len(orden)] % len(v)] + 12, vel(b, -18 + 9 * (k % len(orden) == 0)))
                                      for k in range(int(round(d / paso)))]
            if "pulso" in capas:
                paso = s.get("pulso", {}).get("paso", 1)
                sube = 12 * s.get("pulso", {}).get("octava", 0)
                pistas["pulso"] += [(b + k * paso, paso * .6, m + sube, vel(b, -16 + 6 * (k % 2 == 0))) for k in range(int(round(d / paso))) for m in v[:2]]
        for capa, octb in (("melodia", p.get("octava_melodia", 4)), ("contra", p.get("octava_contra", 3))):
            fin = -1.0
            for ev in sorted(s.get(capa, []), key=lambda e: e.get("inicio", 0)):
                q = t + ev.get("inicio", 0)
                if q < fin - 1e-6:
                    raise ErrorMusical(f"{nom}: dos frases de '{capa}' se pisan en el pulso {q-t:g}")
                notas = desarrollar(ev, p.get("motivos", {}), p, octb)
                tot = sum(d for _, d in notas)
                if q + tot > t + largo + 1e-6:
                    raise ErrorMusical(f"{nom}: la frase de '{capa}' que empieza en {q-t:g} se sale por {q+tot-t-largo:g} pulsos")
                x = q
                for k, (m, d) in enumerate(notas):
                    if m is not None:
                        arco = 9 * np.sin(np.pi * (x - q + d / 2) / tot)
                        pistas[capa].append((x, d * .98, m, vel(x, int(arco) + (6 if capa == "melodia" else -8))))
                    x += d
                fin = x
        for nombre, patron in s.get("percusion", {}).items():  # 'x...x...' por compás o con otra longitud: se repite
            if nombre not in PERC:
                raise ErrorMusical(f"{nom}: percusión desconocida {nombre!r}. Opciones: {', '.join(PERC)}")
            if nombre == "golpe":
                pistas["percusion"] += [(t + (c - 1) * pc, 1, 41, vel(t, 12)) for c in patron]  # lista de compases
                continue
            paso = pc / len(patron)
            for k in range(int(round(largo / paso))):
                if patron[k % len(patron)] in "xX":
                    pistas["percusion"].append((t + k * paso, paso * .9, PERC[nombre], vel(t, 8 if patron[k % len(patron)] == "X" else -4)))
        secc.append((nom, t, largo, inten, s)); t += largo
    return {k: sorted(v) for k, v in pistas.items() if v}, secc, lista, t


def revisar(pistas, secc, lista, p):
    """Observaciones, no prohibiciones: lo que conviene escuchar con atención."""
    av, mel = [], pistas.get("melodia", [])
    pc = p.get("pulsos_compas", 4)
    donde = lambda b: f"{next(n for n, t, l, *_ in reversed(secc) if b >= t - 1e-6)}, compás {int(b // pc) + 1}"
    for capa in ("melodia", "contra"):
        for b, d, m, _ in pistas.get(capa, []):
            for _, cb, cd, a in lista:
                solape = min(b + d, cb + cd * pc) - max(b, cb)
                if solape >= 1 and any((m - x) % 12 == 1 for x in a.pcs) and m % 12 not in a.pcs:
                    av.append(f"Roce fuerte en {capa} ({donde(max(b, cb))}): la nota queda medio tono por encima de una nota de {a.simbolo}. Vale si buscas dolor; si no, cámbiala.")
    if mel:
        ms = [m for *_, m, _ in mel]
        if max(ms) - min(ms) > 24:
            av.append(f"La melodía abarca {max(ms)-min(ms)} semitonos: difícil de cantar, posible para un sintetizador.")
        picos = [b for b, _, m, _ in mel if m == max(ms)]
        total = secc[-1][1] + secc[-1][2]
        av.append(f"Nota más aguda: {len(picos)} vez/veces, la primera al {100*picos[0]/total:.0f} % de la pieza ({donde(picos[0])}). Si aparece pronto o muchas veces, el clímax pierde fuerza.")
        for (b0, d0, a, _), (b1, _, b_, _) in zip(mel, mel[1:]):
            if abs(b_ - a) > 12 and b1 - b0 - d0 < 1:
                av.append(f"Salto de {abs(b_-a)} semitonos ({donde(b1)}).")
    ints = [x for *_, i, s in secc for x in (i, s.get("intensidad_fin", i))]
    if len(ints) > 2 and max(ints) - min(ints) < .3:
        av.append("La intensidad casi no varía entre secciones: riesgo de pieza plana.")
    return list(dict.fromkeys(av))


def escribir_midi(ruta, pistas, secc, p):
    import mido
    tpb, tempo, pc = 480, mido.bpm2tempo(p["bpm"]), p.get("pulsos_compas", 4)
    mf = mido.MidiFile(ticks_per_beat=tpb)
    g = mido.MidiTrack(); mf.tracks.append(g)
    g.append(mido.MetaMessage("track_name", name=p["titulo"].encode("latin-1", "replace").decode("latin-1")))
    g.append(mido.MetaMessage("set_tempo", tempo=tempo)); g.append(mido.MetaMessage("time_signature", numerator=pc, denominator=4))
    ult = 0
    for n, t, *_ in secc:
        k = int(t * tpb); g.append(mido.MetaMessage("marker", text=n.encode("latin-1", "replace").decode("latin-1"), time=k - ult)); ult = k
    canal = 0
    for capa, notas in pistas.items():
        tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage("track_name", name=capa.capitalize()))
        ch = 9 if capa == "percusion" else canal
        if ch != 9:
            canal += 1; tr.append(mido.Message("program_change", program=PROGRAMA[capa], channel=ch))
        ev = []
        for b, d, m, v in notas:
            ev += [(int(round(b * tpb)), 1, m, v), (int(round((b + d) * tpb)), 0, m, 0)]
        ult = 0
        for k, on, m, v in sorted(ev):
            tr.append(mido.Message("note_on" if on else "note_off", note=m, velocity=v, channel=ch, time=k - ult)); ult = k
    mf.save(ruta)


def reloj(s):
    return f"{int(s // 60)}:{int(s % 60):02d}"


def ficha(p, pistas, secc, lista, avisos, total):
    sp, pc = 60 / p["bpm"], p.get("pulsos_compas", 4)
    L = [f"# {p['titulo']}", "", f"**Intención:** {p.get('intencion', '—')}", "",
         f"**Tonalidad:** {en_espanol(p['tonica'])} {p['modo'].replace('_', ' ')} ({p['tonica']}) · **Tempo:** {p['bpm']} · **Compás:** {pc}/4 · **Duración:** {reloj(total*sp)}", "",
         "## Recorrido", "", "| Tiempo | Compás | Sección | Intensidad | Qué se busca | Por qué funciona |", "|---|---|---|---|---|---|"]
    for n, t, l, i, s in secc:
        L.append(f"| {reloj(t*sp)} | {int(t//pc)+1} | {n} | {'█'*round(i*8)} {i:.2f} | {s.get('sensacion','')} | {s.get('por_que','')} |")
    L += ["", "## Acordes, para tocarlos", "", "El grado indica la función: el mismo grado hace el mismo papel en cualquier tono.", ""]
    for k, (n, *_r) in enumerate(secc):
        vistos, fila = set(), []
        for i, b, d, a in lista:
            if i == k:
                fila.append(f"{a.simbolo} ({d:g})")
        s = secc[k][4]; ciclo = len(s["acordes"])
        L += [f"**{n}** — {' → '.join(fila[:ciclo])}" + (f"  ×{len(fila)//ciclo}" if len(fila) > ciclo else "") + "  *(compases)*", "",
              "| Acorde | Grado | Notas |", "|---|---|---|"]
        for i, b, d, a in lista:
            if i == k and a.simbolo not in vistos:
                vistos.add(a.simbolo)
                nn = ([en_espanol(a.bajo) + " (bajo)"] if a.bajo != a.raiz else []) + [en_espanol(x) for x in a.nombres]
                L.append(f"| {a.simbolo} | {a.grado(p['tonica'])} | {' · '.join(nn)} |")
        if s.get("bajo_pedal"):
            L.append(f"\nEl bajo se queda fijo en **{en_espanol(s['bajo_pedal'])}** durante toda la sección.")
        L.append("")
    L += ["## Para escuchar con atención", ""] + [f"- {a}" for a in avisos] + ["", "## Pistas", "", ", ".join(pistas) + (" (y flux, solo en audio)" if p["_flux"] else ""), ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json"); ap.add_argument("-o", "--salida", default="salida")
    ap.add_argument("--sonido", choices=("neutro", "neon", "cs80"), default="neutro")
    ap.add_argument("--stems", action="store_true", help="un WAV por pista, alineados desde el compás 1")
    ap.add_argument("--sin-audio", action="store_true")
    a = ap.parse_args()
    try:
        p = json.loads(Path(a.json).read_text(encoding="utf-8"))
        pistas, secc, lista, total = construir(p)
    except (ErrorMusical, json.JSONDecodeError) as e:
        sys.exit(f"ERROR en la partitura: {e}")
    avisos = revisar(pistas, secc, lista, p)
    out = Path(a.salida); out.mkdir(parents=True, exist_ok=True)
    base = re.sub(r"[^\w]+", "_", p["titulo"].lower()).strip("_")
    escribir_midi(out / f"{base}.mid", pistas, secc, p)
    (out / f"{base}_ficha.md").write_text(ficha(p, pistas, secc, lista, avisos, total), encoding="utf-8")
    if not a.sin_audio:
        from scipy.io import wavfile
        from sonido import SR, renderizar
        sp = 60 / p["bpm"]
        if a.sonido == "cs80":
            from motor_cs80 import renderizar as cs80
            mezcla, st = cs80(p, pistas, secc, lista, total)
        else:
            if p["_flux"]:
                avisos.append(f"La pieza tiene gestos de flux, que solo suenan con --sonido cs80 (ahora: {a.sonido}).")
            st = renderizar({c: [(b * sp, d * sp, m, v) for b, d, m, v in n] for c, n in pistas.items()}, total * sp, a.sonido, p.get("reverb", 2.2))
            mezcla = sum(st.values())
        g = .8 / np.abs(mezcla).max()
        guardar = lambda f, x: wavfile.write(f, SR, (np.clip(x * g, -1, 1).T * 32767).astype(np.int16))
        guardar(out / f"{base}.wav", mezcla)
        if a.stems:
            (out / "stems").mkdir(exist_ok=True)
            ganancia_stems = min(1, .9 / g / max(np.abs(x).max() for x in st.values())) if a.sonido == "cs80" else 1
            for c, x in st.items():
                guardar(out / "stems" / f"{base}_{c}_{p['bpm']}bpm_{p['tonica'].replace('#', 's')}.wav", x * ganancia_stems)
        if shutil.which("ffmpeg"):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out / f"{base}.wav", "-b:a", "256k", out / f"{base}.mp3"], check=True)
    print(f"{p['titulo']}: {reloj(total*60/p['bpm'])}, {sum(map(len, pistas.values()))} notas en {len(pistas)} pistas -> {out}/")
    print("\n".join("  · " + x for x in avisos))


if __name__ == "__main__":
    main()
