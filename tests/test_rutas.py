"""El camino al hospital: el valle de juguete, y una red al azar resuelta también por pgRouting."""

import random

import pytest
from conftest import ABAJO, ARRIBA

from creciente.rutas import arbol, mas_cercano


def cerradas(con, margen):
    return {v for (v,) in con.execute("select vias_cerradas(3, %s)", (margen,))}


def test_el_puente_sigue_abierto(valle):
    assert 8 not in cerradas(valle, 0)


def test_una_via_que_apenas_roza_el_agua_no_se_cierra(valle):
    assert cerradas(valle, 0) == {2, 3, 7}
    assert cerradas(valle, 50) == {2, 3}


def test_la_vuelta_que_hay_que_dar(valle):
    normal, con_agua = valle.execute("select normal, con_agua from gente where id = 1").fetchone()
    a_pie = 100 / 66.7
    assert normal == pytest.approx(8 + a_pie, abs=0.05)  # 8 km a 60 km/h
    assert con_agua == pytest.approx(22 + a_pie, abs=0.05)  # 7 + 8 + 7 km


def test_a_quien_le_cambia_el_viaje(valle):
    filas = valle.execute("select municipio, lejos_de_via, sin_camino, demora_5, demora_15 from demora order by 1").fetchall()
    assert filas == [(ARRIBA, None, 50, 100, 0), (ABAJO, 10, 0, 0, 0)]


def test_la_sensibilidad_repite_la_misma_cuenta(valle):
    """Un cálculo está en SQL y el otro en Python: con el margen que se publica tienen que coincidir."""
    assert valle.execute("select sin_camino, demora_5, demora_15 from sensibilidad where margen = 50").fetchone() == (50, 100, 0)


def test_una_via_de_un_solo_sentido():
    # El hospital está en 3. De 1 a 3 hay contravía, así que toca pasar por 2.
    aristas = [(3, 1, 1.0, 1), (1, 2, 5.0, 0), (2, 3, 5.0, 0)]
    assert mas_cercano(aristas, {3: "H"}) == {3: (0.0, "H"), 2: (5.0, "H"), 1: (10.0, "H")}


def test_entre_dos_calles_paralelas_se_usa_la_rapida():
    assert mas_cercano([(1, 2, 9.0, 0), (1, 2, 4.0, 0)], {2: "H"})[1] == (4.0, "H")


def test_sin_camino_no_aparece():
    assert 1 not in arbol([(1, 2, 1.0, 0), (3, 4, 1.0, 0)], {4: "H"})


def test_scipy_y_pgrouting_dan_lo_mismo(valle):
    azar = random.Random(1988)
    aristas = [(i, azar.randint(1, 300), azar.randint(1, 300), round(azar.uniform(0.1, 9), 3), azar.randrange(2)) for i in range(700)]
    aristas = [a for a in aristas if a[1] != a[2]]
    hospitales = {7: "A", 150: "B", 288: "C"}
    valle.execute("drop table if exists azar; create table azar (id int, source int, target int, cost float8, reverse_cost float8)")
    with valle.cursor().copy("copy azar from stdin") as copia:
        for i, o, d, m, s in aristas:
            copia.write_row((i, o, d, m, -1 if s else m))
    # pgRouting va de cada nodo a cada hospital; después se escoge el más cercano.
    suyo = dict(valle.execute("""
        select start_vid, min(agg_cost) from pgr_dijkstraCost('select * from creciente.azar',
          (select array_agg(n) from generate_series(1, 300) n), %s::int[], true) group by 1""", (list(hospitales),)).fetchall())
    valle.execute("drop table azar")
    nuestro = {n: m for n, (m, _) in mas_cercano([a[1:] for a in aristas], hospitales).items() if n not in hospitales}
    assert len(nuestro) > 200
    assert nuestro == {n: pytest.approx(m, abs=1e-6) for n, m in suyo.items() if n not in hospitales}
