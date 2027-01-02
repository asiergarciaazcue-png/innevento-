"""Lamento de Dido, pieza completa. Empieza como «Memoria dañada» y se convierte en Purcell.
De Purcell (1689, dominio público): bajo, canto y final de orquesta. Propio: la introducción, los acordes de relleno, el arreglo y el sonido.
Uso: python3 pieza.py capas capas.pkl   y   python3 pieza.py mezcla capas.pkl salida.wav"""
import sys, os; ARG = [sys.argv[1]]+[os.path.abspath(x) for x in sys.argv[2:]] if len(sys.argv) > 1 else ['']; sys.argv = sys.argv[:1]
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, AQUI+'/../memoria_danada']
from fragmento3 import *
import fragmento as FR, fragmento2 as F2, fragmento3 as F3
from piezas3 import _w
# ---- tiempo: introducción libre y después blancas de Purcell (h) con un mapa de tempo
U, US, PED = 1.38, 2.75, 11.; I0 = .6; I1 = I0+PED; G0 = I1+13*US                # G0: el bajo coge su tempo
B = lambda b: 1+3*(b-1) if b < 14 else 1+3*(b-11)                                # compás de la partitura -> blanca (se omite la repetición, 14-23)
FIN = B(55)+3; paso = .25; hh = np.arange(0, FIN+12, paso); r_ = np.ones(len(hh))
for a, b, k in ((B(43), B(44), 1.08), (B(44), B(45), 1.22), (B(53), B(54), 1.1), (B(54), B(55), 1.35), (B(55), FIN+12, 1.4)): r_[(hh >= a) & (hh < b)] = k
TT = G0+np.concatenate([[0], np.cumsum(r_*U*paso)]); hh = np.append(hh, FIN+12); T_ = lambda h: float(np.interp(h, hh, TT)); dur = lambda h, d: T_(h+d)-T_(h)
DUR = int(T_(FIN))+9; N = DUR*SR; F2.N = F3.N = N; tt = np.arange(N)/SR; Z = lambda: np.zeros((2, N)); NO = dict(C=72, D=74, Eb=75, F=77, G=67, A=69, Bb=70, Fs=66, g=79, E=76, B=71, Cs=73, fs=78)
def linea(h, s):
    o = []
    for x in s.split(): n, d = x.split(':'); o.append((h, float(d), NO.get(n))); h += float(d)
    return o
RM, AH, FG = 'D:.5 D:.75 D:.25 D:1', 'C:1 Bb:1 C:.5 A:.5 Bb:.75 C:.25 C:1.5 D:.5 D:2', 'D:.5 g:.75 g:.25 g:1.5 C:.5 D:.25 Eb:.25 F:1 Eb:.5 D:1 C:.5 Bb:.5 Bb:1 A:.5 G:.5'
CANTO = [('s', linea(B(5), 'G:1 A:1 Bb:2 A:1 B:1 C:.75 Bb:.25 A:.75 G:.25 Fs:.75 G:.25 Fs:2')), ('s', linea(B(8)+2, 'D:.75 Eb:.25 D:.75 C:.25 Bb:1.75 A:.25 Bb:2')), ('s', linea(B(10)+2, 'Eb:1.5 A:.5 A:1 D:1.25 G:.25 G:.5 A:1 G:.75 Fs:.25 A:2')),
         ('r', linea(B(24)+2.5, RM)), ('r', linea(B(26)+2.5, RM)), ('r', linea(B(28)+2, 'D:1 '+AH)), ('r', linea(B(31)+2.5, FG+' G:2')),
         ('t', linea(B(35)+2.5, RM)), ('t', linea(B(37)+2.5, RM)), ('t', linea(B(38)+2.5, 'D:.5 '+AH)), ('f', linea(B(41)+2.5, FG+' G:3'))]
L1 = linea(B(46)+2, 'D:2 Cs:1 C:2 B:1 g:2 fs:1 F:2 E:1 Eb:2 D:2 D:1 Cs:1 C:2 B:1 Bb:1 A:1 A:1.5 G:.5 G:3')     # la orquesta cae de semitono en semitono
L2 = linea(B(45)+2, 'Bb:2 A:1 A:2 G:1.5 A:.5 Fs:2 Bb:2 A:1 D:2.5 D:.5 C:.75 Bb:.25 A:2 A:1 Bb:1.5 A:.5 G:1 A:2 G:1 G:1 Fs:1.5 Fs:.5 G:3')
L3 = [(h, d, m-12 if m > 66 else m) for h, d, m in linea(B(48), 'Fs:2 D:2 C:1 A:1 Bb:2 C:1 D:2 C:1 G:2 G:1 Fs:2 D:1 Eb:1 D:1.5 D:.5 D:3')]
ACO = [(h, s) for h, s in FR.ACO if h < 39]+[(39, FR.Gm), (40, FR.Cm), (41, FR.D)]
def bloque(b, s):
    for x in s.split('|'): n, h = x.split('@'); ACO.append((B(b)+float(h), n.strip()))
