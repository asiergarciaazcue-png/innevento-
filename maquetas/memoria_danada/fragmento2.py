"""Memoria dañada, fragmento retrofuturista de 54 s: bucle gastado, metal tipo CS-80, coro, Flux, grave continuo y ritmo seco.
Uso: python3 fragmento2.py salida.wav"""
import sys, os, numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); SAL = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else 'mezcla.wav'
os.chdir(AQUI+'/../detras_de_la_pared/v3'); sys.path.insert(0, '.'); sys.argv = sys.argv[:1]
from piezas3 import *          # metal, voces, M (motor de la skill), B.sala
from piezas3 import _w
from scipy.io import wavfile
DUR = 54; N = DUR*SR; tt = np.arange(N)/SR; az = np.random.default_rng(3); E0 = 1.0; VU = 16.; Z = lambda: np.zeros((2, N))
fil = lambda x, f, tipo='low', o=2: S.sosfilt(S.butter(o, f, tipo, fs=SR, output='sos'), x, axis=-1)
def pon(z, t, x, g=1.):
    i = int(t*SR); n = min(x.shape[-1], N-i); z[:, i:i+n] += x[..., :n]*g
def lento(n, f, r=az): k = int(n/SR*f)+4; return np.interp(np.arange(n)*f/SR, np.arange(k), r.normal(size=k))
def cinta(x, d):
    n = x.shape[1]; t = np.arange(n)/SR; c = d*(11*np.sin(TAU*.47*t)+8*lento(n, .7)+1.5*np.sin(TAU*6.1*t))
    pos = np.cumsum(2**(c/1200)); pos = np.clip(pos-pos[0], 0, n-1); return np.stack([np.interp(pos, np.arange(n), x[k]) for k in (0, 1)])
AC = [(45, (64, 67+2, 71, 72)), (41, (60, 64, 69, 72)), (40, (60, 62, 67, 72)), (40, (59, 62, 67, 69))]   # bajo y notas
AC[0] = (45, (64, 69, 71, 72))
TEMA = [[(.5, [(64, 1), (59, 2.4)]), (4.5, [(60, 1), (57, 2.4)]), (8.5, [(62, 1), (55, 2.4)]), (12.5, [(59, 1.5), (62, 2.)])],
        [(.5, [(64, 1), (59, 2.4)]), (4.5, [(60, 1), (64, 2.4)]), (8.5, [(62, 1), (67, 2.6)]), (13, [(66-7, 5.5)])]]
# 1. bucle: onda redonda con dos osciladores que no coinciden; la memoria
def pua(m, v, d=1.6):
    t = np.arange(int(d*SR))/SR; o = []
    for ch in (-1, 1):
        y = 0
        for de, a in ((-.07, 1), (.08, .8)):
            p = TAU*hz(m+de+ch*.015)*t+.25*np.sin(TAU*4.7*t); y = y+a*sum(np.sin(k*p)/k**1.5*np.exp(-t*(1.2+.9*k)) for k in (1, 2, 3, 5, 7, 9))
        o.append(y*(1+ch*.18))
    return np.array(o)*v*np.clip(t/.006, 0, 1)*np.clip((d-t)/.2, 0, 1)
