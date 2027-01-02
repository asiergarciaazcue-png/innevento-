"""Memoria dañada, fragmento 3 (56 s): sin percusión. CS-80 al frente, sintetizadores densos y guitarras muy distorsionadas.
Uso: python3 fragmento3.py salida.wav"""
import sys, pickle
from fragmento2 import *
import fragmento2 as F
from piezas3 import _w
SAL = F.SAL; DUR = 56; F.N = N = DUR*SR; F.DUR = DUR; tt = np.arange(N)/SR; Z = lambda: np.zeros((2, N)); VU = 16.; E0 = 1.5
# (bajo, acorde del colchón, quintas de la guitarra)
AC = [(45, (57, 60, 64, 71, 76), (45, 52, 57, 59)), (41, (57, 60, 64, 69, 76), (41, 48, 53, 60)), (40, (55, 60, 62, 67, 74), (48, 55, 60, 62)), (40, (55, 59, 62, 69, 74), (40, 47, 52, 57))]
# el tema pide, salta y cae; en la última vuelta sube a la octava
TEMA = [[(8.5, [(64, 1.2), (67, 2.3)]), (12.5, [(66-2, .6), (62, 2.8)])],
        [(.4, [(64, .9), (71, 2.7)]), (4.4, [(69, .5), (67, .5), (64, 2.6)]), (8.4, [(62, .9), (67, 2.7)]), (12.4, [(66, .7), (64, .4), (59, 2.5)])],
        [(.2, [(76, 2.4), (74, .5), (71, 1.)]), (4.2, [(72, .8), (76, 2.9)]), (8.2, [(79, 2.2), (76, .6), (74, 1.)]), (12.2, [(71, 1.), (74, .6), (71, 4.5)])]]
def cuerda(m, d, r, g=.9985):
    """Cuerda pulsada: un ruido breve que da vueltas en un retardo afinado."""
    n = int(d*SR); T = SR/hz(m)-.5; k = int(T); f = T-k; x = np.zeros(n); q = k+2; x[:q] = fil(r.normal(size=q), 2600)
    a = np.zeros(k+3); a[0] = 1; w = np.convolve([1-f, f], [.5, .5])*g; a[k:k+3] -= w; return S.lfilter([1], a, x)
def guitarra(a):
    t0, notas, d, sem, lado = a; r = np.random.default_rng(sem); n = int(d*SR); x = np.zeros(n); t = np.arange(n)/SR
    for j, m in enumerate(notas):
        for rep in range(0, int(d), 2): i = int((rep+j*.018+r.uniform(0, .03))*SR); y = cuerda(m+r.normal(0, .035), d-i/SR, r); h = min(len(y), n-i); x[i:i+h] += y[:h]/abs(y).max()*(1 if rep == 0 else .6)
    x = fil(x, 95, 'high'); x *= 1+.10*np.sin(TAU*.23*t+sem)
    y = S.resample_poly(x, 4, 1); q = S.butter(1, 720, 'high', fs=4*SR, output='sos')     # pedal: aprieta medios, satura dos veces
    y = np.tanh(7*(y+.9*S.sosfilt(q, y))); y = np.tanh(3.2*(y+.12)); y = S.resample_poly(y, 1, 4)
    y = fil(fil(y-y.mean(), 4300, 'low', 4), 105, 'high'); y = y+.5*fil(y, [1700, 2900], 'band', 1)-.35*fil(y, [380, 620], 'band', 1)   # altavoz
    e = np.sin(np.clip(t/1.1, 0, 1)*np.pi/2)**2*np.clip((d-t)/1.3, 0, 1); return t0, lado, y*e
