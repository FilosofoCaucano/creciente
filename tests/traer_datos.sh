#!/usr/bin/env bash
# Baja de la última versión publicada los archivos que pesan y no van en el repositorio.
set -euo pipefail
cd "$(dirname "$0")/../web/datos"
for f in base.pmtiles creciente.pmtiles red.bin.gz; do
  [ -f "$f" ] || curl -fL --retry 3 -o "$f" "https://github.com/FilosofoCaucano/creciente/releases/latest/download/$f"
done
ls -l
