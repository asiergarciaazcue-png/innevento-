"""Lamento de Dido (Henry Purcell, 1659-1695; dominio público), fragmento de un minuto con el sonido de «Memoria dañada».
Bajo y melodía: los de Purcell. Acordes intermedios, arreglo y sonido: propios.   Uso: python3 fragmento.py salida.wav"""
import sys, os; SALIDA = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else 'mezcla.wav'; sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))+'/../memoria_danada')
from itertools import combinations
from fragmento3 import *
import fragmento2 as F2, fragmento3 as F3
from piezas3 import _w
U = 1.38; E0 = .8; FIN = 39                                         # U: segundos por blanca; compás de 3/2
DUR = 61; N = DUR*SR; F2.N = F3.N = N; tt = np.arange(N)/SR; Z = lambda: np.zeros((2, N)); T_ = lambda h: E0+h*U
# bajo obstinado de cinco compases (nota, blancas); entra en la tercera blanca
BAJO = [(55, 1), (54, 2), (53, 1), (52, 2), (51, 1), (50, 2), (46, 1), (48, 1), (50, 2), (43, 2)]
# When I am laid, am laid in earth | may my wrongs create | no trouble, no trouble in thy breast
MEL = [(13, [(67, 1), (69, 1), (70, 2), (69, 1), (71, 1), (72, .75), (70, .25), (69, .75), (67, .25), (66, .75), (67, .25), (66, 2)]),
       (24, [(74, .75), (75, .25), (74, .75), (72, .25), (70, 1.75), (69, .25), (70, 2)]),
       (30, [(75, 1.5), (69, .5), (69, 1), (74, 1.25), (67, .25), (67, .5), (69, 1), (67, .75), (66, .25), (69, 2)])]
assert [h+sum(d for _, d in n) for h, n in MEL] == [24, 30, 39]
pc = lambda s: {'C Db D Eb E F Gb G Ab A Bb B'.split().index(x) for x in s.split()}
Gm, D, D7, Cm = 'G Bb D', 'D Gb A', 'D Gb A C', 'C Eb G'
ACO = [(0, Gm), (1, D), (3, 'D F A'), (4, 'C E G'), (6, Cm), (7, 'D G A'), (8, D), (9, Gm), (10, Cm), (11, Gm), (12, D), (13, Gm),
       (16, 'D Gb C'), (17, D7), (18, 'G B D F'), (19, 'C E G'), (20, 'A C E'), (21, 'A C Eb'), (22, D), (24, Gm), (25, Cm), (26, Gm), (27.5, D), (28, Gm),
       (30, 'Eb G Bb'), (31, 'A C Eb'), (32, D7), (33, 'D F A'), (34, 'C E G'), (35, 'A C E'), (36, Cm), (37, 'D Gb A')]
def enlazar():                                                      # cada voz se mueve lo mínimo
    ant = (55, 62, 67, 70); o = []
    for i, (h, s) in enumerate(ACO):
        p = pc(s); c = [m for m in range(54, 73) if m % 12 in p]
        ant = min((x for x in combinations(c, 4) if {m % 12 for m in x} >= p and min(np.diff(x)) >= 2), key=lambda x: sum(abs(a-b) for a, b in zip(x, ant)) + .2*abs(sum(x)/4-63)); o.append((h, (ACO+[(FIN, '')])[i+1][0]-h, ant))
    return o
LIN = []; h = 0
while h < FIN:
    for m, d in BAJO:
        if h < FIN: LIN.append((h, d if h+d < FIN else FIN-h, m))
        h += d
