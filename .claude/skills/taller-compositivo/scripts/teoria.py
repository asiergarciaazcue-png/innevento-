"""Nociones de teoría: escalas, acordes (cifrado o grados), deletreo y conducción de voces."""
import itertools, re

LETRAS = "CDEFGAB"
SEMI = dict(zip(LETRAS, (0, 2, 4, 5, 7, 9, 11)))
ES = dict(zip(LETRAS, ("Do", "Re", "Mi", "Fa", "Sol", "La", "Si")))
MAYOR = (0, 2, 4, 5, 7, 9, 11)
MODOS = {
    "mayor": MAYOR, "jonico": MAYOR, "dorico": (0, 2, 3, 5, 7, 9, 10), "frigio": (0, 1, 3, 5, 7, 8, 10),
    "lidio": (0, 2, 4, 6, 7, 9, 11), "mixolidio": (0, 2, 4, 5, 7, 9, 10), "menor": (0, 2, 3, 5, 7, 8, 10),
    "eolico": (0, 2, 3, 5, 7, 8, 10), "locrio": (0, 1, 3, 5, 6, 8, 10), "menor_armonica": (0, 2, 3, 5, 7, 8, 11),
    "menor_melodica": (0, 2, 3, 5, 7, 9, 11), "frigio_dominante": (0, 1, 4, 5, 7, 8, 10),
    "lidio_dominante": (0, 2, 4, 6, 7, 9, 10), "doble_armonica": (0, 1, 4, 5, 7, 8, 11),
}
# calidad -> [(semitonos, pasos de letra)]
_3, _b3, _5 = (4, 2), (3, 2), (7, 4)
R, N7, M7, N9, N11, N13 = (0, 0), (10, 6), (11, 6), (14, 8), (17, 10), (21, 12)
CALIDAD = {
    "": [R, _3, _5], "m": [R, _b3, _5], "5": [R, _5], "dim": [R, _b3, (6, 4)], "aug": [R, _3, (8, 4)],
    "sus2": [R, (2, 1), _5], "sus4": [R, (5, 3), _5], "sus2sus4": [R, (2, 1), (5, 3), _5],
    "6": [R, _3, _5, (9, 5)], "m6": [R, _b3, _5, (9, 5)], "69": [R, _3, _5, (9, 5), N9], "m69": [R, _b3, _5, (9, 5), N9],
    "7": [R, _3, _5, N7], "maj7": [R, _3, _5, M7], "m7": [R, _b3, _5, N7], "mmaj7": [R, _b3, _5, M7],
    "m7b5": [R, _b3, (6, 4), N7], "dim7": [R, _b3, (6, 4), (9, 6)], "7sus4": [R, (5, 3), _5, N7],
    "add9": [R, _3, _5, N9], "madd9": [R, _b3, _5, N9], "madd11": [R, _b3, _5, N11], "addb9": [R, _3, _5, (13, 8)],
    "9": [R, _3, _5, N7, N9], "maj9": [R, _3, _5, M7, N9], "m9": [R, _b3, _5, N7, N9], "9sus4": [R, (5, 3), _5, N7, N9],
    "m11": [R, _b3, _5, N7, N9, N11], "maj7#11": [R, _3, _5, M7, (18, 10)], "add#11": [R, _3, _5, (18, 10)],
    "7b9": [R, _3, _5, N7, (13, 8)], "7#9": [R, _3, _5, N7, (15, 8)], "7#5": [R, _3, (8, 4), N7], "7b5": [R, _3, (6, 4), N7],
    "13": [R, _3, N7, N9, N13],
}
ROM = {"I": 0, "II": 1, "III": 2, "IV": 3, "V": 4, "VI": 5, "VII": 6}


class ErrorMusical(ValueError):
    """Error en la partitura JSON, con un mensaje que se puede enseñar tal cual."""


def nota_pc(nombre):
    return (SEMI[nombre[0]] + nombre.count("#") - nombre[1:].count("b")) % 12


def deletrear(raiz, semis, pasos):
    """Nombre correcto (Fa# y no Solb) a partir de la raíz y del intervalo."""
    letra = LETRAS[(LETRAS.index(raiz[0]) + pasos) % 7]
    alt = (nota_pc(raiz) + semis - SEMI[letra] + 6) % 12 - 6
    return letra + ("#" * alt if alt > 0 else "b" * -alt)


def en_espanol(nombre):
    return ES[nombre[0]] + nombre[1:]


def grado_a_midi(grado, tonica, modo, octava):
    """Grado del modo -> MIDI. 1..7, 8 = octava, 0 = el 7 de abajo, 'b6'/'#4' alteran, 'F#4' = nota absoluta."""
    if isinstance(grado, str):
        m = re.fullmatch(r"([A-G](?:##?|bb?)?)(-?\d)", grado)
        if m:
            n = m.group(1)
            return SEMI[n[0]] + n.count("#") - n[1:].count("b") + 12 * (int(m.group(2)) + 1)
        m = re.fullmatch(r"([#b]*)(-?\d+)", grado)
        if not m:
            raise ErrorMusical(f"Nota no reconocida: {grado!r}. Usa un grado (5, 'b6'), una nota ('F#4') o 'r'.")
        alt, g = m.group(1).count("#") - m.group(1).count("b"), int(m.group(2))
    else:
        alt, g = 0, int(grado)
    esc = MODOS[modo]
    o, i = divmod(g - 1, 7)
    return SEMI[tonica[0]] + tonica.count("#") - tonica[1:].count("b") + 12 * (octava + 1 + o) + esc[i] + alt