def _g(a): return guitarra(a)
if __name__ == '__main__':
    J = []; v_ = (.8, 1.0, 1.3); I2 = np.interp(np.arange(N//2)/SB, [0, 17, 33, 50], [.3, .45, .75, 1.])
    for v in range(3):
        for t, ns in TEMA[v]:
            J.append((metal, ('tema', E0+v*VU+t, ns, v_[v], 1., int(v*50+t), .55, 3., 2 if t > 12 else 0, 0.)))
            if v: J.append((metal, ('tema', E0+v*VU+t+.025, [(m-12, d) for m, d in ns], v_[v]*.85, .6, int(v*70+t), .7, 3., 0, 0.)))
        for c, (b, ns, _) in enumerate(AC):
            for j, m in enumerate((b-12 if b > 42 else b, b)+ns): J.append((metal, ('colchon', E0+v*VU+c*4, [(m, 3.9)], (.5, .62, .95)[v], .5, 500+v*30+c*7+j, 1.5, 2.2, 7 if v == 2 and c == 3 else 0, (0, .2, -.5, .5, -.3, .3, 0)[j])))
    for k in range(5):
        l = [(E0+v*VU+c*4, 4., AC[c][1][k]) for v in range(3) for c in range(4)]
        for ch in (-1, 1): J.append((voces, ('coro', l, I2, N//2, 10*k+ch+3, ch, .04, .3)))
    J.append((voces, ('flux', [(E0+3, 5, 71), (E0+21, 8, 76), (E0+37, 11, 83)], I2, N//2, 91, 1, .8, .7)))
    G_ = [(E0+v*VU+c*4, AC[c][2][:3] if s < 2 else tuple(m+12 for m in AC[c][2][1:3]), 5.3, v*100+c*10+s, s) for v in (1, 2) for c in range(4) for s in range(4 if v == 2 else 2)]
    src = {}; gu = Z()
    with Pool(4) as P:
        a_ = P.imap_unordered(_w, sorted(J, key=lambda j: j[0] is not voces), 1); b_ = P.imap_unordered(_g, G_, 1)
        for c, t0, x in a_: pon(src.setdefault(c, Z()), t0, x[..., :max(0, N-int(t0*SR))])
        for t0, s, y in b_: p = (.95, .05, .7, .3)[s]; i = int(t0*SR); n = min(len(y), N-i); gu[0, i:i+n] += y[:n]*p; gu[1, i:i+n] += y[:n]*(1-p)
    bu = Z()
    for k in range(int(3*VU*2)):
        t = k*.5; m = AC[int(t % VU//4)][1][(0, 2, 1, 3, 2, 4, 3)[k % 7]]-0; pon(bu, E0+t+az.normal(0, .006), pua(m, .9 if k % 7 == 0 else .6))
    gr = Z(); ch_ = Z()
    for v in range(3):
        for c, (b, *_x) in enumerate(AC):
            t = np.arange(int(4.8*SR))/SR; f = hz(b-12 if b > 42 else b); e = np.clip(t/.6, 0, 1)*np.clip((4.8-t)/.8, 0, 1)
            pon(gr, E0+v*VU+c*4, np.stack([(np.sin(TAU*f*t)+.7*np.sin(TAU*(f+.5)*t)+.3*np.sin(TAU*2*f*t))*e]*2))
    for t, g, s in ((E0-.8, .7, False), (E0+VU-1.6, .6, True), (E0+2*VU-1.9, 1., True)): pon(ch_, t, destello(g, s))
    src.update(bucle=bu, grave=gr, destellos=ch_, guitarras=gu)
    z = src['colchon'][:, int(E0*SR):]; i0 = int(E0*SR)
    src['sombra'] = np.pad(np.stack([np.interp(np.arange(N-i0)/4, np.arange(z.shape[1]), z[c]) for c in (0, 1)]), ((0, 0), (i0, 0)))
    ir = B.sala(int(9*SR), 7.5, .06, 77, [([90, 350], .9), ([350, 1400], 1.05), ([1400, 3800], .75), ([3800, 9000], .35)])
    conv = lambda x: np.array([S.fftconvolve(x[c], ir[c])[:N] for c in (0, 1)])
    T = dict(tema=((-18, -14.5, -11.5), 1.2, 110, .3), colchon=((-20, -18, -15), .9, 65, .5), coro=((-27, -23.5, -19), 1., 180, .4), flux=((-27, -27, -24), 1.2, 250, .2),
             bucle=((-25, -26, -27), .6, 220, 1.1), grave=((-17.5, -15, -12.5), 0, 24, 0), sombra=((-26, -26, -25), 1.2, 40, .6), destellos=((-36, -38, -34), 1.2, 900, 0), guitarras=((None, -23, -15.5), .38, 100, .35))
    mx = Z()
    for k, (nv, sal, hp, d) in T.items():
        x = fil(src[k], hp, 'high'); x = cinta(x, d) if d else x; w = x+(conv(x)*sal if sal else 0); g = []
        for v in range(3):
            a, b = int((E0+v*VU)*SR), int((E0+(v+1)*VU)*SR); g.append(10**(nv[v]/20)/np.sqrt((w[:, a:b]**2).mean()) if nv[v] is not None else None)
        g[0] = g[1] if g[0] is None else g[0]
        g = np.exp(np.interp(tt, [0, E0+VU-1.5, E0+VU+1, E0+2*VU-2.5, E0+2*VU+.5, DUR], np.log([g[0], g[0], g[1], g[1], g[2], g[2]]))); y = x*g; y = y+(conv(y)*sal if sal else 0); mx += y
        print(f'{k:10}', ' '.join(f'{10*np.log10((y[:, int((E0+v*VU)*SR):int((E0+(v+1)*VU)*SR)]**2).mean()+1e-12):6.1f}' for v in range(3)))
    mx *= np.interp(tt, [0, .8, E0+3*VU+.5, DUR], [0, 1, 1, 0])**1.3*10**(np.interp(tt, [0, 5, 14, 22], [4.5, 3, 1.5, 0])/20); mx = fil(mx, 26, 'high'); ref = np.percentile(abs(mx), 99.9); mx = np.tanh(mx/ref*.9)
    assert np.isfinite(mx).all(); mx *= .5/abs(mx).max(); wavfile.write(SAL, SR, (mx.T*(2**31-1)).astype(np.int32))
