#!/usr/bin/env bash
# Collage del Colegio de Enfermería de Bizkaia. Uso: bash collage/run_colegio.sh CARPETA [salida.mp4]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
python3 "$ROOT/collage/make_collage.py" "$1" -o "${2:-collage_colegio.mp4}" \
  --width 1920 --height 1080 --board "#1c3f7a" --logo "$ROOT/mosaic/assets/logo_colegio_enfermeria_bizkaia.webp"
