#!/usr/bin/env bash
# Restaura la base publicada en la última versión de GitHub, si todavía no está.
set -euo pipefail
if psql -tAc "select 1 from creciente.exposicion limit 1" 2>/dev/null | grep -q 1; then
  echo "La base ya estaba lista."
  exit 0
fi
psql -qc "create extension if not exists postgis; create extension if not exists pgrouting"
copia=/copia/creciente.dump
if [ ! -f "$copia" ]; then
  copia=/tmp/creciente.dump
  apt-get update -qq && apt-get install -yqq --no-install-recommends curl ca-certificates >/dev/null
  curl -fL --retry 3 -o "$copia" https://github.com/FilosofoCaucano/creciente/releases/latest/download/creciente.dump
fi
sed -n '/^insert into spatial_ref_sys/,/;$/p' /sql/01_esquema.sql | psql -q -v ON_ERROR_STOP=1
pg_restore --no-owner --exit-on-error -d "$PGDATABASE" "$copia"
echo "Lista: $(psql -tAc 'select count(*) from creciente.municipio') municipios."
