# Cómo se hizo, y cuánto se le puede creer

[English summary](../README.md) · Este documento es el largo: de dónde sale cada dato, qué se le hizo, qué se
comprobó y qué no se sabe.

## La pregunta

Si el agua vuelve hasta donde ya llegó, ¿qué queda debajo y quién se queda sin camino al hospital?

No es un modelo hidráulico ni un pronóstico. Se toma la huella que dejó el agua en seis temporadas de La Niña,
según las imágenes de satélite que interpretó el IDEAM, y se le pone encima el Valle del Cauca de hoy.

## Los datos

| Qué | De dónde | Fecha | Licencia |
|---|---|---|---|
| Áreas afectadas por inundación | IDEAM, servicio `Amenaza_Ambiental`, capas 6, 26, 22, 27, 23 y 24 | 1988, 2000, 2011, 2012, 2016, 2020-2022 | Datos abiertos, CC BY-SA 4.0 |
| Agua permanente | IDEAM, el mismo servicio, capa 10 (línea base) | 2001 | Datos abiertos, CC BY-SA 4.0 |
| Municipios | DANE, Marco Geoestadístico Nacional | 2024 | Datos abiertos del DANE |
| Sedes educativas | DANE (SISE), en la copia que publicó la Universidad de Manizales | consulta de 2026 | Datos abiertos del DANE |
| Contraste de sedes | Gobernación del Valle, `di8z-awq3` en datos.gov.co | consulta de 2026 | CC BY-SA 4.0 |
| Hospitales con urgencias | MinSalud, REPS; ubicados con OpenStreetMap | corte de 2022 | Datos abiertos; ODbL |
| Vías | OpenStreetMap, extracto de Geofabrik | diciembre de 2026 | ODbL |
| Población | WorldPop, celdas de 100 m | estimación para 2025 | CC BY 4.0 |

Todo se lleva a **EPSG:9377** (MAGNA-SIRGAS / Origen-Nacional), el sistema oficial de Colombia. Muchas
instalaciones de PostGIS no lo traen, así que [`01_esquema.sql`](../sql/01_esquema.sql) lo agrega. Las longitudes de
las vías se miden sobre el elipsoide, no sobre el plano.

## Los pasos

1. **Quitarle el río al agua** ([`02_territorio.sql`](../sql/02_territorio.sql)). El IDEAM dibuja toda el agua que se
   ve en la imagen. Sin restar la permanente, el lago Calima aparece «inundado» en los seis eventos.
2. **Contar cuántas veces** ([`03_recurrencia.sql`](../sql/03_recurrencia.sql)). En cuadros de 4 km se juntan los
   bordes de los seis eventos, se arman los polígonos que forman y se mira en qué años cae cada uno.
3. **Ubicar a la gente** ([`04_lugares.sql`](../sql/04_lugares.sql)). Una celda de WorldPop cuenta como inundada si su
   centro cae en el agua.
4. **Armar la red** ([`vias.py`](../creciente/vias.py), [`05_vias.sql`](../sql/05_vias.sql)). Las vías se parten en
   los cruces, con su sentido y una velocidad por tipo de vía. Sin pavimento, 20 km/h como máximo.
5. **Cerrar vías**. Una vía se cierra si entra en el agua más de 50 metros. Los puentes nunca se cierran.
6. **Buscar el hospital más cercano** ([`rutas.py`](../creciente/rutas.py)) desde cada uno de los cruces, con las vías
   abiertas y con las que cerraría el agua de 2011. Cada celda sale por el cruce más cercano, a pie hasta la vía.
   A más de 2 km de una vía ya no se cuenta.

## Los resultados y su margen

El mapa del IDEAM está a escala 1:100.000. Medio milímetro en ese papel son 50 metros en el terreno, y un barrio
queda adentro o afuera por mucho menos. Por eso cada cifra se repitió corriendo el borde.

**Tierra que se inundó en 2011, sin Buenaventura:**

