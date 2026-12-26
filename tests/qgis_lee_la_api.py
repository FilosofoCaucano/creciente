"""Abre las colecciones de la API con el proveedor de OGC API - Features de QGIS, como lo haría una persona."""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from qgis.core import QgsApplication, QgsVectorLayer  # noqa: E402

app = QgsApplication([], False)
app.initQgis()
for coleccion, minimo in (("municipios", 42), ("hospitales", 69), ("sedes", 3000)):
    capa = QgsVectorLayer(f"url='{sys.argv[1]}' typename='{coleccion}'", coleccion, "OAPIF")
    if not capa.isValid():
        sys.exit(f"QGIS no pudo abrir «{coleccion}»: {capa.error().summary()}")
    n = sum(1 for _ in capa.getFeatures())
    print(coleccion, n, capa.crs().authid(), [c.name() for c in capa.fields()])
    if n < minimo:
        sys.exit(f"«{coleccion}» trajo {n} elementos y debía traer por lo menos {minimo}")
    del capa  # QGIS se cae si al cerrar todavía queda una capa abierta
app.exitQgis()
