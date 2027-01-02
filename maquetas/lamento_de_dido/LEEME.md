# Lamento de Dido

Reinterpretación del lamento de *Dido and Aeneas*, de Henry Purcell (1659-1695), en dominio público.

- **De Purcell:** el bajo que se repite y la melodía de la primera estrofa, tomados de la transcripción de https://en.wikipedia.org/wiki/Dido%27s_Lament
- **Propio:** los acordes intermedios, el arreglo y el sonido, que es el de «Memoria dañada».

`python3 fragmento.py mezcla.wav` y después `master.py masterizar mezcla.wav -o final.wav --lufs -14`.

## Pieza completa (`pieza.py`, 4:08)
`python3 pieza.py capas capas.pkl` y después `python3 pieza.py mezcla capas.pkl salida.wav`. Master a −14 LUFS con el `master.py` de la skill.

| Minuto | Qué pasa | De quién es |
|---|---|---|
| 0:00 | El bajo que baja, a mitad de velocidad, con una melodía nueva | Mecanismo de Purcell, melodía y acordes propios |
| 0:47 | El bajo solo coge su tempo real | Purcell |
| 1:05 | «When I am laid…» | Purcell (sin la repetición literal, compases 14-23) |
| 1:46 | «Remember me», primera vuelta | Purcell |
| 2:31 | Segunda vuelta, entran las guitarras | Purcell |
| 2:56 | La última subida al sol agudo: clímax | Purcell |
| 3:13 | La orquesta sola cae de semitono en semitono y resuelve en sol menor | Purcell |

Notas del canto, del bajo y de la cuerda leídas en la transcripción de Ruoshi Sun (2022), IMSLP 782247, CC BY-SA 4.0, derivada de Calebe Barros (2021)
y Les Éditions Outremontaises (2006). La música de Purcell (1689) es de dominio público; los acordes de relleno siguen la armonía de la partitura con una
disposición propia. El audio de esa transcripción no se ha usado. Si se publica, conviene citar la edición o contrastar con una edición antigua (Cummings, 1889).

## Variante original (`variante.py`, 3:47): «Lo que queda» (título provisional)
Hecha porque Suno daba problemas con la versión de Purcell (mensaje exacto sin confirmar). Conserva el recorrido y el sonido; bajo, acordes, melodía y final
son propios. Bajo por tonos en vueltas de 16 blancas (el de Purcell es cromático, de 15), «Recuerda» sustituido por llamadas de dos notas que suben,
y final por la bemol en lugar del descenso de semitonos. El script compara los intervalos con la partitura de Purcell: coincidencia más larga, 4 seguidos,
en el bajo. Se usa igual: `python3 variante.py capas capas.pkl` y `python3 variante.py mezcla capas.pkl salida.wav`.
