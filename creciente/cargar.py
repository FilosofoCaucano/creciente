"""Lleva los archivos descargados a PostGIS, todavía sin analizar nada."""

import csv
import json
from collections.abc import Iterator

import psycopg
from shapely import wkb
from shapely.geometry import LineString, Point, shape

from .base import conectar, copiar, correr_sql
from .config import CRUDO, DEPARTAMENTO, EVENTOS, MARCO, RAIZ
from .vias import leer_osm, partir, recortar


def ewkb(figura) -> str:
    return wkb.dumps(figura, hex=True, srid=4326)


def municipios() -> Iterator[tuple]:
    from osgeo import ogr

    ogr.UseExceptions()
    fuente = ogr.Open(str(CRUDO / "mpio2024" / "MGN_ADM_MPIO_GRAFICO.shp"))
    capa = fuente.GetLayer(0)
    capa.SetAttributeFilter(f"dpto_ccdgo = '{DEPARTAMENTO}'")
    for f in capa:
        yield f["mpio_cdpmp"], f["mpio_cnmbr"].title(), ewkb(wkb.loads(bytes(f.GetGeometryRef().ExportToWkb())))


def manchas() -> Iterator[tuple]:
    archivos = [(e.id, f"mancha_{e.id}.geojson") for e in EVENTOS] + [(None, "agua_base.geojson")]
    for evento, nombre in archivos:
        for f in json.loads((CRUDO / nombre).read_text(encoding="utf-8"))["features"]:
            if f["geometry"]:
                permanente = f["properties"].get("linea_base") == "Cuerpos de Agua"
                yield evento, permanente, ewkb(shape(f["geometry"]))


def sedes() -> Iterator[tuple]:
    for f in json.loads((CRUDO / "sedes_dane.json").read_text(encoding="utf-8")):
        if f["ESTADO"] == "ACTIVA":
            yield (f["COD_DANE"], " ".join(f["NOMBRE_INS"].split()), f["ID_MUNICIP"], f["ZONA"] == "RURAL",
                   f["SECTOR"] == "OFICIAL", ewkb(Point(f["x"], f["y"])))


def sedes_gobernacion() -> Iterator[tuple]:
    oeste, sur, este, norte = MARCO
    for f in json.loads((CRUDO / "sedes_gobernacion.json").read_text(encoding="utf-8")):
        x, y = float(f.get("longitud", 0)), float(f.get("latitud", 0))
        if oeste < x < este and sur < y < norte:  # hay cinco con el punto decimal corrido
            yield f["codigo_sede"], ewkb(Point(x, y))


def hospitales() -> Iterator[tuple]:
    with (RAIZ / "datos" / "hospitales.csv").open(encoding="utf-8") as archivo:
        for f in csv.DictReader(archivo):
            yield (f["codigo_reps"], f["nombre"], f["municipio"], f["nivel"] or None, f["camas"],
                   f["publico"] == "si", f["osm"], ewkb(Point(float(f["lon"]), float(f["lat"]))))


def vias() -> Iterator[tuple]:
    if not (recorte := CRUDO / "valle.osm.pbf").exists():
        recortar(CRUDO / "colombia.osm.pbf", recorte)
    for i, (camino, nodos, puntos) in enumerate(partir(leer_osm(recorte)), 1):
        yield (i, nodos[0], nodos[-1], camino.clase, camino.nombre, camino.puente, camino.sentido,
               camino.velocidad, ewkb(LineString(puntos)))


def celdas() -> Iterator[tuple]:
    import rasterio
    from rasterio.windows import from_bounds

    with rasterio.open(CRUDO / "pob_2025.tif") as raster:
        ventana = from_bounds(*MARCO, raster.transform).round_offsets().round_lengths()
        valores = raster.read(1, window=ventana, masked=True).filled(0)
        a_mapa = raster.window_transform(ventana)
        ancho = valores.shape[1]
        for fila, columna in zip(*(valores > 0).nonzero()):
            x, y = a_mapa * (columna + 0.5, fila + 0.5)
            yield int(fila) * ancho + int(columna), float(valores[fila, columna]), ewkb(Point(x, y))


def crear_tablas(con: psycopg.Connection) -> None:
    """Borra lo que hubiera y deja el esquema vacío, con las tablas «crudo_» donde llegan los archivos."""
    correr_sql(con, "01_esquema.sql")
    con.execute("""
        create unlogged table crudo_municipio (codigo text, nombre text, geom geometry);
        create unlogged table crudo_mancha (evento_id smallint, permanente boolean, geom geometry);
        create unlogged table crudo_sede (codigo text, nombre text, municipio text, rural boolean, oficial boolean, geom geometry);
        create unlogged table crudo_contraste (codigo text, geom geometry);
        create unlogged table crudo_hospital (codigo text, nombre text, municipio text, nivel smallint, camas int,
          publico boolean, osm text, geom geometry);
        create unlogged table crudo_via (id bigint, origen bigint, destino bigint, clase text, nombre text,
          puente boolean, sentido smallint, velocidad real, geom geometry);
        create unlogged table crudo_celda (id bigint, habitantes real, geom geometry);
    """)
    con.cursor().executemany(
        "insert into evento values (%s, %s, %s, %s, %s)", [(e.id, e.nombre, e.desde, e.hasta, e.capa) for e in EVENTOS]
    )


def cargar() -> None:
    con = conectar()
    crear_tablas(con)
    copiar(con, "crudo_municipio", municipios())
    copiar(con, "crudo_mancha", manchas())
    copiar(con, "crudo_sede", sedes())
    copiar(con, "crudo_contraste", sedes_gobernacion())
    copiar(con, "crudo_hospital", hospitales())
    copiar(con, "crudo_via", vias())
    copiar(con, "crudo_celda", celdas())