| Borde del agua | Personas | Sedes educativas |
|---|--:|--:|
| 100 metros hacia adentro | 4.738 | 10 |
| 50 metros hacia adentro | 10.239 | 15 |
| **Como lo dibujó el IDEAM** | 17.480 | 30 |
| 50 metros hacia afuera | 33.620 | 40 |
| 100 metros hacia afuera | 57.986 | 50 |

**A quién se le complica llegar a urgencias con el agua de 2011:**

| Una vía se cierra si entra en el agua más de… | Sin camino | 5 minutos más, o más | 15 minutos más, o más |
|---|--:|--:|--:|
| 0 metros | 52.087 | 52.300 | 27.278 |
| 25 metros | 20.348 | 77.850 | 52.121 |
| **50 metros** | 16.974 | 71.904 | 37.856 |
| 75 metros | 10.150 | 49.285 | 11.710 |
| 100 metros | 6.940 | 36.544 | 10.268 |
| 150 metros | 2.683 | 17.908 | 188 |

La segunda tabla es la más delicada: el resultado depende de unas pocas vías clave, y según el margen cierran o no.
La página muestra 50 metros porque es el error que se le reconoce a esa escala, y dice el rango al lado.

La primera versión cerraba una vía según cuántos metros de ella estuvieran en el agua. Se descartó: con umbrales
parecidos daba entre 5.600 y 52.000 personas, porque una vía larga partida en tramos cortos nunca llegaba al mínimo.

## Lo que se comprobó

- **Dos motores de rutas.** El cálculo grande se hace con SciPy y la API usa pgRouting. En 150 cruces del Valle
  escogidos al azar, con las vías abiertas y con las cerradas, la mayor diferencia fue de una milésima de segundo.
  Las pruebas repiten la comparación en una red inventada.
- **Un tercero, de afuera.** En 60 cruces escogidos al azar entre los que quedan a más de 3 minutos, el tiempo de un día normal se comparó con
  el de OSRM, un servicio de rutas independiente. En la mitad de los casos la razón entre los dos queda en 1,02, y en 8
  de cada 10 está entre 0,77 y 1,20. Sirve para ver zonas; para un viaje puntual, el error puede ser de varios minutos.
- **Dos cálculos de lo mismo.** La demora por municipio sale de SQL y la tabla de márgenes sale de Python. Con 50
  metros tienen que dar lo mismo, y hay una prueba que lo exige.
- **Un valle de juguete.** Las pruebas corren los mismos `.sql` sobre dos municipios de 10 x 10 km donde todo se
  calcula a mano: 1.080 hectáreas, un viaje de 8 minutos que pasa a 22 y una casa que se queda sin camino.
- **Dos listas de colegios.** De 1.105 sedes que están en la lista del DANE y en la de la Gobernación, solo 615 quedan
  a menos de 500 metros en las dos. La del DANE pone todas las sedes dentro de su municipio y la otra no, así que se
  usó esa; cada sede dice si las dos listas coinciden.

## Lo que no dice

- **No dice qué se va a inundar.** Desde 2011 se han hecho y reforzado diques, y el río ha cambiado.
- **La cifra de 1988 hay que leerla con cuidado.** Tres de cada cuatro personas de ese total viven en el oriente de
  Cali, detrás del jarillón del río Cauca. La ciudad creció sobre esa tierra y la obra se ha reforzado desde entonces.
- **En Buenaventura el satélite ve la marea.** Por eso los totales del departamento la dejan por fuera.
- **Los satélites no ven todo.** Una creciente súbita de una quebrada dura horas y casi nunca queda en una imagen.
- **Faltan puertas de urgencias.** El REPS tiene más sedes con urgencias que las 69 ubicadas. Las que faltan están en
  municipios que ya tienen al menos una, casi todas en Cali. Tampoco se cuentan las de los departamentos vecinos, y
  en los bordes eso alarga algunos viajes.
- **La población es una estimación.** WorldPop reparte el censo según lo que se ve desde el satélite; en el campo se
  equivoca más.
- **Los minutos son de un carro sin trancones.** No cuentan ambulancias, derrumbes ni vías destapadas dañadas por la
  lluvia.