bu = Z(); orden = (0, 2, 1, 3, 2, 0, 3)                         # siete pasos sobre ocho: nunca cae igual
for k in range(int(3*VU*2)):
    t = k*.5; c = int(t % VU//4); m = AC[c][1][orden[k % 7]]; pon(bu, E0+t+az.normal(0, .006), pua(m, .9 if k % 7 == 0 else .62))
# 2. metal (tema) y 3. colchón de metal; 4. coro y voces que resbalan
J = []; I2 = np.interp(np.arange(N//2)/SB, [0, 17, 33, 49], [.2, .3, .6, .85])
for v in (1, 2):
    for t, ns in TEMA[v-1]:
        J.append((metal, ('tema', E0+v*VU+t, ns, .62 if v == 1 else .85, 1., int(v*50+t), .75, 2.6, 2 if t > 12 and v == 2 else 0, 0.)))
        if v == 2: J.append((metal, ('tema', E0+v*VU+t+.02, [(m-12, d) for m, d in ns], .75, .6, int(v*70+t), .9, 2.6, 0, 0.)))
for v in range(3):
    for c, (b, ns) in enumerate(AC):
        for j, m in enumerate((b,)+tuple(x-12 for x in ns[:3])): J.append((metal, ('colchon', E0+v*VU+c*4, [(m, 3.9)], (.3, .45, .8)[v], .5, 500+v*30+c*5+j, 1.9, 1.8, 0, (-.4, .4, -.2, .3)[j])))
for k in range(4):
    l = [(E0+v*VU+c*4, 4., AC[c][1][k]) for v in (1, 2) for c in range(4)]
    for ch in (-1, 1): J.append((voces, ('coro', l, I2, N//2, 10*k+ch+3, ch, .05, .35)))
J.append((voces, ('flux', [(E0+6, 8, 71), (E0+14.5, 3, 69), (E0+22, 7, 76), (E0+38, 9, 79), (E0+47, 5, 74)], I2, N//2, 91, 1, .8, .7)))
def grave():                                                     # dos ondas casi iguales que laten, sin golpe
    y = Z()
    for v in range(3):
        for c, (b, _) in enumerate(AC):
            t = np.arange(int(4.6*SR))/SR; f = hz(b-12 if b > 42 else b); e = np.clip(t/.5, 0, 1)*np.clip((4.6-t)/.6, 0, 1)
            pon(y, E0+v*VU+c*4, np.stack([(np.sin(TAU*f*t)+.7*np.sin(TAU*(f+.55)*t)+.25*np.sin(TAU*2*f*t))*e]*2))
    return y
def ritmo():                                                     # nítido y seco, tocado con holgura; solo en la última vuelta
    y = Z(); n = int(.5*SR); t = np.arange(n)/SR; r = lambda: az.normal(size=n)
    bom = np.sin(TAU*np.cumsum(48+70*np.exp(-t/.018))/SR)*np.exp(-t/.13)
    for c in range(4):
        b0 = E0+2*VU+c*4
        for q in (0, 1.75, 2.5)+((3.75,) if c % 2 else ()): pon(y, b0+q, np.stack([bom]*2), .9)
        for q in (1, 3):
            pon(y, b0+q+.012, np.stack([fil(r(), [1200, 9500], 'band')*np.exp(-t/.095)*.6+np.sin(TAU*188*t)*np.exp(-t/.05)*.45]*2), .75)
        for k in range(16):
            if k % 8 == 5: continue
            pon(y, b0+k*.25+(.045 if k % 2 else 0), np.stack([fil(r(), 6000, 'high')*np.exp(-t/(.10 if k % 8 == 6 else .022))]*2), .16 if k % 2 else .26)
    return np.tanh(y*1.3)
if __name__ == '__main__':
    src = {}
    with Pool(4) as P:
        for c, t0, x in P.imap_unordered(_w, sorted(J, key=lambda j: j[0] is not voces), 1): pon(src.setdefault(c, Z()), t0, x)
    src['coro'][:, :int((E0+VU)*SR)] = 0; src.update(bucle=bu, grave=grave(), ritmo=ritmo())
    # la sombra: bucle y colchón a un cuarto de velocidad, dos octavas abajo
    z = bu/np.abs(bu).max()+src['colchon']/np.abs(src['colchon']).max(); i0 = int(E0*SR); z = z[:, i0:]
    src['sombra'] = np.pad(np.stack([np.interp(np.arange(N-i0)/4, np.arange(z.shape[1]), z[c]) for c in (0, 1)]), ((0, 0), (i0, 0)))
    ir = B.sala(int(8*SR), 6.5, .05, 77, [([90, 350], .95), ([350, 1400], 1.05), ([1400, 3800], .6), ([3800, 9000], .25)])
    conv = lambda x: np.array([S.fftconvolve(x[c], ir[c])[:N] for c in (0, 1)])
    # nivel por vuelta (dB), sala, corte grave, desgaste de cinta
    T = dict(tema=((None, -17, -13), 1.1, 110, .45), colchon=((-28, -24, -19), .85, 75, .6), coro=((None, -27, -20.5), 1., 180, .4), flux=((-27, -27, -24), 1.2, 250, .2),
             bucle=((-20, -22.5, -21), .3, 220, 1.1), grave=((-20, -15.5, -12.5), 0, 24, 0), sombra=((-25, -25, -24), 1.2, 40, .6), ritmo=((None, None, -18.5), .05, 30, 0))
    mx = Z()
    for k, (nv, sal, hp, d) in T.items():
        x = fil(src[k], hp, 'high'); x = cinta(x, d) if d else x; w = x+(conv(x)*sal if sal else 0); g = []
        for v in range(3):
            a, b = int((E0+v*VU)*SR), int((E0+(v+1)*VU)*SR); g.append(10**(nv[v]/20)/np.sqrt((w[:, a:b]**2).mean()) if nv[v] is not None else 0)
        g = np.interp(tt, [0, E0+VU-1, E0+VU+.5, E0+2*VU-1, E0+2*VU+.2, DUR], [g[0], g[0] or g[1], g[1] or g[2], g[1] or g[2], g[2], g[2]]); y = x*g; y = y+(conv(y)*sal if sal else 0); mx += y
        print(f'{k:8}', ' '.join(f'{10*np.log10((y[:, int((E0+v*VU)*SR):int((E0+(v+1)*VU)*SR)]**2).mean()+1e-12):6.1f}' for v in range(3)))
    mx += fil(fil(az.normal(size=(2, N)), 7000), 500, 'high')*10**(-53/20)
    mx *= np.interp(tt, [0, 1, E0+3*VU, DUR], [0, 1, 1, 0])**1.3; ref = np.percentile(abs(mx), 99.9); mx = np.tanh(mx/ref*.9); mx = fil(mx, 26, 'high')
    mx *= 10**(np.interp(tt, [0, 15, 19, 31, 35, DUR], [2, 2, .5, .5, 0, 0])/20); assert np.isfinite(mx).all(); mx *= .5/abs(mx).max(); wavfile.write(SAL, SR, (mx.T*(2**31-1)).astype(np.int32))
