"""Un valle de juguete donde todo se puede calcular a mano.

Son dos municipios de 10 x 10 km, uno al lado del otro. Por el primero baja un río de 200 metros de ancho:

    y (km)
    10 +--------------------+--------------------+
     8 |  4------------------5                   |   vía larga, seca
     6 |       ~~~~~~~~     |                    |   hasta aquí llegó el agua en 2011
       |       ~~~~~~~~     |                    |
     1 |  1--2-~~8~~~~~-----3 H                  |   vía corta, se moja
     0 +--------------------+--------------------+
       0       4  5  6      10                   20  x (km)

En 1988 el agua solo cubrió la orilla oriental del río hasta los 2 km.
"""

import os

import pytest

# El primer paso del análisis borra el esquema «creciente». Las pruebas nunca deben tocar una base con
# datos de verdad: usan la suya, y sin ella ni siquiera se conectan.
PRUEBAS = os.environ.get("CRECIENTE_PRUEBAS")
os.environ["CRECIENTE_BASE"] = PRUEBAS or "postgresql://nadie@localhost:1/no_hay"

ORIGEN = (4_650_000, 2_010_000)
ARRIBA, ABAJO = "76001", "76002"

MUNICIPIOS = [(ARRIBA, "Arriba", (0, 0, 10_000, 10_000)), (ABAJO, "Abajo", (10_000, 0, 20_000, 10_000))]
MANCHAS = [
    (None, True, (4_900, -500, 5_100, 10_500)),  # el río: agua permanente
    (3, False, (4_000, 0, 6_000, 6_000)),  # 2011, dibujada con río y todo, como hace el IDEAM
    (1, False, (4_900, 0, 6_000, 2_000)),  # 1988
]
NODOS = {
    1: (1_000, 1_000), 2: (3_500, 1_000), 8: (4_500, 1_000), 3: (9_000, 1_000), 4: (1_000, 8_000), 5: (9_000, 8_000),
    10: (3_000, 5_970), 11: (7_000, 5_970),  # roza el agua a 30 metros del borde
    12: (3_500, 3_000), 13: (7_000, 3_000),  # un puente
}
VIAS = [  # id, origen, destino, puente, sentido
    (1, 1, 2, False, 0), (2, 2, 8, False, 0), (3, 8, 3, False, 0), (4, 1, 4, False, 0), (5, 4, 5, False, 0), (6, 5, 3, False, 0),
    (7, 10, 11, False, 0), (8, 12, 13, True, 0),
]
CELDAS = [
    (1, 100, (1_000, 1_100)),  # vive en la orilla occidental: tiene que dar la vuelta
    (2, 50, (4_500, 1_100)),  # vive en la tierra que se inunda: se queda sin camino
    (3, 200, (8_950, 1_000)),  # vive al lado del hospital
    (4, 10, (15_000, 5_000)),  # vive en Abajo, donde no hay vías
]
SEDES = [("A", "Escuela de la orilla", (4_500, 500)), ("B", "Escuela del alto", (9_000, 2_000))]
CONTRASTE = [("A", (4_600, 500)), ("B", (9_000, 5_000))]


def caja(x1, y1, x2, y2) -> str:
    x, y = ORIGEN
    return f"st_transform(st_makeenvelope({x + x1}, {y + y1}, {x + x2}, {y + y2}, 9377), 4326)"


def punto(xy) -> str:
    return f"st_transform(st_setsrid(st_point({ORIGEN[0] + xy[0]}, {ORIGEN[1] + xy[1]}), 9377), 4326)"


def linea(a, b) -> str:
    return f"st_makeline({punto(NODOS[a])}, {punto(NODOS[b])})"


@pytest.fixture(scope="session")
def valle():
    """La base con el valle de juguete ya analizado, con los mismos .sql que el de verdad."""
    if not PRUEBAS:
        pytest.skip("Falta CRECIENTE_PRUEBAS con una base vacía de PostGIS y pgRouting")
    from creciente.__main__ import analizar
    from creciente.base import conectar
    from creciente.cargar import crear_tablas

    con = conectar()
    crear_tablas(con)
    # El 1:1 en grados no es una línea recta en metros, así que las figuras grandes van con más vértices.
    for codigo, nombre, c in MUNICIPIOS:
        con.execute(f"insert into crudo_municipio values (%s, %s, {caja(*c)})", (codigo, nombre))
    for evento, permanente, c in MANCHAS:
        con.execute(f"insert into crudo_mancha values (%s, %s, {caja(*c)})", (evento, permanente))
    for i, origen, destino, puente, sentido in VIAS:
        con.execute(f"insert into crudo_via values (%s, %s, %s, 'primary', null, %s, %s, 60, {linea(origen, destino)})",
                    (i, origen, destino, puente, sentido))
    for i, habitantes, xy in CELDAS:
        con.execute(f"insert into crudo_celda values (%s, %s, {punto(xy)})", (i, habitantes))
    for codigo, nombre, xy in SEDES:
        con.execute(f"insert into crudo_sede values (%s, %s, %s, true, true, {punto(xy)})", (codigo, nombre, ARRIBA))
    for codigo, xy in CONTRASTE:
        con.execute(f"insert into crudo_contraste values (%s, {punto(xy)})", (codigo,))
    con.execute(f"insert into crudo_hospital values ('H', 'Hospital de Arriba', %s, 1, 20, true, 'n1', {punto((9_000, 1_050))})", (ARRIBA,))
    analizar()
    yield con
    con.close()


@pytest.fixture(scope="session")
def en_grados(valle):
    def pasar(x, y):
        return valle.execute(f"select st_x(g), st_y(g) from (select {punto((x, y))} as g) t").fetchone()

    return pasar
