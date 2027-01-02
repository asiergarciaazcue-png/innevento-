"""«Lo que queda»: variante original. Mismo recorrido y sonido que pieza.py, sin notas de Purcell: bajo, acordes, melodía y final propios.
Uso: python3 variante.py capas capas.pkl   y   python3 variante.py mezcla capas.pkl salida.wav"""
import sys, os; A_ = [sys.argv[1]]+[os.path.abspath(x) for x in sys.argv[2:]] if len(sys.argv) > 1 else ['']; sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pieza as p; np = p.np
PURCELL = [[m for _, _, m in l] for _, l in p.CANTO]+[[m for _, _, m in l] for l in (p.L1, p.L2, p.L3)]+[[m for _, _, m in p.BAJO]]
# compás de 4 blancas, vuelta de 16: el bajo baja por tonos y se abre a un acorde mayor a la mitad
VUELTA = [(0, 2, 55, 'G Bb D A'), (2, 2, 53, 'G Bb D F'), (4, 3, 51, 'Eb G Bb D'), (7, 1, 53, 'F A C'), (8, 2, 50, 'D F Bb'), (10, 2, 48, 'C Eb G D'), (12, 2, 50, 'D G A'), (14, 2, 38, 'D Gb A')]
CAIDA = [(88, 4, 51, 'Eb G Bb D'), (92, 4, 50, 'D F Bb'), (96, 4, 48, 'C Eb G D'), (100, 4, 46, 'G Bb D'), (104, 4, 44, 'Ab C Eb G'), (108, 7, 43, 'G Bb D A')]
COMP = {7: 12, 8: 20, 24: 40, 25: 42, 27: 46, 30: 52, 35: 54, 36: 56, 38: 62, 41: 70, 42: 78, 50: 96, 54: 104, 55: 108}; p.B = COMP.__getitem__
p.NO.update(a=81, bb=82, d=62, eb=63, c=60, b3=58); L = p.linea; AA = ' '
p.CANTO = [('s', L(8.5, 'D:1.5 Bb:.5 C:1.5 G:2.5 A:.5 C:1 D:1.5 F:.5 Eb:1 D:1 G:2 A:1.5')), ('s', L(24.5, 'D:1.5 Bb:.5 C:.5 D:3.5 F:.5 C:1 Bb:1.5 A:.5 C:1 Eb:1 D:2 A:1.5')),
           ('r', L(41, 'A:1 Bb:2')), ('r', L(45, 'Bb:1 C:2')), ('r', L(49, 'D:1 Eb:2')), ('r', L(52.5, 'D:1.5 A:1.5')),
           ('t', L(57, 'Bb:1 D:2')), ('t', L(61, 'C:1 F:2')), ('t', L(65, 'D:1 g:2')), ('t', L(68.5, 'g:1.5 fs:1.8')),
           ('f', L(72, 'g:1.5 F:.5 D:1.5 F:.5 g:2 F:.5 Eb:.5 C:.5 F:.5 bb:1.5 a:.5 g:1 Eb:1 D:1 g:1 fs:2 g:3'))]
p.L1 = L(90, 'D:2 F:3 D:1 Eb:2 D:2 Bb:3 C:1 C:2 G:2 Bb:1 A:2 G:4'); p.L2 = L(92, 'Bb:4 G:4 G:4 eb:4 d:7'); p.L3 = L(96, 'b3:4 d:4 c:4 b3:7')
V_ = [(0+h, d, m, s) for h, d, m, s in VUELTA[:4]]+[(k+h, d, m, s) for k in range(8, 88, 16) for h, d, m, s in VUELTA]+CAIDA
p.BAJO = [(h, d, m) for h, d, m, _ in V_]; p.ACO = [(h, s) for h, _, _, s in V_]+[(115, '')]
p.LENTO = [(h, d, m if m > 40 else 50, v) for (h, d, m, _), v in zip(VUELTA, [(58, 62, 67, 69), (58, 62, 65, 67), (55, 58, 62, 67), (57, 60, 65, 69), (58, 62, 65, 70), (55, 60, 63, 74), (57, 62, 67, 69), (57, 62, 66, 69)])]
p.MIA = [(-2.2, [(62, .5), (69, 1.3)]), (.5, [(74, 1.3)]), (2.2, [(70, .4), (72, 1.3)]), (4.6, [(67, 2.2)]), (8.2, [(74, .6), (77, 1.1)]), (10.1, [(75, .7), (74, 1.)]), (12.3, [(67, 1.5)]), (14.1, [(66, 1.3)])]
p.enlazar.__defaults__ = ((55, 62, 67, 70), 54, 76)     # algo más de registro para los acordes con séptima
# tiempo
p.G0 = p.I1+16*p.US; p.FIN = 115; hh = np.arange(0, 127, p.paso); r = np.ones(len(hh))
for a, b, k in ((84, 86, 1.08), (86, 88, 1.25), (104, 108, 1.12), (108, 127, 1.35)): r[(hh >= a) & (hh < b)] = k
p.TT = p.G0+np.concatenate([[0], np.cumsum(r*p.U*p.paso)]); p.hh = np.append(hh, 127); T = p.T_
p.DUR = int(T(115))+8; p.N = p.F2.N = p.F3.N = p.DUR*p.SR; p.tt = np.arange(p.N)/p.SR
p.SEC = [0, p.G0, T(8.4), T(40.8), T(56.8), T(71.9), T(89), T(104), p.DUR]; p.NOM = 'Intro Bajo Tema Llamada Llamada2 Cumbre Caida Final'.split()
p.T['colchon'] = ((-18, -22, -22, -22, -20, -17, -20, -20),)+p.T['colchon'][1:]
def comunes():
    """Secuencia de intervalos más larga que comparte alguna línea nuestra con alguna de Purcell."""
    iv = lambda l: [int(x) for x in np.diff([m for i, m in enumerate(l) if i == 0 or m != l[i-1]])]
    best = (0, '')
    for n, l in [(f'canto {i}', [m for _, _, m in x]) for i, (_, x) in enumerate(p.CANTO)]+[('L1', [m for _, _, m in p.L1]), ('bajo', [m for _, _, m in p.BAJO]), ('intro', [m for _, x in p.MIA for m, _ in x])]:
        a = iv(l)
        for q in map(iv, PURCELL):
            for i in range(len(a)):
                for j in range(len(q)):
                    k = 0
                    while i+k < len(a) and j+k < len(q) and a[i+k] == q[j+k]: k += 1
                    best = max(best, (k, n, a[i:i+k]), key=lambda z: z[0])
    return best
if __name__ == '__main__':
    print('coincidencia más larga con Purcell (intervalos):', comunes())
    p.capas(A_[1]) if A_[0] == 'capas' else p.mezcla(A_[1], A_[2])
