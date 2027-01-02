"""Memoria dañada, pieza completa (3:30). Sin percusión. El arranque va limpio: sin bucle ni destellos hasta 0:17.
Uso: python3 pieza.py capas capas.pkl   (sonidos, lento)   y   python3 pieza.py mezcla capas.pkl salida.wav"""
import sys; ARG = [sys.argv[1]]+[__import__('os').path.abspath(x) for x in sys.argv[2:]]; sys.argv = sys.argv[:1]
from fragmento3 import *
import fragmento2 as F2, fragmento3 as F3
from piezas3 import _w, piano
DUR = 210; N = DUR*SR; F2.N = F3.N = N; tt = np.arange(N)/SR; Z = lambda: np.zeros((2, N)); E0 = 1.; VU = 16.; NS = 12
V = [(4, a) for a in AC]                                            # la vuelta: La menor, Fa, Do, Mi menor
P1 = [(4, (50, (57, 62, 64, 69, 72), (38, 45, 50))), (4, (48, (57, 60, 64, 69, 76), (45, 52, 57))), (4, (46, (58, 62, 65, 69, 74), (46, 53, 58))), (4, (40, (57, 59, 64, 69, 71), (40, 47, 52)))]
P2 = P1[:3]+[(2, P1[3][1]), (2, (40, (56, 59, 64, 68, 71), (40, 47, 52)))]
SEC = [V, V, V, V, V, V, P1, P2, V, V, V, V]
NOM = 'Niebla,Alguien,Tema,Tema 2,Tema 3,Muro lejano,Hundirse,Subir,Derrumbe,Derrumbe 2,Lo que queda,Roto'.split(',')
A, A8 = TEMA[1], TEMA[2]
A[3] = (12.4, [(67, .7), (64, .4), (59, 2.5)])
A2 = [(.4, [(64, .9), (72, 2.7)]), (4.4, [(69, .8), (72, 2.6)]), (8.4, [(74, 1.2), (72, .6), (67, 1.8)]), (12.4, [(71, 1.6), (69, .5), (67, 1.6)])]
B1 = [(1, [(69, 1), (65, 2)]), (5, [(64, 1), (60, 2)]), (9, [(65, 1), (62, 2)]), (13, [(59, 2.6)])]
B2 = [(.5, [(69, 1), (74, 2.3)]), (4.5, [(72, 1), (76, 2.3)]), (8.5, [(74, 1), (77, 2.3)]), (12.2, [(76, 1.7), (80, 2.)])]
A9 = [(.1, [(81, 2.5), (79, .5), (76, 1.)]), (4.2, [(77, .8), (81, 2.9)]), (8.2, [(79, 2.2), (76, .6), (74, 1.)]), (12.2, [(71, 1.), (74, .6), (71, 2.2)])]
TE = {1: TEMA[0], 2: A, 3: A2, 4: A, 5: A2, 6: B1, 7: B2, 8: A8, 9: A9}; VEL = (0, .7, .85, .9, .95, 1.05, .7, 1.05, 1.3, 1.4)
COL = (.42, .42, .5, .5, .62, .75, .5, .75, 1., 1.)
def sitios():
    for v, s in enumerate(SEC):
        t = E0+v*VU
        for c, (d, a) in enumerate(s): yield v, c, t, d, a; t += d