bloque(25, 'G Bb D@0|D Gb C@3|A C Eb@4|D F A@5|E G Bb@6|C Eb G@8|D Gb A C@9|G Bb D@11'); COD = 'C Eb A@0|G Bb D@1|D Gb A C@2|G Bb D@3|A C Eb Gb@4|C Eb A@5|D Gb A@6|D F A@8|E G Bb D@9|E G Bb C@10|C Eb G@11|D A C@12|Bb D F@13|G Bb D@14|C Eb G@15|G Bb D@16|D Gb A C@17|G Bb D@18'
bloque(29, COD); bloque(36, 'D Gb C@0|D Gb A C@1|D F A@2|E G Bb@3|E G C@4|C Eb G@5|D Gb A C@6|G Bb D@8'); bloque(39, COD); ACO.append((B(45)+2, ''))
def enlazar(aco, ant=(55, 62, 67, 70), lo=54, hi=73):
    o = []
    for (h, s), (h2, _) in zip(aco, aco[1:]):
        p = FR.pc(s); c = [m for m in range(lo, hi) if m % 12 in p]
        ant = min((x for x in FR.combinations(c, 4) if {m % 12 for m in x} >= p and min(np.diff(x)) >= 2), key=lambda x: sum(abs(a-b) for a, b in zip(x, ant))+.2*abs(sum(x)/4-63)); o.append((h, h2-h, ant))
    return o
BAJO = []; h = 0
while h < B(55):
    for m, d in (FR.BAJO if h < 15 else FR.BAJO[:8]+[(50, 1), (38, 1), (43, 2)]):
        if h < B(55): BAJO.append((h, d, m))
        h += d
