"""Saca de PostGIS lo que usa la página: teselas vectoriales, cifras y la red para trazar rutas."""

import gzip
import json
import struct
from pathlib import Path

import numpy as np
import psycopg

from .base import conectar
from .config import CRUDO, ESCENARIO, EVENTOS, MARGEN, RAIZ

SALIDA = RAIZ / "web" / "datos"

# capa: (zoom mínimo, consulta). La geometría sale en grados, que es lo que piden las teselas.
CAPAS = {
    "agua": (6, """
        select veces, array_to_string(eventos, '') as eventos, st_transform(geom, 4326) as geom from recurrencia"""),
    "vias": (8, f"""
        select v.clase, v.nombre, st_transform(v.geom, 4326) as geom
        from via v join vias_cerradas({ESCENARIO}, {MARGEN}) c on c = v.id"""),
    "gente": (7, """
        select round(habitantes)::int as habitantes, round(normal::numeric, 1)::float as normal,
               round(demora::numeric, 1)::float as demora, round(sin_camino::numeric, 2)::float as sin_camino,
               st_transform(geom, 4326) as geom
        from hexagono where habitantes >= 1"""),
    "sedes": (8, """
        select s.nombre, m.nombre as municipio, s.rural, s.oficial, coalesce(s.confirmada, false) as confirmada,
               coalesce((select string_agg(distinct a.evento_id::text, '') from mancha a
                         where st_intersects(a.geom, s.geom)), '') as eventos,
               st_transform(s.geom, 4326) as geom
        from sede s join municipio m on m.codigo = s.municipio"""),
    "hospitales": (6, """
        select h.nombre, m.nombre as municipio, h.nivel, h.camas, h.publico, st_transform(h.geom, 4326) as geom
        from hospital h join municipio m on m.codigo = h.municipio"""),
    "municipios": (6, "select codigo, nombre, st_transform(st_simplifypreservetopology(geom, 10), 4326) as geom from municipio"),
}
ZOOM_MAXIMO = 13


def exportar_capas(con: psycopg.Connection, geopaquete: Path) -> None:
    """Escribe las capas en un GeoPackage. Es también el archivo que abre el proyecto de QGIS."""
    from osgeo import gdal

    gdal.UseExceptions()
    geopaquete.unlink(missing_ok=True)
    for nombre, (_, consulta) in CAPAS.items():
        texto = "\n".join(f for (f,) in con.execute(f"select st_asgeojson(t, 'geom', 6) from ({consulta}) t"))
        memoria = f"/vsimem/{nombre}.geojsonl"
        gdal.FileFromMemBuffer(memoria, texto.encode())
        gdal.VectorTranslate(str(geopaquete), memoria, options=gdal.VectorTranslateOptions(
            format="GPKG", layerName=nombre, accessMode="update" if geopaquete.exists() else None,
            geometryType="PROMOTE_TO_MULTI" if nombre in ("agua", "municipios") else None))
        gdal.Unlink(memoria)
        print("capa", nombre, texto.count("\n") + 1)


def exportar_teselas(geopaquete: Path, destino: Path) -> None:
    from osgeo import gdal

    destino.unlink(missing_ok=True)
    conf = {n: {"target_name": n, "minzoom": z, "maxzoom": ZOOM_MAXIMO} for n, (z, _) in CAPAS.items()}
    gdal.VectorTranslate(str(destino), str(geopaquete), options=gdal.VectorTranslateOptions(
        format="PMTiles", datasetCreationOptions=[
            "NAME=Creciente", "MINZOOM=6", f"MAXZOOM={ZOOM_MAXIMO}", "MAX_SIZE=900000", "MAX_FEATURES=300000",
            f"CONF={json.dumps(conf)}"]))
    print("teselas", round(destino.stat().st_size / 1e6, 1), "MB")


