"""Convierte OpenStreetMap en una red de vías por la que se pueden calcular rutas."""

import subprocess
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from .config import MARCO, VELOCIDAD

SIN_PAVIMENTO = {"unpaved", "gravel", "fine_gravel", "dirt", "ground", "earth", "mud", "sand", "compacted", "grass", "rock"}
CERRADAS = {"no", "private"}
SERVICIO_INTERNO = {"parking_aisle", "driveway", "drive-through"}


@dataclass
class Camino:
    """Una vía de OpenStreetMap, todavía sin partir en los cruces."""

    clase: str
    nombre: str | None
    puente: bool
    sentido: int  # 0 = doble vía, 1 = solo en el orden de los nodos
    velocidad: float
    nodos: list[int]
    puntos: list[tuple[float, float]]


def leer_camino(etiquetas: dict[str, str], nodos: list[int], puntos: list[tuple[float, float]]) -> Camino | None:
    """Devuelve el camino si un carro puede pasar por él; si no, None."""
    clase = etiquetas.get("highway", "")
    if clase not in VELOCIDAD or len(nodos) < 2:
        return None
    if etiquetas.get("motor_vehicle", etiquetas.get("access")) in CERRADAS:
        return None
    if etiquetas.get("service") in SERVICIO_INTERNO:
        return None
    una = etiquetas.get("oneway", "")
    sentido = 1 if una in ("yes", "1", "true", "-1") or clase == "motorway" else 0
    if etiquetas.get("junction") == "roundabout":
        sentido = 1
    if una == "no":
        sentido = 0
    if una == "-1":
        nodos, puntos = nodos[::-1], puntos[::-1]
    velocidad = float(VELOCIDAD[clase])
    if etiquetas.get("surface") in SIN_PAVIMENTO:
        velocidad = min(velocidad, 20.0)
    puente = etiquetas.get("bridge", "no") != "no" or etiquetas.get("tunnel", "no") not in ("no", "culvert")
    return Camino(clase, etiquetas.get("name") or etiquetas.get("ref"), puente, sentido, velocidad, nodos, puntos)


def partir(caminos: list[Camino]) -> Iterator[tuple[Camino, list[int], list[tuple[float, float]]]]:
    """Parte cada camino en los cruces: un nodo que usan dos caminos, o dos veces el mismo, es un cruce."""
    usos = Counter(n for c in caminos for n in c.nodos)
    for c in caminos:
        inicio = 0
        for i in range(1, len(c.nodos)):
            if usos[c.nodos[i]] > 1 or i == len(c.nodos) - 1:
                if c.nodos[inicio] != c.nodos[i] or i - inicio > 2:
                    yield c, c.nodos[inicio : i + 1], c.puntos[inicio : i + 1]
                inicio = i


def recortar(pais: Path, recorte: Path) -> None:
    """Deja solo las vías del marco, con todos sus nodos. Lo hace osmium-tool, que es mucho más rápido."""
    temporal = recorte.with_name("vias_pais.osm.pbf")
    subprocess.run(["osmium", "tags-filter", "-O", "-o", temporal, pais, "w/highway"], check=True)
    marco = ",".join(map(str, MARCO))
    subprocess.run(["osmium", "extract", "-O", "-s", "complete_ways", "-b", marco, "-o", recorte, temporal], check=True)
    temporal.unlink()


def leer_osm(archivo: Path) -> list[Camino]:
    import osmium

    oeste, sur, este, norte = MARCO
    caminos = []
    lector = osmium.FileProcessor(str(archivo)).with_locations().with_filter(osmium.filter.KeyFilter("highway"))
    for o in lector:
        if not o.is_way():
            continue
        try:
            puntos = [(n.lon, n.lat) for n in o.nodes]
        except osmium.InvalidLocationError:
            continue
        x, y = puntos[0]
        if not (oeste <= x <= este and sur <= y <= norte):
            continue
        if camino := leer_camino(dict(o.tags), [n.ref for n in o.nodes], puntos):
            caminos.append(camino)
    return caminos
