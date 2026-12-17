#!/usr/bin/env bash
# Mosaico del Colegio de Enfermería de Bizkaia con los dibujos de los niños.
# Uso: bash mosaic/run_colegio.sh CARPETA_DIBUJOS [nombre_salida]
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$DIR/make_mosaic.py" "$1" "$DIR/assets/logo_colegio_enfermeria_bizkaia.webp" \
  -o "${2:-mosaico_colegio}" \
  --logo-color "#1c3f7a" --bg "#ffffff" \
  --cols 80 --tint 0.85 --bg-tint 0.1 --overlay 0.35 --logo-scale 0.92 \
  --zoom 2.2 --order center --build 6 --hold 4
