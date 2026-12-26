"""La API, contra el valle de juguete."""

import math

import pytest


@pytest.fixture(scope="module")
def cliente(valle):
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as c:
        yield c


def test_salud(cliente):
    assert cliente.get("/salud").json() == {"municipios": 2}


def test_un_punto_en_la_orilla(cliente, en_grados):
    lon, lat = en_grados(1_000, 1_100)
    r = cliente.get("/punto", params={"lon": lon, "lat": lat}).json()
    assert r["municipio"]["nombre"] == "Arriba"
    assert r["inundado_en"] == []
    assert r["urgencias"]["normal"]["minutos"] == pytest.approx(9.5, abs=0.1)
    assert r["urgencias"]["con_agua"]["minutos"] == pytest.approx(23.5, abs=0.1)


def test_un_punto_que_se_inundo_dos_veces(cliente, en_grados):
    lon, lat = en_grados(5_500, 1_000)
    assert cliente.get("/punto", params={"lon": lon, "lat": lat}).json()["inundado_en"] == ["1988", "2011"]


def test_un_punto_de_otro_lado(cliente):
    assert cliente.get("/punto?lon=-70&lat=0").status_code == 404
    assert cliente.get("/punto?lon=200&lat=0").status_code == 422


def test_ruta(cliente, en_grados):
    lon, lat = en_grados(1_000, 1_100)
    seca = cliente.get("/ruta", params={"lon": lon, "lat": lat}).json()
    mojada = cliente.get("/ruta", params={"lon": lon, "lat": lat, "agua": True}).json()
    assert seca["geometry"]["type"] == mojada["geometry"]["type"] == "LineString"
    assert len(seca["geometry"]["coordinates"]) == 4  # 1, 2, 8 y 3
    assert mojada["properties"]["minutos"] > seca["properties"]["minutos"] + 13


def test_sin_camino_responde_404(cliente, en_grados):
    lon, lat = en_grados(4_500, 1_100)
    assert cliente.get("/ruta", params={"lon": lon, "lat": lat, "agua": True}).status_code == 404


def test_colecciones(cliente, en_grados):
    assert {c["id"] for c in cliente.get("/collections").json()["collections"]} == {"municipios", "recurrencia", "sedes", "hospitales"}
    todas = cliente.get("/collections/sedes/items").json()
    assert (todas["type"], todas["numberMatched"]) == ("FeatureCollection", 2)
    assert todas["features"][0]["id"] == "A"
    oeste, sur = en_grados(4_000, 0)
    este, norte = en_grados(5_000, 1_000)
    cerca = cliente.get("/collections/sedes/items", params={"bbox": f"{oeste},{sur},{este},{norte}"}).json()
    assert [f["id"] for f in cerca["features"]] == ["A"]


def test_paginas(cliente):
    primera = cliente.get("/collections/sedes/items?limit=1").json()
    siguiente = next(e["href"] for e in primera["links"] if e["rel"] == "next")
    segunda = cliente.get(siguiente).json()
    assert [f["id"] for f in primera["features"] + segunda["features"]] == ["A", "B"]
    assert all(e["rel"] != "next" for e in segunda["links"])


@pytest.mark.parametrize("ruta", ["/collections/pg_user", "/collections/pg_user/items", "/collections/sede;drop table sede/items"])
def test_solo_se_puede_pedir_lo_publicado(cliente, ruta):
    assert cliente.get(ruta).status_code == 404


@pytest.mark.parametrize("bbox", ["1,2", "a,b,c,d", "2,0,1,1", "1' or '1'='1,0,2,3"])
def test_bbox_malo(cliente, bbox):
    assert cliente.get("/collections/sedes/items", params={"bbox": bbox}).status_code == 400


def test_teselas(cliente, en_grados):
    lon, lat = en_grados(5_500, 3_000)
    x = int((lon + 180) / 360 * 4096)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 4096)
    r = cliente.get(f"/teselas/12/{x}/{y}.mvt")
    assert r.headers["content-type"] == "application/vnd.mapbox-vector-tile"
    assert b"agua" in r.content
    assert cliente.get("/teselas/2/9/9.mvt").status_code == 400