class Acorde:
    """'F#m9', 'D/F#' (cifrado) o 'i9', 'bVI', 'iv/b3' (grados: alteraciones SIEMPRE respecto a la escala mayor)."""

    def __init__(self, texto, tonica):
        self.texto = t = texto.replace("(", "").replace(")", "").replace(" ", "")
        cuerpo, _, bajo = t.partition("/")
        m = re.fullmatch(r"([A-G](?:#|b)?)(.*)", cuerpo)
        if m:
            self.raiz, suf = m.groups()
        else:
            m = re.fullmatch(r"([#b]?)(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(.*)", cuerpo)
            if not m:
                raise ErrorMusical(f"Acorde no reconocido: {texto!r}")
            alt, num, suf = m.groups()
            g = ROM[num.upper()]
            self.raiz = deletrear(tonica, MAYOR[g] + (alt == "#") - (alt == "b"), g)
            if num.islower() and not suf.startswith(("°", "ø", "dim", "sus")):
                suf = "m" + suf
        suf = suf.replace("ø7", "m7b5").replace("ø", "m7b5").replace("°7", "dim7").replace("°", "dim").replace("+", "aug")
        suf = suf.replace("M7", "maj7").replace("Δ", "maj7").replace("min", "m")
        if suf not in CALIDAD:
            raise ErrorMusical(f"Calidad de acorde no soportada: {suf!r} en {texto!r}. Opciones: {', '.join(k or 'mayor' for k in CALIDAD)}")
        self.suf = suf
        self.interv = CALIDAD[suf]
        self.nombres = [deletrear(self.raiz, s, p) for s, p in self.interv]
        self.pcs = [nota_pc(n) for n in self.nombres]
        if not bajo:
            self.bajo = self.raiz
        elif bajo[0] in LETRAS:
            self.bajo = bajo
        else:
            mb = re.fullmatch(r"([#b]?)([1-7])", bajo)
            if not mb:
                raise ErrorMusical(f"Bajo no reconocido en {texto!r}")
            g = int(mb.group(2)) - 1  # grado de la tonalidad, respecto a la escala mayor
            self.bajo = deletrear(tonica, MAYOR[g] + (mb.group(1) == "#") - (mb.group(1) == "b"), g)
        self.simbolo = self.raiz + suf + ("/" + self.bajo if self.bajo != self.raiz else "")

    def grado(self, tonica):
        d = (nota_pc(self.raiz) - nota_pc(tonica)) % 12
        g = (LETRAS.index(self.raiz[0]) - LETRAS.index(tonica[0])) % 7
        alt = (d - MAYOR[g] + 6) % 12 - 6
        num = list(ROM)[g]
        menor = self.suf.startswith("m") and not self.suf.startswith("maj") or self.suf.startswith("dim")
        suf = self.suf[1:] if menor and self.suf.startswith("m") else self.suf.replace("dim", "°")
        return ("#" * alt if alt > 0 else "b" * -alt) + (num.lower() if menor else num) + suf


def voces(acorde, previo=None, lo=52, hi=76, n=4):
    """Disposición de n voces con el menor movimiento posible desde el acorde anterior."""
    pcs = list(dict.fromkeys(acorde.pcs))
    if len(pcs) > n:  # se sacrifica la 5ª justa y después la raíz (ya la lleva el bajo)
        for sobra in ((acorde.pcs[0] + 7) % 12, acorde.pcs[0]):
            if len(pcs) > n and sobra in pcs:
                pcs.remove(sobra)
        pcs = pcs[:n]
    dobles = [pcs] if len(pcs) == n else [pcs + list(c) for c in itertools.combinations_with_replacement(
        [p for p in pcs if len(pcs) < 3 or p != (acorde.pcs[1])] , n - len(pcs))]
    mejor, coste_mejor = None, 1e9
    centro = (lo + hi) / 2
    for cand in dobles:
        for alt in itertools.product(*[[m for m in range(lo, hi + 1) if m % 12 == p] for p in cand]):
            v = sorted(alt)
            if len(set(v)) < n:
                continue
            c = abs(sum(v) / n - centro) * .5 + sum(2 for a, b in zip(v, v[1:]) if b - a < 2) + sum(1 for a, b in zip(v, v[1:]) if b - a > 9)
            c += 1.5 if v[1] - v[0] < 3 and v[0] < 57 else 0
            if previo:
                c += sum(abs(a - b) for a, b in zip(v, previo))
                for i, j in itertools.combinations(range(n), 2):  # 5as y 8as paralelas: penalizadas, no prohibidas
                    if (previo[j] - previo[i]) % 12 == (v[j] - v[i]) % 12 in (0, 7) and v[i] != previo[i]:
                        c += 1.5
            if c < coste_mejor:
                mejor, coste_mejor = v, c
    if mejor is None:
        raise ErrorMusical(f"No encuentro disposición para {acorde.simbolo}")
    return mejor