def exportar_cifras(con: psycopg.Connection, destino: Path) -> None:
    def filas(consulta: str) -> list[dict]:
        cursor = con.execute(consulta)
        columnas = [c.name for c in cursor.description]
        return [dict(zip(columnas, f)) for f in cursor]

    municipios = {f["codigo"]: f for f in filas("""
        select m.codigo, m.nombre, round(d.habitantes)::int as habitantes,
               round(d.minutos_normal::numeric, 1)::float as minutos, round(d.mas_de_una_hora)::int as mas_de_una_hora,
               round(coalesce(d.lejos_de_via, 0))::int as lejos_de_via, round(d.sin_camino)::int as sin_camino,
               round(d.demora_5)::int as demora_5, round(d.demora_15)::int as demora_15,
               (select count(*)::int from sede s where s.municipio = m.codigo) as sedes,
               array[st_xmin(c.b), st_ymin(c.b), st_xmax(c.b), st_ymax(c.b)] as caja
        from municipio m join demora d on d.municipio = m.codigo,
             lateral (select st_transform(m.geom, 4326)::box2d as b) c
        order by m.nombre""")}
    for m in municipios.values():
        m["caja"] = [round(x, 4) for x in m["caja"]]
        m["eventos"] = {}
    for f in filas("""select evento_id, municipio, round(hectareas)::int as ha, round(habitantes)::int as gente,
                             sedes::int as sedes, round(km_vias)::int as km from exposicion order by 1"""):
        municipios[f.pop("municipio")]["eventos"][f.pop("evento_id")] = f
    for f in filas("""select municipio, round(hectareas)::int as ha, round(repetidas)::int as repetidas,
                             round(habitantes)::int as gente, sedes::int as sedes from alguna_vez"""):
        municipios[f.pop("municipio")]["eventos"][0] = f
    totales = {f.pop("evento_id"): f for f in filas("""
        select evento_id, round(sum(hectareas))::int as ha, round(sum(habitantes))::int as gente,
               sum(sedes)::int as sedes, round(sum(km_vias))::int as km from exposicion group by 1 order by 1""")}
    destino.write_text(json.dumps({
        "eventos": [{"id": e.id, "nombre": e.nombre} for e in EVENTOS],
        "escenario": ESCENARIO, "margen": MARGEN, "totales": totales,
        "sensibilidad": filas("""select margen::int, round(sin_camino)::int as sin_camino, round(demora_5)::int as demora_5,
                                        round(demora_15)::int as demora_15 from sensibilidad order by 1"""),
        "borde": filas("select margen, round(habitantes)::int as gente, sedes::int as sedes from exposicion_margen order by 1"),
        "municipios": list(municipios.values()),
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def zigzag(valores: np.ndarray) -> np.ndarray:
    """Enteros con signo a enteros sin signo, para que los números chicos ocupen pocos bytes."""
    return ((valores << 1) ^ (valores >> 63)).astype(np.uint64)


def varints(valores: np.ndarray) -> bytes:
    salida = bytearray()
    for v in valores.tolist():
        while v >= 0x80:
            salida.append(v & 0x7F | 0x80)
            v >>= 7
        salida.append(v)
    return bytes(salida)


def exportar_red(con: psycopg.Connection, destino: Path) -> None:
    """Guarda, para cada cruce, por dónde seguir hacia el hospital. Con eso la página traza la ruta sola.

    El archivo trae los cruces ordenados, y para cada escenario el siguiente cruce, los minutos y la
    forma simplificada del tramo. Pesa pocos megas y evita tener un servidor encendido.
    """
    from .rutas import arbol, aristas_abiertas, hospitales_en_la_red

    hospitales = hospitales_en_la_red(con)
    codigos = [c for (c,) in con.execute("select codigo from hospital order by codigo")]
    arboles = [arbol(aristas_abiertas(con, e), hospitales) for e in (None, ESCENARIO)]
    # Solo los cruces del departamento y los que hacen falta para llegar desde ellos.
    hacen_falta = {n for (n,) in con.execute(
        "select distinct n.id from nodo n join municipio_pedazo p on st_intersects(p.geom, n.geom)")}
    pendientes = list(hacen_falta)
    while pendientes:
        n = pendientes.pop()
        for a in arboles:
            if n in a and a[n][0] not in hacen_falta:
                hacen_falta.add(a[n][0])
                pendientes.append(a[n][0])
    puntos = {n: (x, y) for n, x, y in con.execute("""
        select id, round(st_x(g) * 1e5)::int, round(st_y(g) * 1e5)::int
        from (select id, st_transform(geom, 4326) as g from nodo) t""") if n in hacen_falta}
    orden = sorted(puntos, key=lambda n: (puntos[n][1] // 500, puntos[n][0], n))
    indice = {n: i for i, n in enumerate(orden)}

    xy = np.array([puntos[n] for n in orden], dtype=np.int64)
    partes = [varints(zigzag(np.diff(xy[:, k], prepend=0))) for k in (0, 1)]
    formas = {(o, d): g for o, d, g in con.execute("""
        select distinct on (origen, destino) origen, destino, g from (
          select id, origen, destino, minutos, geom from via
          union all select id, destino, origen, minutos, st_reverse(geom) from via where sentido = 0) v,
        lateral (select st_asgeojson(st_transform(st_simplify(geom, 12), 4326), 5)::json -> 'coordinates' as g) f
        order by origen, destino, minutos, id""")}
    vistas: dict[tuple[int, int], int] = {}
    for a in arboles:
        siguiente, decimas, fuente = [], [], []
        for i, n in enumerate(orden):
            if n not in a:
                siguiente.append(0), decimas.append(0), fuente.append(0)
                continue
            sigue, minutos, codigo = a[n]
            # 0 = no hay camino, 1 = aquí está el hospital; lo demás es la distancia en la lista.
            siguiente.append(1 if sigue == n else 2 + int(zigzag(np.int64(indice[sigue] - i))))
            decimas.append(round(minutos * 10))
            fuente.append(codigos.index(codigo))
            if sigue != n:
                vistas.setdefault((i, indice[sigue]), len(vistas))
        partes += [varints(np.array(x, dtype=np.uint64)) for x in (siguiente, decimas, fuente)]
    numeros: list[int] = []
    for i, j in sorted(vistas):
        medio = [(round(x * 1e5), round(y * 1e5)) for x, y in formas[orden[i], orden[j]][1:-1]]
        numeros.append(len(medio))
        x, y = xy[i]
        for px, py in medio:
            numeros += [int(zigzag(np.int64(px - x))), int(zigzag(np.int64(py - y)))]
            x, y = px, py
    partes.append(varints(np.array(numeros, dtype=np.uint64)))
    nombres = {f[0]: f[1:] for f in con.execute("""
        select h.codigo, h.nombre, m.nombre, st_x(g), st_y(g) from hospital h join municipio m on m.codigo = h.municipio,
        lateral (select st_transform(h.geom, 4326) as g) t""")}
    cabeza = json.dumps({
        "cruces": len(orden), "tramos": len(vistas), "partes": [len(p) for p in partes],
        "hospitales": [[nombres[c][0], nombres[c][1], round(nombres[c][2], 5), round(nombres[c][3], 5)] for c in codigos],
    }, ensure_ascii=False).encode()
    crudo = struct.pack("<I", len(cabeza)) + cabeza + b"".join(partes)
    destino.write_bytes(gzip.compress(crudo, 9, mtime=0))
    print("red", len(orden), "cruces,", round(destino.stat().st_size / 1e6, 2), "MB")


def exportar() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    con = conectar()
    geopaquete = CRUDO / "creciente.gpkg"
    exportar_capas(con, geopaquete)
    exportar_teselas(geopaquete, SALIDA / "creciente.pmtiles")
    exportar_cifras(con, SALIDA / "cifras.json")
    exportar_red(con, SALIDA / "red.bin.gz")
