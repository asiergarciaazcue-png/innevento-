# Mastering de trabajo

Sirve para maquetas, versiones de escucha y para detectar problemas. No sustituye el oído de un técnico ni una sala tratada.

```bash
python3 scripts/master.py analizar mezcla.wav --referencia ref.wav
python3 scripts/master.py masterizar mezcla.wav -o master.wav --referencia ref.wav --lufs -14 --eq 0.5
```

1. **Analiza primero** y explica el diagnóstico en llano. Lo que se arregla en la mezcla, se arregla en la mezcla.
2. Pide la mezcla en WAV, con picos sobre -6 dB y sin limitador en el máster.
3. Referencia: un tema con la densidad y el carácter buscados. Solo se compara el balance; no se copia audio.
4. Volumen: `-14` es un punto medio para plataformas; `-18` a `-16` para música de cine con mucha dinámica; `-10` a `-9` para club.
   Más alto no es mejor: las plataformas suelen bajar lo que se pasa.
5. `--comp suave` solo si el rango dinámico supera unos 8 LU y se busca cohesión. En piezas ambientales, mejor `no`.
6. Entrega el máster, el informe y una frase con lo que hay que escuchar. Para comparar, iguala el volumen de ambas versiones.

Audio de Suno: puede traer artefactos agudos y graves borrosos. Baja `--eq` a 0.3 y no fuerces el volumen.
Cadena: corte de 25 Hz → graves en mono → EQ hacia la referencia (máximo ±3 dB) → compresión opcional → ganancia → limitador de pico real → WAV de 24 bits.
