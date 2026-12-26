"""Qué se analiza y de dónde sale cada dato. Todo lo que se puede cambiar está aquí."""

import os
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = Path(os.environ.get("CRECIENTE_DATOS", RAIZ / "datos" / "crudo"))
BASE = os.environ.get("CRECIENTE_BASE", "postgresql://creciente:creciente@localhost:5432/creciente")

DEPARTAMENTO = "76"  # Valle del Cauca, código DIVIPOLA
# Un poco más grande que el departamento: el camino más corto a veces sale y vuelve a entrar.
MARCO = (-77.7, 2.9, -75.5, 5.2)
# MAGNA-SIRGAS / Origen-Nacional: el sistema de coordenadas oficial de Colombia, en metros.
SRID = 9377

IDEAM = "https://visualizador.ideam.gov.co/gisserver/rest/services/Amenaza_Ambiental/MapServer"
DATOS_GOV = "https://www.datos.gov.co/resource"
# Directorio de sedes del DANE (SISE), en la copia que publicó la Universidad de Manizales.
SISE = (
    "https://services5.arcgis.com/l23kE3b7uPnZIuaB/arcgis/rest/services/"
    "SEDES_EDUCATIVAS_EN_COLOMBIA_POR_DEPARTAMENTO/FeatureServer/0/query"
)


@dataclass(frozen=True)
class Evento:
    """Una temporada de La Niña con la mancha de agua que interpretó el IDEAM desde satélite."""

    id: int
    desde: int
    hasta: int
    capa: int

    @property
    def nombre(self) -> str:
        return str(self.desde) if self.desde == self.hasta else f"{self.desde}-{self.hasta}"


# El IDEAM publicó una segunda versión de 2000, 2011 y 2012. De 1988 la segunda no trae nada aquí.
EVENTOS = (
    Evento(1, 1988, 1988, 6),
    Evento(2, 2000, 2000, 26),
    Evento(3, 2011, 2011, 22),
    Evento(4, 2012, 2012, 27),
    Evento(5, 2016, 2016, 23),
    Evento(6, 2020, 2022, 24),
)
CAPA_AGUA_BASE = 10  # «Línea base 2001»: el agua que está ahí siempre
ESCENARIO = 3  # 2011, el que se usa para cerrar vías

# Velocidad en km/h por tipo de vía de OpenStreetMap, para viajar en carro sin afán.
VELOCIDAD = {
    "motorway": 80, "motorway_link": 50, "trunk": 65, "trunk_link": 45, "primary": 55, "primary_link": 40,
    "secondary": 45, "secondary_link": 35, "tertiary": 35, "tertiary_link": 30, "unclassified": 25,
    "residential": 22, "living_street": 12, "service": 12, "road": 20, "track": 12,
}
# Medio milímetro en un mapa 1:100.000 son 50 metros en el terreno. Una vía se da por cerrada solo si
# entra en el agua más que ese margen. docs/metodo.md muestra qué pasa con otros valores.
MARGEN = 50
MARGENES = (0, 25, 50, 75, 100, 150)
