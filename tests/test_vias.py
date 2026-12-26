"""Cómo se lee OpenStreetMap."""

from creciente.vias import leer_camino, partir

PUNTOS = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]


def camino(nodos=(1, 2, 3), **etiquetas):
    return leer_camino({"highway": "residential", **etiquetas}, list(nodos), PUNTOS[: len(nodos)])


def test_lo_que_no_es_para_carros():
    assert camino(highway="footway") is None
    assert camino(access="private") is None
    assert camino(highway="service", service="parking_aisle") is None


def test_el_permiso_para_carros_manda_sobre_el_general():
    assert camino(access="private", motor_vehicle="yes") is not None


def test_sentidos():
    assert camino().sentido == 0
    assert camino(oneway="yes").sentido == 1
    assert camino(junction="roundabout").sentido == 1
    al_reves = camino(oneway="-1")
    assert (al_reves.sentido, al_reves.nodos) == (1, [3, 2, 1])


def test_sin_pavimento_se_va_mas_despacio():
    assert camino(surface="gravel").velocidad == 20
    assert camino(highway="track", surface="mud").velocidad == 12  # ya era más lenta


def test_puentes_y_tuneles_no_se_inundan():
    assert camino(bridge="yes").puente and camino(tunnel="yes").puente
    assert not camino(tunnel="culvert").puente  # una alcantarilla debajo de la vía


def test_se_parte_en_los_cruces():
    cruza = leer_camino({"highway": "residential"}, [9, 2, 8], [(1.0, 1.0), (1.0, 0.0), (1.0, -1.0)])
    tramos = [nodos for _, nodos, _ in partir([camino(), cruza])]
    assert tramos == [[1, 2], [2, 3], [9, 2], [2, 8]]
