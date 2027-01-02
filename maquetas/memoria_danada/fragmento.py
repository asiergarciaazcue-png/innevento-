"""Memoria dañada: fragmento de 42 s. Piano íntimo en cinta gastada y, debajo, el mismo piano a un cuarto de velocidad.
Uso: python3 fragmento.py salida.wav"""
import sys, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
SR, DUR = 48000, 42.0; N = int(SR*DUR); az = np.random.default_rng(7)
N_ = {n: i for i, n in enumerate('C C# D D# E F F# G G# A A# B'.split())}
midi = lambda s: N_[s[:-1]] + 12*(int(s[-1])+1)
def filtro(x, f, tipo='low', o=2): return sosfilt(butter(o, f, tipo, fs=SR, output='sos'), x, axis=-1)
def nota(m, dur, v):
    """Cuerda con fieltro: pocos armónicos, dos velocidades de caída y dos cuerdas casi iguales."""
    f = 440*2**((m-69)/12); L = int(SR*(dur+.5)); t = np.arange(L)/SR; y = np.zeros((2, L)); T = 5.5*(220/f)**.55
    for k in range(1, 15):
        fk = f*k*np.sqrt(1+.00035*k*k)
        if fk > 7000: break
        a = k**-1.25*np.exp(-fk/(1300+2500*v))*(1 if k % 7 else .3); Tk = T/(1+.28*k)
        e = a*(.72*np.exp(-t/(Tk*.28))+.28*np.exp(-t/Tk))
        s1, s2 = (e*np.sin(2*np.pi*fk*2**(d*1.4/1200)*t+az.uniform(0, .6)) for d in (-.5, .5)); y += np.stack([.62*s1+.38*s2, .38*s1+.62*s2])
    y *= 1-np.exp(-t/(.004+.006*(1-v)))
    golpe = filtro(az.normal(size=L), [90, 700], 'band')*np.exp(-t/.022)*.10      # martillo y madera
    tecla = np.zeros(L); i = int(SR*dur); tecla[i:] = az.normal(size=L-i)*np.exp(-np.arange(L-i)/SR/.012); tecla = filtro(tecla, [500, 2600], 'band')*.018
    apaga = np.where(t > dur, np.exp(-(t-dur)/.11), 1); p = np.clip((m-62)/50, -.35, .35)
    return (y*apaga+golpe+tecla)*v*np.array([[1-p], [1+p]])
# (bajo, notas de la mano izquierda): cuatro acordes de cuatro segundos; el último no se asienta
ACORDES = [('A2', 'E3 B3 C4'), ('F2', 'C3 A3 E4'), ('E2', 'C3 G3 D4'), ('E2', 'B2 A3 D4')]
VUELTAS = [[[(.5, 1, 'E5'), (1.5, 2.5, 'B4')], [(.5, 1, 'C5'), (1.5, 2.5, 'A4')], [(.5, 1, 'D5'), (1.5, 2.5, 'G4')], [(.5, 1.5, 'B4'), (2, 2, 'D5')]],
           [[(.5, 1, 'E5'), (1.5, 2.5, 'B4')], [(.5, 1, 'C5'), (1.5, 2.5, 'E5')], [(.5, 1, 'D5'), (1.5, 2.5, 'G5')], [(1, 6, 'B4')]]]
def piano(vuelta, largo):
    y = np.zeros((2, int(SR*largo)))
    def pon(s, t, d, v):
        x = nota(midi(s), d, v*az.uniform(.93, 1.05)); i = int(SR*max(0, t+az.normal(0, .012))); n = min(x.shape[1], y.shape[1]-i); y[:, i:i+n] += x[:, :n]
    for c, (b, mano) in enumerate(ACORDES):
        t0 = .25+c*4; fin = 7 if (vuelta and c == 3) else 3.95
        pon(b, t0, fin, .52)
        for j, s in enumerate(mano.split()): pon(s, t0+.5*(j+1)+(.5 if j == 2 else 0), fin-.5*(j+1), .30-.03*j)
        for t, d, s in VUELTAS[vuelta][c]: pon(s, t0+t, d+.25, .74 if vuelta == 0 else .80)
    return y
def sala(x, seg, corte, previo=.012):
    n = int(SR*seg*1.4); t = np.arange(n)/SR; r = filtro(az.normal(size=(2, n)), corte)*np.exp(-6.9*t/seg); r /= np.sqrt((r**2).sum(1, keepdims=True))
    y = np.stack([fftconvolve(x[c], r[c]) for c in (0, 1)]); return np.pad(y, ((0, 0), (int(SR*previo), 0)))[:, :x.shape[1]]
def lento(n, f): # azar suave
    k = int(n/SR*f)+4; return np.interp(np.arange(n)*f/SR, np.arange(k), az.normal(size=k))
def cinta(x, dano):
    """Velocidad inestable, agudos perdidos, saturación y pequeños huecos."""
    n = x.shape[1]; t = np.arange(n)/SR
    cents = dano*(9*np.sin(2*np.pi*.55*t)+7*lento(n, .8)+1.6*np.sin(2*np.pi*6.3*t))
    pos = np.cumsum(2**(cents/1200)); pos = np.clip(pos-pos[0], 0, n-1); y = np.stack([np.interp(pos, np.arange(n), x[c]) for c in (0, 1)])
    hueco = 1-.38*dano*np.clip(lento(n, 2.2)-1.25, 0, 1); return np.tanh(filtro(y*hueco, 5200)*1.5)/1.5
a, b = piano(0, 24), piano(1, 26); seco = np.zeros((2, N)); E = int(SR*1.5)
seco[:, E:E+a.shape[1]] += a; i = E+16*SR; n = min(b.shape[1], N-i); seco[:, i:i+n] += b[:, :n]
pn = cinta(seco, 1.0); pn = pn+.34*sala(pn, 2.2, 2600)
# la sombra: la primera vuelta a un cuarto de velocidad, dos octavas más grave, sin ataque y muy lejos
m = int(a.shape[1]*4); so = np.stack([np.interp(np.arange(m)/4, np.arange(a.shape[1]), a[c]) for c in (0, 1)])
q = E+2*SR; s = np.zeros((2, N)); s[:, q:] = so[:, :N-q]; s = np.tanh(s*3)/3; s = filtro(s, 32, 'high')
s = .35*filtro(s, 420)+1.0*sala(filtro(s, 900), 7.5, 750, .05); t = np.arange(N)/SR
s *= np.interp(t, [0, 3, 14, 30, 36, 42], [0, 0, .55, 1, .9, 0]); s = cinta(s, .7)
soplo = filtro(filtro(az.normal(size=(2, N)), 6500), 700, 'high')*np.interp(t, [0, .6, 39, 42], [0, 1, 1, 0])*(1+.15*lento(N, 1.5))
nivel = lambda x: np.sqrt((x**2).mean()); pn /= nivel(pn); s /= nivel(s); soplo /= nivel(soplo)
y = pn+s*10**(-7/20)+soplo*10**(-37/20); y *= np.interp(t, [0, 37.5, 42], [1, 1, 0]); y *= .5/abs(y).max()
if __name__ == '__main__': wavfile.write(sys.argv[1], SR, (y.T*(2**31-1)).astype(np.int32))
