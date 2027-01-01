# innevento

- [`slideshow/`](slideshow/README.md) — vídeo 16:9 con las fotos pasando (3,5 s cada una).
- [`mosaic/`](mosaic/README.md) — mosaico animado que forma el logotipo con esas fotos.
- [`collage/`](collage/README.md) — los dibujos se van pegando sobre un tablero azul.
- [`taller-compositivo`](.claude/skills/taller-compositivo/SKILL.md) — skill de Claude: de una sensación a una pieza (MIDI, audio, ficha, Suno, Ableton y mastering). Requiere `numpy scipy mido`.
- [`interfaz/`](interfaz/index.html) — mesa visual de esa skill (página para publicar como artefacto). Pruebas: `node interfaz/pruebas/paridad.mjs` y `node interfaz/pruebas/taller.mjs`.

Requisitos: `ffmpeg`, Python 3 con `pillow` y `numpy` (`pip install pillow numpy`;
para fotos HEIC de iPhone añadir `pillow-heif`).