X = None; LIM = [0, 13, 30, 39.01]                                  # bajo solo, primera frase, segunda frase
if __name__ == '__main__':
    V = enlazar(); I2 = np.interp(np.arange(N//2)/SB, [0, T_(13), T_(30), T_(36)], [.3, .45, .7, .95]); J = []; G_ = []
    for k, (h, ns) in enumerate(MEL):
        s = [(m, d*U) for m, d in ns]; vel = (.9, 1., 1.3)[k]; J.append((metal, ('tema', T_(h)+.02, s, vel, 1., 40+k, .3, 3. if k == 2 else .8, 0, 0.)))
        if k: J.append((metal, ('tema', T_(h)+.045, [(m-12, d) for m, d in s], vel*.85, .55, 60+k, .35, 3. if k == 2 else .8, 0, 0.)))
    for a in range(0, len(LIN), 10):
        s = LIN[a:a+10]
        for o_, g in ((0, 1.), (-12, .6)): J.append((metal, ('bajo', T_(s[0][0]), [(m+o_, d*U) for _, d, m in s], (.62, .7, .95)[a//10], g, 90+a+o_, .35, 2.5, 0, 0.)))
    for i, (h, d, vs) in enumerate(V):
        vel = .42 if h < 13 else .55 if h < 30 else .9
        for j, m in enumerate(vs): J.append((metal, ('colchon', T_(h)-.08, [(m, d*U)], vel, .5, 500+i*5+j, min(.9, d*U*.45), 1.1, 7 if h == 37 else 0, (-.5, .5, -.3, .3)[j])))
        if h >= 28:
            for s, m in ((2, vs[1]+12), (3, vs[3])): G_.append((T_(h)-.45, (m,), d*U+1.0, 700+i*4+s, s))
    for h, d, m in LIN:
        if h >= 28:
            for s in (0, 1): G_.append((T_(h)-.45, (m-12 if m > 51 else m, m), d*U+1.0, 900+int(h)*4+s, s))
    for k in range(4):
        for ch in (-1, 1): J.append((voces, ('coro', [(T_(h), d*U, vs[k]+(12 if k == 1 else 0)) for h, d, vs in V], I2, N//2, 10*k+ch+3, ch, .05, .3)))
    J.append((voces, ('flux', [(T_(3), 6, 69), (T_(17), 5, 74), (T_(25), 6, 79), (T_(33), 9, 81)], I2, N//2, 91, 1, .8, .7)))
    src = {}; gu = Z(); gr = Z()
    with Pool(4) as P:
        a_ = P.imap_unordered(_w, sorted(J, key=lambda j: j[0] is not voces), 1); b_ = P.imap_unordered(F3._g, G_, 1)
        for c, t0, x in a_: F2.pon(src.setdefault(c, Z()), t0, x)
        for t0, s, y in b_: p = (.95, .05, .7, .3)[s]; F2.pon(gu, t0, np.stack([y*p, y*(1-p)]))
    for h, d, m in LIN:
        u = np.arange(int((d*U+.5)*SR))/SR; f = hz(m-12); e = np.clip(u/.25, 0, 1)*np.clip((d*U+.5-u)/.5, 0, 1); F2.pon(gr, T_(h), np.stack([(np.sin(TAU*f*u)+.5*np.sin(TAU*(f+.45)*u)+.3*np.sin(TAU*2*f*u))*e]*2))
    src.update(guitarras=gu, grave=gr); ir = B.sala(int(7*SR), 4.6, .05, 77, [([90, 350], .7), ([350, 1400], 1.), ([1400, 3800], .75), ([3800, 9000], .35)]); conv = lambda x: np.array([S.fftconvolve(x[c], ir[c])[:N] for c in (0, 1)])
    T = dict(tema=((X, -13, -10.5), .75, 130, .3), bajo=((-17, -19, -17), .4, 60, .3), colchon=((-22, -21.5, -17.5), .65, 120, .5), coro=((-26, -24, -18.5), .9, 190, .4), flux=((-29, -29, -25), 1.2, 260, .2),
             grave=((-20.5, -18.5, -14.5), 0, 34, 0), guitarras=((X, X, -16), .35, 110, .35))
    mx = Z(); b = [int(T_(x)*SR) for x in LIM]
    for k, (nv, sal, hp, d) in T.items():
        x = F2.fil(src[k], hp, 'high'); x = F2.cinta(x, d) if d else x; w = x+(conv(x)*sal if sal else 0)
        g = [X if nv[v] is X else nv[v]-10*np.log10((w[:, b[v]:b[v+1]]**2).mean()+1e-15) for v in range(3)]; g[1] = g[2] if g[1] is X else g[1]; g[0] = g[1] if g[0] is X else g[0]
        y = x*10**(np.interp(tt, [0, T_(13)-1, T_(13)+.5, T_(28), T_(31), DUR], [g[0], g[0], g[1], g[1], g[2], g[2]])/20); y = y+(conv(y)*sal if sal else 0); mx += y
        print(f'{k:10}', ' '.join(f'{10*np.log10((y[:, b[v]:b[v+1]]**2).mean()+1e-12):6.1f}' for v in range(3)))
    mx = F2.fil(mx, 30, 'high')*10**(np.interp(tt, [0, T_(12), T_(28), T_(32)], [1, 1, .5, 0])/20)*np.interp(tt, [0, .5, T_(FIN)+2, DUR], [0, 1, 1, 0])**1.3
    ref = np.percentile(abs(mx), 99.9); mx = np.tanh(mx/ref*.9); assert np.isfinite(mx).all(); mx *= .5/abs(mx).max(); wavfile.write(SALIDA, SR, (mx.T*(2**31-1)).astype(np.int32))
    n = 'C C# D Eb E F F# G Ab A Bb B'.split(); print(' | '.join(f'{h}:'+' '.join(n[m % 12] for m in vs) for h, _, vs in V))
