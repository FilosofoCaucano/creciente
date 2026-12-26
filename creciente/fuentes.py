"""Descarga los datos de sus dueños. Si un archivo ya está, no lo vuelve a bajar."""

import json
import time
import zipfile
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from .config import CAPA_AGUA_BASE, CRUDO, DATOS_GOV, DEPARTAMENTO, EVENTOS, IDEAM, MARCO, SISE

ARCHIVOS = {
    "colombia.osm.pbf": "https://download.geofabrik.de/south-america/colombia-latest.osm.pbf",
    "pob_2025.tif": "https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/COL/v1/100m/"
    "constrained/col_pop_2025_CN_100m_R2025A_v1.tif",
    "mpio2024.zip": "https://geoportal.dane.gov.co/descargas/mgn_2024/MGN2024_MPIO_POLITICO.zip",
}
# Sedes oficiales de los 34 municipios que administra la Gobernación. Sirve para contrastar al DANE.
SEDES_GOBERNACION = "di8z-awq3"


def pedir(cliente: httpx.Client, url: str, params: dict, intentos: int = 5) -> dict | list:
    """GET que insiste: el servidor del IDEAM a veces responde una página de error con código 200."""
    for i in range(intentos):
        try:
            r = cliente.get(url, params=params)
            r.raise_for_status()
            datos = r.json()
            if isinstance(datos, dict) and "error" in datos:
                raise ValueError(datos["error"])
            return datos
        except (httpx.HTTPError, ValueError):
            if i == intentos - 1:
                raise
            time.sleep(1.5**i)
    raise AssertionError


def lotes(ids: list[int], n: int) -> Iterator[list[int]]:
    for i in range(0, len(ids), n):
        yield ids[i : i + n]


def bajar_capa(cliente: httpx.Client, capa: int, destino: Path) -> int:
    """Baja una capa de ArcGIS Server alrededor del Valle, en lotes, y comprueba que llegó completa."""
    url = f"{IDEAM}/{capa}/query"
    ids = pedir(cliente, url, {
        "geometry": ",".join(map(str, MARCO)), "geometryType": "esriGeometryEnvelope", "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects", "where": "1=1", "returnIdsOnly": "true", "f": "json",
    })["objectIds"] or []

    def lote(grupo: list[int]) -> list[dict]:
        params = {"objectIds": ",".join(map(str, grupo)), "outFields": "*", "outSR": 4326,
                  "geometryPrecision": 6, "f": "geojson"}
        try:
            return pedir(cliente, url, params, intentos=2)["features"]
        except (httpx.HTTPError, ValueError):
            if len(grupo) == 1:
                # Hay figuras tan grandes que el servidor no alcanza a armarlas. Se piden simplificadas a
                # unos 5 metros: a escala 1:100.000, el ancho de una línea dibujada ya son 20.
                print(f"capa {capa}, figura {grupo[0]}: simplificada a 5 m")
                return pedir(cliente, url, params | {"maxAllowableOffset": 0.00005})["features"]
            mitad = len(grupo) // 2  # el servidor corta las respuestas grandes: se parte el lote
            return lote(grupo[:mitad]) + lote(grupo[mitad:])

    with ThreadPoolExecutor(2) as hilos:
        figuras = [f for grupo in hilos.map(lote, lotes(ids, 40)) for f in grupo]
    if len(figuras) != len(ids):
        raise RuntimeError(f"capa {capa}: el servidor tiene {len(ids)} figuras y llegaron {len(figuras)}")
    destino.write_text(json.dumps({"type": "FeatureCollection", "features": figuras}), encoding="utf-8")
    return len(figuras)


def bajar_sedes(cliente: httpx.Client, destino: Path) -> int:
    """La capa trae correos y teléfonos de las sedes; no hacen falta y no se piden."""
    filas: list[dict] = []
    while True:
        pagina = pedir(cliente, SISE, {
            "where": f"ID_DEPARTA='{DEPARTAMENTO}'", "outFields": "COD_DANE,NOMBRE_INS,ID_MUNICIP,SECTOR,ZONA,ESTADO",
            "outSR": 4326, "resultOffset": len(filas), "resultRecordCount": 1000, "orderByFields": "FID", "f": "json",
        })
        filas += [f["attributes"] | f["geometry"] for f in pagina["features"]]
        if not pagina.get("exceededTransferLimit"):
            break
    destino.write_text(json.dumps(filas, ensure_ascii=False), encoding="utf-8")
    return len(filas)


def bajar_archivo(cliente: httpx.Client, url: str, destino: Path) -> None:
    parcial = destino.with_suffix(destino.suffix + ".parcial")
    with cliente.stream("GET", url) as r, parcial.open("wb") as f:
        r.raise_for_status()
        for trozo in r.iter_bytes(1 << 20):
            f.write(trozo)
    parcial.replace(destino)


def descargar() -> None:
    CRUDO.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=90, follow_redirects=True) as cliente:
        for nombre, url in ARCHIVOS.items():
            if not (destino := CRUDO / nombre).exists():
                print("bajando", nombre)
                bajar_archivo(cliente, url, destino)
        if not (destino := CRUDO / "sedes_gobernacion.json").exists():
            filas = pedir(cliente, f"{DATOS_GOV}/{SEDES_GOBERNACION}.json", {"$limit": 50000})
            destino.write_text(json.dumps(filas, ensure_ascii=False), encoding="utf-8")
        if not (destino := CRUDO / "sedes_dane.json").exists():
            print("sedes del DANE:", bajar_sedes(cliente, destino))
        capas = {f"mancha_{e.id}.geojson": e.capa for e in EVENTOS} | {"agua_base.geojson": CAPA_AGUA_BASE}
        faltan = {n: c for n, c in capas.items() if not (CRUDO / n).exists()}
        with ThreadPoolExecutor(3) as hilos:
            for nombre, n in zip(faltan, hilos.map(lambda x: bajar_capa(cliente, x[1], CRUDO / x[0]), faltan.items())):
                print(nombre, n, "figuras")
    with zipfile.ZipFile(CRUDO / "mpio2024.zip") as z:
        z.extractall(CRUDO / "mpio2024")
