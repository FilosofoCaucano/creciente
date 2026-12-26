#!/usr/bin/env bash
# Saca la copia de la base que se publica en cada versión: docker/empacar.sh creciente creciente.dump
# Trabaja sobre un duplicado. Las coordenadas quedan al centímetro (los demás decimales son ruido y no se
# dejan comprimir) y se deja por fuera lo que la API no usa.
set -euo pipefail
base=${1:?falta el nombre de la base}
archivo=${2:?falta el archivo de salida}
copia="${base}_empaque"
psql -q -d postgres -c "create database $copia template $base"
trap 'psql -q -d postgres -c "drop database $copia"' EXIT
psql -q -v ON_ERROR_STOP=1 -d "$copia" <<'SQL'
set search_path = creciente, public;
truncate gente, celda, agua_base;
update via set geom = st_quantizecoordinates(geom, 2);
update nodo set geom = st_quantizecoordinates(geom, 2);
update mancha set geom = st_quantizecoordinates(geom, 2);
update recurrencia set geom = st_quantizecoordinates(geom, 2);
SQL
pg_dump -Fc -Z zstd:19 -n creciente -T 'creciente.crudo_*' -f "$archivo" "$copia"
