[![Creciente: a low-poly model of a river over the road, with the hospital on the other side](docs/cover.jpg)](https://filosofocaucano.github.io/creciente/?lang=en)

# Creciente

[![Tests](https://github.com/FilosofoCaucano/creciente/actions/workflows/pruebas.yml/badge.svg)](https://github.com/FilosofoCaucano/creciente/actions/workflows/pruebas.yml)
[![Web page](https://github.com/FilosofoCaucano/creciente/actions/workflows/pagina.yml/badge.svg)](https://github.com/FilosofoCaucano/creciente/actions/workflows/pagina.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**If the water comes back to where it has already been, what ends up under it, and who loses the road to the hospital?**

**[Open the map](https://filosofocaucano.github.io/creciente/?lang=en)** · [The story, with pictures](https://main.dvp96gnnlun1.amplifyapp.com/projects/creciente.html) · [Léelo en español](README.es.md)

> **Português:** se a água voltar até onde já chegou, o que fica embaixo e quem perde o caminho para o hospital? Um mapa do Valle del Cauca,
> na Colômbia, com seis inundações reais. **[Abrir o mapa em português](https://filosofocaucano.github.io/creciente/?lang=pt)** · [A história do projeto](https://main.dvp96gnnlun1.amplifyapp.com/projetos/creciente.html)

Creciente overlays the footprint of six La Niña flood seasons (1988 to 2022, mapped from satellite images by IDEAM,
Colombia's weather agency) on today's Valle del Cauca: its people, its schools and every road in OpenStreetMap. Then it
closes the roads that would be under water and measures again how long it takes each inhabited 100-metre cell to reach
an emergency room.

With the 2011 water on today's roads, about **89,000 people** would need at least five more minutes or would have no way
through by car. The honest range is 43,000 to 98,000, because the flood map is drawn at 1:100,000 and the result hangs
on a few key roads. The page says so next to the figure, and [the method](docs/metodo.md) shows the whole table.

[![The web map: the land the water covered in 2011, along the Cauca river](web/portada.jpg)](https://filosofocaucano.github.io/creciente/?lang=en)

Tap any point on the map to see which years the water reached it and to compare the normal route with the flooded one:

[![A point near Cartago: the usual route to Ansermanuevo is under water, so the trip goes to Cartago instead](docs/ruta.jpg)](https://filosofocaucano.github.io/creciente/?lang=en&vista=viaje&punto=-75.96500,4.73800)

<a href="docs/mapa.pdf"><img src="docs/mapa.png" width="300" align="right" alt="A3 map made in QGIS: how many times each piece of land in Valle del Cauca has flooded"></a>

There is also a printed version: an A3 map made in QGIS, ready to download as [a PDF](docs/mapa.pdf). GitHub Actions
rebuilds the map and its QGIS project with a script, so the map on paper and the map on the web always share the data.

<br clear="right">

## How it works

```mermaid
flowchart LR
  F["IDEAM, DANE, REPS,<br>OpenStreetMap, WorldPop"] --> P["Python<br>download and load"]
  P --> B[("PostGIS + pgRouting<br>EPSG:9377")]
  B --> S["SciPy<br>nearest hospital from<br>217,000 junctions"]
  S --> B
  B --> A["FastAPI<br>OGC-style features,<br>routes, vector tiles"]
  B --> T["PMTiles and a<br>1 MB route file"]
  T --> W["MapLibre page<br>no server"]
  B --> Q["GeoPackage<br>QGIS project and A3 map"]
```

| Folder | What is in it |
|---|---|
| [`sql/`](sql) | The spatial analysis, in eight numbered steps: clean-up, flood recurrence, road closures, exposure, access |
| [`creciente/`](creciente) | Python: downloads, OpenStreetMap to a routable network, shortest paths, export |
| [`api/`](api) | FastAPI over PostGIS |
| [`web/`](web) | The page, with no framework and no build step, in three languages |
| [`qgis/`](qgis) | The QGIS project and the script that builds it, with a print layout |
| [`tests/`](tests) | A toy valley where every result can be worked out by hand |

A few decisions worth a look:

- **The page has no server.** For every junction, a 1 MB file stores which junction comes next on the way to the
  hospital. The browser only follows the chain, so tracing a route is instant and hosting is free.
- **SciPy for the big run, pgRouting for the API.** Driving distance from every hospital took pgRouting over a minute;
  one multi-source Dijkstra takes under a second. The tests make both engines solve the same random network, and they
  must agree.
- **Permanent water is subtracted first.** Otherwise Lake Calima shows up as "flooded" in all six seasons.
- **Buenaventura is left out of the totals.** On the Pacific coast the satellite sees tides, not only floods.

## Run it

With Docker, using the database already analysed in the [latest release](https://github.com/FilosofoCaucano/creciente/releases/latest):

```bash
bash tests/traer_datos.sh   # map files for the page, 35 MB
docker compose up           # API on http://localhost:8000/docs, page on http://localhost:8080
curl "http://localhost:8000/punto?lon=-76.24&lat=4.085"
```

The collections follow the style of OGC API - Features, so QGIS opens them from *Layer → Add WFS / OGC API Features*
with `http://localhost:8000`.

**In QGIS:** put [`creciente.gpkg`](https://github.com/FilosofoCaucano/creciente/releases/latest/download/creciente.gpkg)
in the `qgis` folder and open `qgis/creciente.qgz`. The print layout is inside.

To repeat the whole analysis you need GDAL and osmium-tool (both on conda-forge), 1.5 GB of disk and about five
minutes after the downloads:

```bash
pip install -e ".[analisis]"
python -m creciente todo    # or one step at a time: descargar, cargar, analizar, exportar
```

Tests need an empty PostGIS and pgRouting database, because the first step wipes the schema:

```bash
CRECIENTE_PRUEBAS=postgresql://user:password@localhost/empty_db pytest
node --test "tests/*.test.mjs"
```

## What it does not say

It is not a forecast, and it is no basis for deciding about a house or a plot: for that there are the official risk
studies. Levees have been built and reinforced since 2011. Hospitals in neighbouring departments are not counted, and
driving times assume no traffic. [The method](docs/metodo.md) (in Spanish, like the code) covers sources, checks and
every known limitation.

The code is MIT. The data belongs to its publishers, each with [its own licence](DATOS.md).
