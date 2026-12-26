"""Minutos desde cada cruce de la red hasta el hospital con urgencias más cercano.

Se hace con scipy y no con pgr_drivingDistance: con los 217 mil cruces del Valle, pgRouting pasaba de
un minuto y aquí tarda menos de un segundo. tests/test_rutas.py comprueba que los dos dan lo mismo.
"""

from collections.abc import Iterable

import numpy as np
import psycopg
from scipy.sparse import coo_array
from scipy.sparse.csgraph import dijkstra

from .base import copiar
from .config import MARGEN

Arista = tuple[int, int, float, int]  # origen, destino, minutos, sentido (1 = solo de ida)


def arbol(aristas: Iterable[Arista], hospitales: dict[int, str]) -> dict[int, tuple[int, float, str]]:
    """Para cada nodo con camino: el siguiente nodo hacia el hospital más cercano, los minutos y cuál es.

    Recorre la red al revés, desde todos los hospitales a la vez. Por eso cada vía se anota de su
    destino a su origen, y una de un solo sentido no tiene regreso.
    """
    aristas = list(aristas)
    desde = np.array([d for _, d, _, _ in aristas] + [o for o, _, _, s in aristas if s == 0], dtype=np.int64)
    hasta = np.array([o for o, _, _, _ in aristas] + [d for _, d, _, s in aristas if s == 0], dtype=np.int64)
    costo = np.array([m for _, _, m, _ in aristas] + [m for _, _, m, s in aristas if s == 0])
    nodos, indices = np.unique(np.concatenate([desde, hasta]), return_inverse=True)
    fila, columna = np.split(indices, 2)

    # scipy suma las repetidas; entre dos calles paralelas hay que quedarse con la más rápida.
    orden = np.lexsort((costo, columna, fila))
    fila, columna, costo = fila[orden], columna[orden], costo[orden]
    primera = np.r_[True, (np.diff(fila) != 0) | (np.diff(columna) != 0)]
    red = coo_array((costo[primera], (fila[primera], columna[primera])), shape=(len(nodos),) * 2).tocsr()

    posicion = {n: i for i, n in enumerate(nodos.tolist())}
    salidas = [posicion[n] for n in hospitales if n in posicion]
    if not salidas:
        return {}
    minutos, previo, fuente = dijkstra(red, indices=salidas, min_only=True, return_predecessors=True)
    return {
        int(nodos[i]): (int(nodos[previo[i]]) if previo[i] >= 0 else int(nodos[i]), float(minutos[i]),
                        hospitales[int(nodos[fuente[i]])])
        for i in np.flatnonzero(np.isfinite(minutos))
    }


def mas_cercano(aristas: Iterable[Arista], hospitales: dict[int, str]) -> dict[int, tuple[float, str]]:
    """Minutos hasta el hospital más cercano y cuál es, sin el camino."""
    return {nodo: (minutos, codigo) for nodo, (_, minutos, codigo) in arbol(aristas, hospitales).items()}


def aristas_abiertas(con: psycopg.Connection, evento: int | None, margen: float = MARGEN) -> list[Arista]:
    """Las vías por las que se puede pasar en un día normal (None) o con el agua de un evento."""
    if evento is None:
        return con.execute("select origen, destino, minutos, sentido from via order by id").fetchall()
    return con.execute(
        """with cerrada as (select id from vias_cerradas(%s, %s) as id)
           select origen, destino, minutos, sentido from via v
           where not exists (select 1 from cerrada c where c.id = v.id) order by v.id""",
        (evento, margen),
    ).fetchall()


def hospitales_en_la_red(con: psycopg.Connection) -> dict[int, str]:
    return dict(con.execute("select nodo, min(codigo) from llegada group by 1 order by 1").fetchall())


def calcular_acceso(con: psycopg.Connection, eventos: Iterable[int]) -> None:
    """Llena la tabla «acceso». El escenario 0 es un día normal; los demás llevan el número del evento."""
    con.execute("truncate acceso")
    hospitales = hospitales_en_la_red(con)
    for evento in (None, *eventos):
        cercano = mas_cercano(aristas_abiertas(con, evento), hospitales)
        copiar(con, "acceso (escenario, nodo_id, minutos, hospital)",
               ((evento or 0, nodo, minutos, codigo) for nodo, (minutos, codigo) in cercano.items()))
    con.execute("analyze acceso")


def medir_sensibilidad(con: psycopg.Connection, evento: int, margenes: Iterable[float]) -> None:
    """Repite el cálculo con otros márgenes: si el resultado cambia mucho, hay que decirlo."""
    hospitales = hospitales_en_la_red(con)
    celdas = con.execute("select nodo_id, habitantes from celda where nodo_id is not null").fetchall()
    normal = mas_cercano(aristas_abiertas(con, None), hospitales)
    con.execute("truncate sensibilidad")
    for margen in margenes:
        con_agua = mas_cercano(aristas_abiertas(con, evento, margen), hospitales)
        sin_camino = demora_5 = demora_15 = 0.0
        for nodo, habitantes in celdas:
            if nodo not in normal:
                continue
            if nodo not in con_agua:
                sin_camino += habitantes
                continue
            extra = con_agua[nodo][0] - normal[nodo][0]
            demora_5 += habitantes if extra >= 5 else 0
            demora_15 += habitantes if extra >= 15 else 0
        con.execute("insert into sensibilidad values (%s, %s, %s, %s)", (margen, sin_camino, demora_5, demora_15))