BAJO = [x for x in BAJO if x[0] < B(55)]+[(B(55), 3, 43)]
# ---- introducción propia: el mismo bajo a mitad de velocidad, acordes más abiertos y melodía nuestra
LENTO = [(0, 1, 55, (58, 62, 67, 69)), (1, 2, 54, (57, 62, 66, 72)), (3, 1, 53, (57, 60, 62, 69)), (4, 2, 52, (55, 60, 64, 71)), (6, 1, 51, (55, 58, 62, 70)), (7, 2, 50, (55, 58, 62, 69)), (9, 1, 46, (57, 58, 62, 65)), (10, 1, 48, (55, 58, 62, 63)), (11, 1, 50, (55, 57, 62, 67)), (12, 1, 50, (54, 57, 62, 69))]
MIA = [(-2.2, [(62, .5), (69, 1.3)]), (1.15, [(74, 1.1), (72, .5)]), (4.1, [(67, .4), (72, 1.2)]), (6.1, [(74, .6), (70, 1.8)]), (9.15, [(69, .6), (67, 1.)]), (11.1, [(69, .5), (67, .35), (66, 1.)])]
SEC = [0, G0, T_(B(5)), T_(B(24)+2.4), T_(B(35)+2.4), T_(B(41)+2.4), T_(B(45)+1.8), T_(B(50)), DUR]; NOM = 'Intro Bajo Lamento Recuerda Recuerda2 Cumbre Orquesta Final'.split()
def capas(sal):
    J, G_ = [], []; I2 = np.interp(np.arange(N//2)/SB, SEC, [.3, .35, .45, .5, .7, 1., .6, .55, .2]); n_ = [0]
    def sem(): n_[0] += 1; return n_[0]
    met = lambda c, t, ns, v, a, at, cola, cae=0, pan=0.: J.append((metal, (c, t, ns, v, a, sem(), at, cola, cae, pan)))
    for h, ns in MIA: met('tema', I1+h*US, [(m, d*US) for m, d in ns], .8, 1., .7, 3., 2 if h > 11 else 0)
    for k, ln in CANTO:
        v = dict(s=.95, r=1., t=1.15, f=1.45)[k]; ns = [(m, dur(h, d)) for h, d, m in ln]; t = T_(ln[0][0]); c = 2.5 if k == 'f' else .8
        met('tema', t+.02, ns, v, 1., .26, c)
        if k != 's' or ln[0][0] > B(8): met('tema', t+.045, [(m-12, d) for m, d in ns], v*.85, .6, .32, c)
    for ln, v, oc in ((L1, 1., 0), (L1, .9, -12), (L2, .8, 0), (L3, .7, 0)):
        for a in range(0, len(ln), 6): met('orquesta', T_(ln[a][0]), [(m+oc, dur(h, d)) for h, d, m in ln[a:a+6]], v, 1. if oc == 0 else .55, .5, 1.1 if a+6 < len(ln) else 5., 0, {id(L1): 0., id(L2): .4}.get(id(ln), -.4))
    met('bajo', I0, [(55, PED)], .5, .7, 3., 1.5); met('bajo', I1, [(m, d*US) for _, d, m, _ in LENTO], .6, 1., 1., 1.5); met('bajo', I1, [(m-12, d*US) for _, d, m, _ in LENTO], .6, .6, 1., 1.5)
    for a in range(0, len(BAJO), 10):
        s = BAJO[a:a+10]; v = .7 if s[0][0] < B(36) else .95
        for o_, g in ((0, 1.), (-12, .5)): met('bajo', T_(s[0][0]), [(m+(o_ if m > 40 else 0), dur(h, d)) for h, d, m in s], v, g, .35, 1.2)
    for j, m in enumerate((55, 62, 67, 69)): met('colchon', I0, [(m, PED)], .5, .5, 2.2, 3., 0, (-.5, .5, -.3, .3)[j])
    for h, d, _, vs in LENTO:
        for j, m in enumerate(vs+(vs[3]+12,)): met('colchon', I1+h*US, [(m, d*US)], .62, .5 if j < 4 else .25, 1.3, 2.2, 0, (-.5, .5, -.3, .3, 0)[j])
    V = enlazar(ACO)
    for h, d, vs in V:
        v = .42 if h < 13 else .55 if h < B(24) else .6 if h < B(35)+2 else .8 if h < B(41)+2 else 1.05; L = dur(h, d)
        for j, m in enumerate(vs): met('colchon', T_(h)-.08, [(m, L)], v, .5, min(.9, L*.45), 1.1, 0, (-.5, .5, -.3, .3)[j])
        if h >= B(36):
            for s, m in ((2, vs[1]+12), (3, vs[3])): G_.append((T_(h)-.45, (m,), L+1., sem(), s))
    for h, d, m in BAJO:
        if B(36) <= h: G_ += [(T_(h)-.45, (m-12 if m > 51 else m, m), dur(h, d)+1.+(4 if h == B(55) else 0), sem(), s) for s in (0, 1)]
    lin = [[(I0, PED, (55, 62, 67, 74)[k])]+[(I1+h*US, d*US, vs[k]+(12 if k == 1 else 0)) for h, d, _, vs in LENTO]+[(T_(h), dur(h, d), vs[k]+(12 if k == 1 else 0)) for h, d, vs in V] for k in range(4)]
    for k, ln in enumerate((L1, L2, L3)): lin[k] += [(T_(h), dur(h, d), m) for h, d, m in ln]
    lin[3] += [(T_(h), dur(h, d), m-12) for h, d, m in L1]
    for k in range(4):
        for ch in (-1, 1): J.append((voces, ('coro', lin[k], I2, N//2, 10*k+ch+3, ch, .05, .28)))
    J.append((voces, ('flux', [(I0+2.5, 6, 74), (I1+3*US, 5, 69), (I1+8*US, 7, 77), (T_(4), 6, 79), (T_(B(7)), 5, 74), (T_(B(25)+2), 4, 74), (T_(B(27)+2), 4, 74), (T_(B(30)), 5, 69), (T_(B(36)+2), 4, 86), (T_(B(38)+2), 4, 86), (T_(B(42)), 9, 79), (T_(B(50)), 8, 74), (T_(B(55)), 6, 67)], I2, N//2, 91, 1, .8, .7)))
    src = {}; gu = Z(); gr = Z()
    with Pool(4) as P:
        a_ = P.imap_unordered(_w, sorted(J, key=lambda j: j[0] is not voces), 2); b_ = P.imap_unordered(F3._g, G_, 2)
        for c, t0, x in a_: F2.pon(src.setdefault(c, Z()), t0, x)
        for t0, s, y in b_: p = (.95, .05, .7, .3)[s]; F2.pon(gu, t0, np.stack([y*p, y*(1-p)]))
    for t, L, m in [(I1+h*US, d*US, m) for h, d, m, _ in LENTO]+[(T_(h), dur(h, d), m) for h, d, m in BAJO]:
        u = np.arange(int((L+.5)*SR))/SR; f = hz(m-12 if m > 40 else m); e = np.clip(u/.25, 0, 1)*np.clip((L+.5-u)/.5, 0, 1); F2.pon(gr, t, np.stack([(np.sin(TAU*f*u)+.5*np.sin(TAU*(f+.45)*u)+.3*np.sin(TAU*2*f*u))*e]*2))
    src.update(guitarras=gu, grave=gr); pickle.dump({k: v.astype(np.float32) for k, v in src.items()}, open(sal, 'wb')); print(list(src), len(J), len(G_), 'duración', DUR)
X = None   #           Intro Bajo  Lam   Rec  Rec2  Cumb  Orq   Final sala corte cinta
T = dict(tema=((-17.5, X, -14.5, -14, -13, -10.5, X, X), .75, 130, .3), orquesta=((X, X, X, X, X, X, -13.5, -13), .9, 130, .35), bajo=((-21, -17, -20, -20, -19, -17.5, -19.5, -18), .4, 60, .3),
         colchon=((-18, -22, -22, -22, -20, -17, X, X), .7, 110, .5), coro=((-23, -25, -24, -22.5, -20, -17, -17.5, -17), .9, 180, .4), flux=((-26, -29, -30, -28, -26, -24, X, -28), 1.2, 260, .2),
         grave=((-20, -18.5, -17, -16.5, -14, -11, -14.5, -13.5), 0, 33, 0), guitarras=((X, X, X, X, -23, -14, -25, -21), .35, 110, .35))
def capa(a):
    k, (nv, sal, hp, d) = a; x = F2.fil(SRC[k].astype(float), hp, 'high'); x = F2.cinta(x, d) if d else x; ns = len(nv); b = [int(s*SR) for s in SEC[:-1]]+[int(T_(B(55)+2)*SR)]
    irs = [B_.sala(int(9*SR), s, .05, 77, [([90, 350], .7), ([350, 1400], 1.), ([1400, 3800], .75), ([3800, 9000], .35)]) for s in (7., 4.4)]     # sala enorme en la introducción y al final; más corta cuando la armonía corre
    m = np.interp(tt, [0, G0-2, G0+2, T_(B(54)), T_(B(55))], [1, 1, 0, 0, 1]); conv = lambda y: sum(np.array([S.fftconvolve(y[c]*w, ir[c])[:N] for c in (0, 1)]) for w, ir in ((m, irs[0]), (1-m, irs[1])))
    w = x+conv(x)*sal if sal else x; g = [X if nv[v] is None else nv[v]-10*np.log10((w[:, b[v]:b[v+1]]**2).mean()+1e-15) for v in range(ns)]
    ok = [i for i in range(ns) if g[i] is not None]; g = np.interp(range(ns), ok, [g[i] for i in ok]); xs, ys = [0], [g[0]]
    for v in range(1, ns): xs += [SEC[v]-(1.2 if g[v] > g[v-1] else .2), SEC[v]+.4]; ys += [g[v-1], g[v]]
    y = x*10**(np.interp(tt, xs+[DUR], ys+[ys[-1]])/20); y = y+conv(y)*sal if sal else y
    return k, [10*np.log10((y[:, b[v]:b[v+1]]**2).mean()+1e-12) for v in range(ns)], y.astype(np.float32)
B_ = sys.modules['base']
def mezcla(ent, sal):
    global SRC
    SRC = pickle.load(open(ent, 'rb')); mx = Z(); print(' '*10, ' '.join(f'{n[:7]:>7}' for n in NOM)); print('segundos  ', ' '.join(f'{s:7.1f}' for s in SEC))
    with Pool(4) as P:
        for k, e, y in P.imap(capa, T.items(), 1): mx += y; print(f'{k:10}', ' '.join(f'{v:7.1f}' for v in e))
    mx = F2.fil(mx, 30, 'high')*10**(np.interp(tt, [0, 8, SEC[1], SEC[2], SEC[4], SEC[5], SEC[6], SEC[7], DUR], [3.5, .5, .5, 0, 0, 0, 0, 0, 2])/20)*np.interp(tt, [0, 1, T_(B(55)+2.5), DUR], [0, 1, 1, 0])**1.3
    ref = np.percentile(abs(mx), 99.9); mx = np.tanh(mx/ref*.9); assert np.isfinite(mx).all(); mx *= .5/abs(mx).max(); wavfile.write(sal, SR, (mx.T*(2**31-1)).astype(np.int32))
if __name__ == '__main__':
    if ARG[0] == 'capas': capas(ARG[1]); sys.exit()
    mezcla(ARG[1], ARG[2])
