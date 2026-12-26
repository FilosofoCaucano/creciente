"""Lo que hace PostGIS con las manchas de agua."""

import pytest
from conftest import ABAJO, ARRIBA


def test_el_rio_no_cuenta_como_inundacion(valle):
    # 2 km x 6 km son 1.200 hectáreas; el río ocupa 120 de ellas y siempre ha estado ahí.
    hectareas = valle.execute("select hectareas from exposicion where evento_id = 3 and municipio = %s", (ARRIBA,)).fetchone()[0]
    assert hectareas == pytest.approx(1080, abs=1)


def test_recurrencia(valle):
    por_veces = dict(valle.execute("select veces, sum(st_area(geom)) / 10000 from recurrencia group by 1").fetchall())
    assert por_veces == {1: pytest.approx(900, abs=1), 2: pytest.approx(180, abs=1)}
    assert valle.execute("select distinct eventos from recurrencia where veces = 2").fetchall() == [([1, 3],)]


def test_los_pedazos_no_se_montan(valle):
    """Si dos pedazos se pisaran, esa tierra se contaría dos veces."""
    suma, union = valle.execute("select sum(st_area(geom)), st_area(st_union(geom)) from recurrencia").fetchone()
    assert suma == pytest.approx(union, rel=1e-6)


def test_quien_vive_ahi(valle):
    filas = valle.execute("select municipio, habitantes, sedes from exposicion where evento_id = 3 order by 1").fetchall()
    assert filas == [(ARRIBA, 50, 1), (ABAJO, 0, 0)]


def test_alguna_vez(valle):
    hectareas, repetidas, habitantes, sedes = valle.execute(
        "select hectareas, repetidas, habitantes, sedes from alguna_vez where municipio = %s", (ARRIBA,)).fetchone()
    assert (hectareas, repetidas) == (pytest.approx(1080, abs=1), pytest.approx(180, abs=1))
    assert (habitantes, sedes) == (50, 1)


def test_escuela_ubicada_distinto_en_cada_lista(valle):
    assert valle.execute("select codigo, confirmada from sede order by 1").fetchall() == [("A", True), ("B", False)]


def test_km_de_via_sin_contar_el_puente(valle):
    # La vía corta tiene 1.800 metros en el agua (el río no cuenta) y la que roza, otros 1.800.
    km = valle.execute("select km_vias from exposicion where evento_id = 3 and municipio = %s", (ARRIBA,)).fetchone()[0]
    assert km == pytest.approx(3.6, abs=0.02)


def test_sistema_de_coordenadas_oficial(valle):
    """El origen de MAGNA-SIRGAS Origen-Nacional está en 4° N, 73° O, y ahí vale (5.000.000, 2.000.000)."""
    x, y = valle.execute("select st_x(g), st_y(g) from (select st_transform(st_setsrid(st_point(-73, 4), 4686), 9377) as g) t").fetchone()
    assert (x, y) == (pytest.approx(5_000_000, abs=0.001), pytest.approx(2_000_000, abs=0.001))
