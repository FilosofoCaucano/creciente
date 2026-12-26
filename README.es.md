[![Creciente: una maqueta de un río crecido sobre la carretera, con el hospital al otro lado](docs/cover.jpg)](https://filosofocaucano.github.io/creciente/?lang=es)

# Creciente

**Si el agua vuelve hasta donde ya llegó, ¿qué queda debajo y quién se queda sin camino al hospital?**

**[Abrir el mapa](https://filosofocaucano.github.io/creciente/?lang=es)** · [La historia, con imágenes](https://main.dvp96gnnlun1.amplifyapp.com/proyectos/creciente.html) · [Read it in English](README.md) · [Abrir em português](https://filosofocaucano.github.io/creciente/?lang=pt)

Creciente pone la huella del agua de seis temporadas de La Niña (de 1988 a 2022, según las imágenes de satélite que
interpretó el IDEAM) sobre el Valle del Cauca de hoy: su gente, sus colegios y todas las vías de OpenStreetMap. Después
cierra las vías que quedarían bajo el agua y vuelve a medir cuánto se demora en llegar a urgencias cada celda habitada
de 100 metros.

Con el agua de 2011 en las vías de hoy, unas **89.000 personas** tardarían al menos cinco minutos más o no tendrían por
dónde pasar en carro. El rango honesto va de 43.000 a 98.000, porque el mapa del agua está dibujado a escala 1:100.000 y
el resultado depende de unas pocas vías clave. La página lo dice al lado de la cifra y [el método](docs/metodo.md) trae
la tabla completa.

[![El mapa: la tierra que cubrió el agua en 2011, a lo largo del río Cauca](docs/portada-es.jpg)](https://filosofocaucano.github.io/creciente/?lang=es)

Toca cualquier punto del mapa para ver en qué años le llegó el agua y comparar el camino de siempre con el otro:

[![Un punto cerca de Cartago: el camino de siempre a Ansermanuevo queda bajo el agua y toca ir a Cartago](docs/ruta-es.jpg)](https://filosofocaucano.github.io/creciente/?lang=es&vista=viaje&punto=-75.96500,4.73800)

<a href="docs/mapa.pdf"><img src="docs/mapa.png" width="300" align="right" alt="Mapa A3 hecho en QGIS: cuántas veces se inundó cada pedazo de tierra del Valle del Cauca"></a>

También hay una versión para imprimir: un mapa A3 hecho en QGIS, que se baja como [PDF](docs/mapa.pdf). GitHub Actions
arma el mapa y su proyecto de QGIS con un script, así que el mapa en papel y el de la página usan los mismos datos.

<br clear="right">

## Qué hay adentro

| Carpeta | Qué tiene |
|---|---|
| [`sql/`](sql) | El análisis espacial en PostGIS, en ocho pasos numerados |
| [`creciente/`](creciente) | Python: descarga, convierte OpenStreetMap en una red de vías, busca caminos y exporta |
| [`api/`](api) | FastAPI sobre PostGIS y pgRouting: puntos, rutas, colecciones y teselas vectoriales |
| [`web/`](web) | La página con MapLibre, sin servidor y en tres idiomas |
| [`qgis/`](qgis) | El proyecto de QGIS, con [un mapa A3 para imprimir](docs/mapa.pdf) |
| [`tests/`](tests) | Un valle de juguete donde todo se puede calcular a mano |

## Correrlo

Con Docker, usando la base ya analizada de la [última versión](https://github.com/FilosofoCaucano/creciente/releases/latest):

```bash
bash tests/traer_datos.sh   # los archivos del mapa, 35 MB
docker compose up           # API en http://localhost:8000/docs y página en http://localhost:8080
```

**En QGIS:** pon [`creciente.gpkg`](https://github.com/FilosofoCaucano/creciente/releases/latest/download/creciente.gpkg)
en la carpeta `qgis` y abre `qgis/creciente.qgz`. La composición para imprimir viene adentro.

Para repetir el análisis completo hacen falta GDAL y osmium-tool (los dos están en conda-forge):

```bash
pip install -e ".[analisis]"
python -m creciente todo    # o por pasos: descargar, cargar, analizar, exportar
```

## Lo que no dice

No es un pronóstico y no sirve para decidir sobre una casa o un lote: para eso están los estudios de riesgo de la
alcaldía y de la CVC. Desde 2011 se han hecho y reforzado diques. [El método](docs/metodo.md) explica las fuentes, lo
que se comprobó y cada límite que se conoce.

El código es [MIT](LICENSE). Los datos son de quienes los publican, cada uno con [su licencia](DATOS.md).
