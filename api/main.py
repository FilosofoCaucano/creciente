"""API de Creciente. Las colecciones siguen el estilo de OGC API - Features, así que QGIS las abre directo."""

import os
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

BASE = os.environ.get("CRECIENTE_BASE", "postgresql://creciente:creciente@localhost:5432/creciente")
ESCENARIO = 3

# id: (título, tabla, llave, columnas). Es la lista cerrada de lo que se puede pedir.
COLECCIONES = {
    "municipios": ("Municipios del Valle del Cauca (DANE, 2024)", "municipio", "codigo", "codigo, nombre, round(hectareas) as hectareas"),
    "recurrencia": ("Veces que se inundó cada pedazo de tierra (IDEAM)", "recurrencia", "id", "id, veces, eventos"),
    "sedes": ("Sedes educativas (DANE)", "sede", "codigo", "codigo, nombre, municipio, rural, oficial, confirmada"),
    "hospitales": ("Hospitales y clínicas con urgencias (REPS y OpenStreetMap)", "hospital", "codigo",
                   "codigo, nombre, municipio, nivel, camas, publico"),
}


@asynccontextmanager
async def ciclo(app: FastAPI) -> AsyncIterator[None]:
    with ConnectionPool(BASE, min_size=1, max_size=8, kwargs={
        "options": "-c search_path=creciente,public -c statement_timeout=8000", "row_factory": dict_row,
    }) as fondo:
        app.state.fondo = fondo
        yield


app = FastAPI(title="Creciente", version="1.0.0", lifespan=ciclo,
              description="Hasta dónde llegó el agua en el Valle del Cauca, y a quién le cierra el camino.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])


def conexion(request: Request) -> Iterator[Connection]:
    with request.app.state.fondo.connection() as con:
        yield con


Con = Annotated[Connection, Depends(conexion)]
Lon = Annotated[float, Query(ge=-80, le=-66, description="Longitud en grados")]
Lat = Annotated[float, Query(ge=-5, le=14, description="Latitud en grados")]


def uno(con: Connection, consulta: str, datos: tuple = ()) -> dict | None:
    return con.execute(consulta, datos).fetchone()


@app.get("/salud")
def salud(con: Con) -> dict:
    return {"municipios": (uno(con, "select count(*) as n from municipio"))["n"]}


@app.get("/")
def portada(request: Request) -> dict:
    base = str(request.base_url)
    return {"title": "Creciente", "links": [
        {"rel": "self", "type": "application/json", "href": base},
        {"rel": "service-desc", "type": "application/vnd.oai.openapi+json;version=3.0", "href": f"{base}openapi.json"},
        {"rel": "service-doc", "type": "text/html", "href": f"{base}docs"},
        {"rel": "conformance", "type": "application/json", "href": f"{base}conformance"},
        {"rel": "data", "type": "application/json", "href": f"{base}collections"}]}


@app.get("/conformance")
def conformidad() -> dict:
    norma = "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf"
    return {"conformsTo": [f"{norma}/core", f"{norma}/geojson"]}


def ficha(base: str, clave: str) -> dict:
    return {"id": clave, "title": COLECCIONES[clave][0], "itemType": "feature",
            "extent": {"spatial": {"bbox": [[-77.55, 3.05, -75.7, 5.05]]}},
            "links": [{"rel": "items", "type": "application/geo+json", "href": f"{base}collections/{clave}/items"}]}


def buscar(clave: str) -> tuple[str, str, str, str]:
    if clave not in COLECCIONES:
        raise HTTPException(404, f"No existe la colección «{clave}». Hay: {', '.join(COLECCIONES)}")
    return COLECCIONES[clave]


@app.get("/collections")
def colecciones(request: Request) -> dict:
    return {"links": [], "collections": [ficha(str(request.base_url), c) for c in COLECCIONES]}


@app.get("/collections/{clave}")
def coleccion(clave: str, request: Request) -> dict:
    buscar(clave)
    return ficha(str(request.base_url), clave)


@app.get("/collections/{clave}/items")
def elementos(
    clave: str, request: Request, con: Con,
    bbox: Annotated[str | None, Query(description="oeste,sur,este,norte en grados", examples=["-76.3,4.0,-76.1,4.2"])] = None,
    limit: Annotated[int, Query(ge=1, le=2000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict:
    _, tabla, llave, columnas = buscar(clave)
    filtro, datos = "true", []
    if bbox:
        try:
            caja = [float(x) for x in bbox.split(",")]
        except ValueError:
            caja = []
        if len(caja) != 4 or caja[0] >= caja[2] or caja[1] >= caja[3]:
            raise HTTPException(400, "bbox son cuatro números: oeste,sur,este,norte")
        filtro = "st_intersects(geom, st_transform(st_makeenvelope(%s, %s, %s, %s, 4326), 9377))"
        datos = caja
    # tabla, llave y columnas salen de COLECCIONES, nunca de quien pregunta.
    total = (uno(con, f"select count(*) as n from {tabla} where {filtro}", tuple(datos)))["n"]
    filas = con.execute(
        f"select st_asgeojson(t, 'geom', 6, id_column => %s)::jsonb as f from ("
        f" select {columnas}, st_transform(geom, 4326) as geom from {tabla} where {filtro} order by {llave} limit %s offset %s) t",
        (llave, *datos, limit, offset)).fetchall()
    enlaces = [{"rel": "self", "type": "application/geo+json", "href": str(request.url)}]
    if offset + len(filas) < total:
        siguiente = request.url.include_query_params(offset=offset + limit)
        enlaces.append({"rel": "next", "type": "application/geo+json", "href": str(siguiente)})
    return {"type": "FeatureCollection", "features": [f["f"] for f in filas],
            "numberMatched": total, "numberReturned": len(filas), "links": enlaces}


@app.get("/punto")
def punto(lon: Lon, lat: Lat, con: Con) -> dict:
    """¿Llegó el agua aquí? ¿A cuántos minutos queda urgencias, y con el agua de 2011?"""
    respuesta = (uno(con, "select consultar_punto(%s, %s) as r", (lon, lat)))["r"]
    if respuesta["municipio"] is None:
        raise HTTPException(404, "Ese punto queda fuera del Valle del Cauca")
    return respuesta


@app.get("/ruta")
def ruta(lon: Lon, lat: Lat, con: Con,
         agua: Annotated[bool, Query(description="Con las vías que cerraría el agua de 2011")] = False) -> dict:
    """El camino al hospital con urgencias más cercano, como GeoJSON."""
    respuesta = (uno(con, "select trazar_ruta(%s, %s, %s) as r", (lon, lat, ESCENARIO if agua else 0)))["r"]
    if respuesta is None:
        raise HTTPException(404, "No hay camino en carro desde ese punto")
    return respuesta


@app.get("/teselas/{z}/{x}/{y}.mvt", response_class=Response)
def teselas(z: int, x: int, y: int, con: Con) -> Response:
    if not (0 <= z <= 18 and 0 <= x < 2**z and 0 <= y < 2**z):
        raise HTTPException(400, "Esa tesela no existe")
    datos = (uno(con, "select tesela(%s, %s, %s) as t", (z, x, y)))["t"]
    return Response(bytes(datos), media_type="application/vnd.mapbox-vector-tile", headers={"cache-control": "public, max-age=86400"})
