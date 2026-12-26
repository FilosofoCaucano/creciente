"""Arma el proyecto de QGIS y su mapa para imprimir, a partir de qgis/creciente.gpkg.

Se corre con el Python de QGIS:  python qgis/hacer_proyecto.py
Deja qgis/creciente.qgz, docs/mapa.pdf y docs/mapa.png. El proyecto se puede abrir y cambiar a mano.
"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from qgis.core import (  # noqa: E402
    Qgis,
    QgsApplication,
    QgsCategorizedSymbolRenderer,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsFillSymbol,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemPage,
    QgsLayoutItemPicture,
    QgsLayoutItemScaleBar,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsLegendStyle,
    QgsLineSymbol,
    QgsMarkerSymbol,
    QgsPalLayerSettings,
    QgsPrintLayout,
    QgsProject,
    QgsReferencedRectangle,
    QgsRendererCategory,
    QgsSingleSymbolRenderer,
    QgsTextBufferSettings,
    QgsTextFormat,
    QgsUnitTypes,
    QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtGui import QColor, QFont, QFontDatabase  # noqa: E402

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
TINTA, SUAVE, PAPEL, TIERRA = "#16233F", "#545B6B", "#F4EFE2", "#EAE2CD"
VECES = {1: "#A9C6F5", 2: "#6FA0EE", 3: "#3B74E4", 4: "#1747D6", 5: "#0C2A86"}
MM = QgsUnitTypes.LayoutUnit.LayoutMillimeters
ESCALA = 750_000


def letra(familia: str, tamano: float, color: str = TINTA, negrita: bool = False, halo: bool = False) -> QgsTextFormat:
    f = QgsTextFormat()
    fuente = QFont(familia)
    fuente.setBold(negrita)
    f.setFont(fuente)
    f.setSize(tamano)
    f.setColor(QColor(color))
    if halo:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(0.7)
        b.setColor(QColor(PAPEL))
        f.setBuffer(b)
    return f


def capa(nombre: str, titulo: str, simbolo=None, filtro: str = "") -> QgsVectorLayer:
    c = QgsVectorLayer(f"{AQUI / 'creciente.gpkg'}|layername={nombre}", titulo, "ogr")
    if not c.isValid():
        sys.exit(f"No se pudo abrir la capa «{nombre}». ¿Está qgis/creciente.gpkg?")
    if filtro:
        c.setSubsetString(filtro)
    if simbolo:
        c.setRenderer(QgsSingleSymbolRenderer(simbolo))
    return c


def rotular(c: QgsVectorLayer, campo: str, formato: QgsTextFormat, expresion: bool = False) -> None:
    r = QgsPalLayerSettings()
    r.fieldName, r.isExpression = campo, expresion
    r.setFormat(formato)
    r.centroidInside = r.fitInPolygonOnly = False
    c.setLabeling(QgsVectorLayerSimpleLabeling(r))
    c.setLabelsEnabled(True)


def armar(letra_titulo: str, letra_texto: str) -> QgsProject:
    proyecto = QgsProject.instance()
    proyecto.clear()
    proyecto.setTitle("Creciente: donde ya llegó el agua en el Valle del Cauca")
    proyecto.setCrs(QgsCoordinateReferenceSystem("EPSG:9377"))
    proyecto.setFilePathStorage(Qgis.FilePathType.Relative)
    proyecto.setBackgroundColor(QColor("#C9D6DE"))

    municipios = capa("municipios", "Municipio", QgsFillSymbol.createSimple(
        {"color": TIERRA, "outline_color": "#9C937C", "outline_width": "0.15"}))
    rotular(municipios, "replace(replace(\"nombre\", ' De ', ' de '), ' Del ', ' del ')",
            letra(letra_texto, 7.5, halo=True), expresion=True)

    agua = capa("agua", "Veces que se inundó")
    agua.setRenderer(QgsCategorizedSymbolRenderer("veces", [
        QgsRendererCategory(v, QgsFillSymbol.createSimple({"color": color, "outline_color": color, "outline_width": "0.12"}), str(v))
        for v, color in VECES.items()]))

    vias = capa("vias", "Vía cerrada con el agua de 2011", QgsLineSymbol.createSimple(
        {"line_color": "#C9562F", "line_width": "0.25", "capstyle": "round"}))
    sedes = capa("sedes", "Sede educativa donde ya llegó el agua", QgsMarkerSymbol.createSimple(
        {"name": "circle", "color": "#E2B23C", "outline_color": TINTA, "outline_width": "0.12", "size": "1.1"}), "eventos <> ''")
    hospitales = capa("hospitales", "Hospital con urgencias", QgsMarkerSymbol.createSimple(
        {"name": "cross_fill", "color": "#B3261E", "outline_color": "#FFFFFF", "outline_width": "0.1", "size": "3.2"}))

    proyecto.addMapLayers([municipios, agua, vias, sedes, hospitales])
    raiz = proyecto.layerTreeRoot()
    for i, c in enumerate([hospitales, sedes, vias, agua, municipios]):
        nodo = raiz.findLayer(c.id())
        raiz.insertChildNode(i, nodo.clone())
        raiz.removeChildNode(nodo)
    raiz.findLayer(vias.id()).setItemVisibilityChecked(False)  # a esta escala tapan el agua; están para mirar de cerca
    a_metros = QgsCoordinateTransform(municipios.crs(), proyecto.crs(), proyecto)
    caja = a_metros.transformBoundingBox(municipios.extent())
    proyecto.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(caja, proyecto.crs()))
    imprimir(proyecto, [hospitales, sedes, agua, municipios], caja, letra_titulo, letra_texto)
    return proyecto


def imprimir(proyecto, capas, caja, letra_titulo, letra_texto) -> None:
    """Un A3 vertical a escala 1:750.000."""
    cifras = json.loads((RAIZ / "web" / "datos" / "cifras.json").read_text(encoding="utf-8"))
    sin_puerto = [m for m in cifras["municipios"] if m["codigo"] != "76109"]
    hectareas = sum(m["eventos"]["0"]["ha"] for m in sin_puerto)
    repetidas = sum(m["eventos"]["0"]["repetidas"] for m in sin_puerto)

    def miles(n: int) -> str:
        return f"{n:,}".replace(",", ".")

    hoja = QgsPrintLayout(proyecto)
    hoja.initializeDefaults()
    hoja.setName("Mapa A3")
    pagina = hoja.pageCollection().page(0)
    pagina.setPageSize("A3", QgsLayoutItemPage.Orientation.Portrait)
    fondo = QgsFillSymbol.createSimple({"color": PAPEL, "outline_style": "no"})
    pagina.setPageStyleSymbol(fondo)

    def poner(objeto, x, y, ancho, alto):
        hoja.addLayoutItem(objeto)
        objeto.attemptMove(QgsLayoutPoint(x, y, MM))
        objeto.attemptResize(QgsLayoutSize(ancho, alto, MM))
        return objeto

    def texto(contenido, x, y, ancho, alto, formato):
        e = QgsLayoutItemLabel(hoja)
        e.setText(contenido)
        e.setTextFormat(formato)
        return poner(e, x, y, ancho, alto)

    mapa = QgsLayoutItemMap(hoja)
    poner(mapa, 12, 56, 273, 300)
    mapa.setLayers(capas)
    mapa.setKeepLayerSet(True)
    mapa.setCrs(proyecto.crs())
    mapa.setBackgroundColor(QColor(PAPEL))
    mapa.setExtent(caja)
    mapa.setScale(ESCALA)

    texto("Donde ya llegó el agua", 12, 12, 273, 20, letra(letra_titulo, 40))
    texto("Veces que se inundó la tierra del Valle del Cauca en seis temporadas de La Niña: 1988, 2000, 2011, 2012, 2016 y 2020-2022",
          12, 33, 200, 14, letra(letra_texto, 13, SUAVE))
    texto(f"{miles(hectareas)} hectáreas se inundaron al menos una vez, y {miles(repetidas)} dos veces o más. La cuenta no "
          "incluye Buenaventura, donde el satélite también ve la marea.", 12, 62, 78, 40, letra(letra_texto, 11))

    leyenda = QgsLayoutItemLegend(hoja)
    leyenda.setLinkedMap(mapa)
    leyenda.setAutoUpdateModel(False)
    grupo = leyenda.model().rootGroup()
    grupo.removeAllChildren()
    for c in (capas[2], capas[1], capas[0]):  # agua, sedes y hospitales; los municipios se explican solos
        grupo.addLayer(c)
    for estilo, formato in ((Qgis.LegendComponent.Subgroup, letra(letra_texto, 11, negrita=True)),
                            (Qgis.LegendComponent.SymbolLabel, letra(letra_texto, 10.5))):
        s = QgsLegendStyle(leyenda.style(estilo))
        s.setTextFormat(formato)
        leyenda.setStyle(estilo, s)
    leyenda.setBackgroundEnabled(False)
    poner(leyenda, 10, 88, 90, 60)

    barra = QgsLayoutItemScaleBar(hoja)
    barra.setStyle("Line Ticks Up")
    barra.setLinkedMap(mapa)
    barra.setUnits(QgsUnitTypes.DistanceUnit.DistanceKilometers)
    barra.setUnitLabel("km")
    barra.setNumberOfSegmentsLeft(0)
    barra.setNumberOfSegments(2)
    barra.setUnitsPerSegment(20)
    barra.setTextFormat(letra(letra_texto, 10))
    poner(barra, 205, 362, 70, 14)
    texto("Escala 1:750.000", 205, 376, 70, 6, letra(letra_texto, 9, SUAVE))

    norte = QgsLayoutItemPicture(hoja)
    norte.setPicturePath(":/images/north_arrows/layout_default_north_arrow.svg")
    norte.setSvgFillColor(QColor(TINTA))
    norte.setNorthMode(QgsLayoutItemPicture.NorthMode.GridNorth)
    norte.setLinkedMap(mapa)
    poner(norte, 272, 14, 9, 13)

    texto("Fuentes: IDEAM (áreas inundadas), DANE (municipios y sedes educativas), MinSalud REPS y © colaboradores de OpenStreetMap "
          "(hospitales). El agua está interpretada a escala 1:100.000: su borde puede estar corrido unos 50 metros. No es un pronóstico "
          "ni reemplaza los estudios de riesgo.\nMAGNA-SIRGAS / Origen-Nacional (EPSG:9377). Willian David Correa, 2026. "
          "github.com/FilosofoCaucano/creciente", 12, 386, 273, 24, letra(letra_texto, 9, SUAVE))

    proyecto.layoutManager().addLayout(hoja)
    salida = QgsLayoutExporter(hoja)
    pdf, png = QgsLayoutExporter.PdfExportSettings(), QgsLayoutExporter.ImageExportSettings()
    png.dpi = 110
    for hecho, archivo in ((salida.exportToPdf(str(RAIZ / "docs" / "mapa.pdf"), pdf), "mapa.pdf"),
                           (salida.exportToImage(str(RAIZ / "docs" / "mapa.png"), png), "mapa.png")):
        if hecho != QgsLayoutExporter.ExportResult.Success:
            sys.exit(f"No se pudo escribir docs/{archivo}")


if __name__ == "__main__":
    app = QgsApplication([], True)
    app.initQgis()
    app.setFont(QFont("Arial"))
    familias = []
    for archivo in sys.argv[1:3]:  # opcional: las letras de la página, en TTF
        familias += QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(archivo))[:1]
    titulo, cuerpo = familias if len(familias) == 2 else ("Arial Black", "Arial")
    if not armar(titulo, cuerpo).write(str(AQUI / "creciente.qgz")):
        sys.exit("No se pudo guardar el proyecto")
    print("Listo: qgis/creciente.qgz, docs/mapa.pdf y docs/mapa.png")
    app.exitQgis()