def capas(sal):
    J = []; I2 = np.interp(np.arange(N//2)/SB, E0+VU*np.array([0, 2, 5, 6, 6.5, 8, 10, 10.2, 12]), [.3, .4, .7, .7, .4, .95, 1, .3, .2]); CO = {}; GU = {}
    for v, te in TE.items():
        for t, ns in te:
            J.append((metal, ('tema', E0+v*VU+t, ns, VEL[v], 1., int(v*50+t), .55, 3., 2 if t > 12 and v not in (7,) else 0, 0.)))
            if v in (4, 5, 7, 8, 9): J.append((metal, ('tema', E0+v*VU+t+.025, [(m-12, d) for m, d in ns], VEL[v]*.85, .6, int(v*70+t), .7, 3., 0, 0.)))
    lin = [[] for _ in range(5)]
    for v, c, t, d, a in sitios():
        for k in range(5):
            if v < 10: lin[k].append((t, d, a[1][k]))
        if v < 10: CO.setdefault((a, d, COL[v], v % 2, 7 if v == 9 and c == 3 else 0), []).append(t)
        if v in (3, 4, 5, 7, 8, 9): GU.setdefault((a, d, v % 2), []).append((t, v))
    UN = []                                                        # cada acorde se calcula una vez y se coloca donde haga falta
    for i, (k, ts) in enumerate(CO.items()):
        a, d, vel, _, cae = k; b = a[0]
        for j, m in enumerate((b,)+a[1]+(a[1][4]+12,)): UN.append((metal, (('colchon', i), 0., [(m, d-.1)], vel, .5 if j < 6 else .22, 500+i*9+j, min(1.5, d*.5), 2.2, cae, (.2, -.5, .5, -.3, .3, 0, 0)[j])))
    G_ = [(i*1000., g[0][2][:3] if s < 2 else tuple(m+12 for m in g[0][2][1:3]), g[1]+1.3, i*10+s, s) for i, g in enumerate(GU) for s in range(4)]
    for k in range(5):
        for ch in (-1, 1): J.append((voces, ('coro', lin[k], I2, N//2, 10*k+ch+3, ch, .04, .3)))
    J.append((voces, ('flux', [(E0+t, d, m) for t, d, m in ((5, 6, 71), (30, 5, 69), (58, 7, 76), (76, 6, 79), (98, 9, 77), (107, 5, 76), (137, 9, 83), (153, 7, 81), (172, 8, 71), (186, 8, 67))], I2, N//2, 91, 1, .8, .7)))
    src = {}; gu = Z()
    with Pool(4) as P:
        a_ = P.imap_unordered(_w, sorted(J, key=lambda j: j[0] is not voces)+UN, 1); b_ = P.imap_unordered(F3._g, G_, 1)
        co = list(CO.values()); gg = list(GU.values())
        for c, t0, x in a_:
            if isinstance(c, tuple):
                for t in co[c[1]]: F2.pon(src.setdefault('colchon', Z()), t, x)
            else: F2.pon(src.setdefault(c, Z()), t0, x)
        for t0, s, y in b_:
            p = (.95, .05, .7, .3)[s]; st_ = np.stack([y*p, y*(1-p)])
            for t, v in gg[int(round(t0/1000))]:
                if v >= 5 or s < 2: F2.pon(gu, t, st_)
    bu, gr, pn = Z(), Z(), Z()
    for k in range(int(NS*VU*2)):
        t = k*.5; v = int(t//VU)
        if v == 0 or v == 10 and t < 10*VU+2.5 or v == 11 and (k % 7 in (1, 4, 6) or t > 11*VU+14): continue
        u = t % VU; q = 0
        for d, a in SEC[v]:
            if u < q+d: break
            q += d
        F2.pon(bu, E0+t+az.normal(0, .006), pua(a[1][(0, 2, 1, 3, 2, 4, 3)[k % 7]], .9 if k % 7 == 0 else .6))
    for v, c, t, d, a in sitios():
        if v > 9: continue
        b = a[0]; f = hz(b-12 if b > 47 else b); u = np.arange(int((d+.8)*SR))/SR; e = np.clip(u/.6, 0, 1)*np.clip((d+.8-u)/.8, 0, 1)
        F2.pon(gr, t, np.stack([(np.sin(TAU*f*u)+.7*np.sin(TAU*(f+.5)*u)+.4*np.sin(TAU*2*f*u)+(.9*np.sin(TAU*f/2*u) if v > 1 else 0))*e]*2))
    for v, t, ns in ((10, 4.5, ((64, .9), (71, 3))), (10, 8.6, ((69, .6), (67, .6), (64, 3))), (10, 12.6, ((62, 1), (59, 4))), (11, 4.4, ((64, 1.1), (71, 4))), (11, 10, ((62, .8), (64, 2.5))), (11, 14.5, ((64, 6),))):
        for m, d in ns: F2.pon(pn, E0+v*VU+t, piano(m, .8, int(t*10), 7)); t += d
    for v, t, ns in ((10, 4, (45, 57)), (10, 8, (53, 60)), (10, 12, (52, 59)), (11, 4, (45, 60)), (11, 10, (52, 59)), (11, 14.5, (45, 52))):
        for m in ns: F2.pon(pn, E0+v*VU+t, piano(m, .45, m, 8))
    z = src['colchon'][:, int(E0*SR):]; i0 = int(E0*SR); src['sombra'] = np.pad(np.stack([np.interp(np.arange(N-i0)/4, np.arange(z.shape[1]), z[c]) for c in (0, 1)]), ((0, 0), (i0, 0)))
    src.update(bucle=bu, grave=gr, guitarras=gu, recuerdo=pn); pickle.dump({k: v.astype(np.float32) for k, v in src.items()}, open(sal, 'wb')); print('capas', list(src))
X = None     # nivel por sección (dB)        Niebla Alg  Tema Tem2 Tem3 Muro Hund Subir Derr Der2 Queda Roto   sala corte cinta
T = dict(tema=((X, -18.5, -16.5, -16, -15.5, -14.5, -18, -13.5, -11.5, -11, X, X), 1.2, 130, .3),
         colchon=((-21, -21, -20, -20, -18.5, -17, -21, -17, -14.5, -14, X, X), .9, 110, .5),
         coro=((-25, -26, -26, -24, -23.5, -21.5, -21, -19.5, -18.5, -17.5, X, X), 1., 190, .4),
         flux=((-28, -28, X, -27, -27, X, -25, X, -24, -23.5, -28, -30), 1.2, 260, .2),
         bucle=((X, -24.5, -26, -26, -27, -28, -27, -29, -29, -29, -22, -23.5), .6, 230, 1.1),
         grave=((-26, -24, -20, -19, -17.5, -15.5, -20, -15.5, -13, -12.5, X, X), 0, 32, 0),
         sombra=((-32, -30, -29, -29, -29, -29, -27, -28, -29, -29, -30, -31), 1.2, 70, .6),
         guitarras=((X, X, X, -29, -24, -19, X, -20, -15, -14, X, X), .38, 120, .35),
         destellos=((X, X, -39, X, X, -39, X, X, -35, X, X, X), 1.2, 900, 0),
         recuerdo=((X,)*10+(-20, -21.5), 1., 90, 1.6))
def capa(a):
    k, sal, hp, d, nv = a; x = F2.fil(SRC[k].astype(float), hp, 'high'); b = [int((E0+v*VU)*SR) for v in range(NS+1)]; b[-1] = N
    if k in ('bucle', 'recuerdo'):                                  # al final la cinta se para
        q = int((E0+11*VU+6)*SR); m = N-q; vel = np.ones(N); vel[q:] = np.linspace(1, .72, m); pos = np.cumsum(vel); x = np.stack([np.interp(pos, np.arange(N), c) for c in x])
    x = F2.cinta(x, d) if d else x; ir = B.sala(int(9*SR), 7.5, .06, 77, [([90, 350], .75), ([350, 1400], 1.05), ([1400, 3800], .75), ([3800, 9000], .35)])
    conv = lambda y: np.array([S.fftconvolve(y[c], ir[c])[:N] for c in (0, 1)])
    w = x+conv(x)*sal if sal else x; g = [X if nv[v] is None else nv[v]-10*np.log10((w[:, b[v]:b[v+1]]**2).mean()+1e-15) for v in range(NS)]
    ok = [i for i in range(NS) if g[i] is not None]; g = np.interp(range(NS), ok, [g[i] for i in ok]); xs, ys = [0], [g[0]]
    for v in range(1, NS): xs += [E0+v*VU-(2.2 if g[v] > g[v-1] else .3), E0+v*VU+.5]; ys += [g[v-1], g[v]]
    y = x*10**(np.interp(tt, xs+[DUR], ys+[ys[-1]])/20); y = y+conv(y)*sal if sal else y
    return k, [10*np.log10((y[:, b[v]:b[v+1]]**2).mean()+1e-12) for v in range(NS)], y.astype(np.float32)
if __name__ == '__main__':
    if ARG[0] == 'capas': capas(ARG[1]); sys.exit()
    SRC = pickle.load(open(ARG[1], 'rb')); SRC['destellos'] = Z(); SRC['bucle'][:, :int((E0+VU-.05)*SR)] = 0
    for v, g in ((2, .6), (5, .7), (8, 1.)): F2.pon(SRC['destellos'], E0+v*VU-1.8, destello(g, True))
    mx = Z(); print(' '*10, ' '.join(f'{n[:6]:>6}' for n in NOM))
    with Pool(4) as P:
        for k, e, y in P.imap(capa, [(k, s, h, d, nv) for k, (nv, s, h, d) in T.items()], 1): mx += y; print(f'{k:10}', ' '.join(f'{v:6.1f}' for v in e))
    mx = F2.fil(mx, 32, 'high'); ride = np.interp(tt, [0, E0+VU, E0+3*VU, E0+5*VU, E0+7*VU, E0+8*VU, E0+10*VU, E0+10*VU+3, DUR], [3.5, 2.5, 1.5, .5, 1, 0, 0, 3.5, 4.5])
    mx *= 10**(ride/20)*np.interp(tt, [0, .8, E0+NS*VU+9, DUR], [0, 1, 1, 0])**1.3; ref = np.percentile(abs(mx), 99.9); mx = np.tanh(mx/ref*.9)
    assert np.isfinite(mx).all(); mx *= .5/abs(mx).max(); wavfile.write(ARG[2], SR, (mx.T*(2**31-1)).astype(np.int32))
