-- Esquema de Creciente. Todo queda en EPSG:9377 (MAGNA-SIRGAS / Origen-Nacional), en metros.
create extension if not exists postgis;
create extension if not exists pgrouting;

-- Muchas instalaciones de PostGIS todavía no traen el sistema oficial de Colombia.
insert into spatial_ref_sys (srid, auth_name, auth_srid, proj4text, srtext) values (
  9377, 'EPSG', 9377,
  '+proj=tmerc +lat_0=4 +lon_0=-73 +k=0.9992 +x_0=5000000 +y_0=2000000 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs',
  'PROJCS["MAGNA-SIRGAS / Origen-Nacional",GEOGCS["MAGNA-SIRGAS",DATUM["Marco_Geocentrico_Nacional_de_Referencia",SPHEROID["GRS 1980",6378137,298.257222101],TOWGS84[0,0,0,0,0,0,0]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],AUTHORITY["EPSG","4686"]],PROJECTION["Transverse_Mercator"],PARAMETER["latitude_of_origin",4],PARAMETER["central_meridian",-73],PARAMETER["scale_factor",0.9992],PARAMETER["false_easting",5000000],PARAMETER["false_northing",2000000],UNIT["metre",1],AUTHORITY["EPSG","9377"]]'
) on conflict (srid) do nothing;

drop schema if exists creciente cascade;
create schema creciente;
set search_path = creciente, public;

create table municipio (
  codigo char(5) primary key,
  nombre text not null,
  hectareas double precision not null,
  geom geometry(MultiPolygon, 9377) not null
);

-- El mismo municipio en pedazos chicos. Buenaventura tiene un borde de decenas de miles de vértices y
-- preguntarle a la figura entera por cada celda de población tarda minutos; así, segundos.
create table municipio_pedazo (
  codigo char(5) not null references municipio,
  geom geometry(Polygon, 9377) not null
);

create table evento (
  id smallint primary key,
  nombre text not null,
  desde smallint not null,
  hasta smallint not null check (hasta >= desde),
  capa_ideam smallint not null
);

-- Tierra que se inundó en cada evento, sin el agua permanente. Va en pedazos chicos para el índice.
create table mancha (
  id bigint generated always as identity primary key,
  evento_id smallint not null references evento,
  geom geometry(Polygon, 9377) not null
);

-- Línea base de 2001: lo permanente (ríos, embalses, ciénagas) y lo que se inunda cada tanto.
create table agua_base (
  id bigint generated always as identity primary key,
  permanente boolean not null,
  geom geometry(Polygon, 9377) not null
);

-- En cuántos eventos se inundó cada pedazo de tierra, y en cuáles.
create table recurrencia (
  id bigint generated always as identity primary key,
  veces smallint not null check (veces between 1 and 6),
  eventos smallint[] not null,
  geom geometry(Polygon, 9377) not null
);

create table sede (
  codigo text primary key,
  nombre text not null,
  municipio char(5) not null references municipio,
  rural boolean not null,
  oficial boolean not null,
  -- La Gobernación publica otra lista, y no siempre pone la escuela en el mismo sitio.
  -- true: las dos la ubican a menos de 500 m. false: no coinciden. null: solo está en una.
  confirmada boolean,
  geom geometry(Point, 9377) not null
);

create table hospital (
  codigo text primary key,
  nombre text not null,
  municipio char(5) not null references municipio,
  nivel smallint,
  camas integer not null,
  publico boolean not null,
  osm text not null,
  geom geometry(Point, 9377) not null
);

create table nodo (
  id bigint primary key,
  geom geometry(Point, 9377) not null
);

create table via (
  id bigint primary key,
  origen bigint not null,
  destino bigint not null,
  clase text not null,
  nombre text,
  puente boolean not null,
  sentido smallint not null check (sentido in (0, 1)),
  metros double precision not null,
  minutos double precision not null,
  geom geometry(LineString, 9377) not null
);

-- Metros de cada vía dentro del agua de cada evento.
create table via_mojada (
  via_id bigint not null references via,
  evento_id smallint not null references evento,
  metros double precision not null,
  primary key (via_id, evento_id)
);

-- Una fila por celda habitada de WorldPop (unos 100 metros de lado).
create table celda (
  id bigint primary key,
  municipio char(5) not null references municipio,
  habitantes double precision not null,  -- con «real», la suma cambia según el orden de las filas
  nodo_id bigint,
  metros_a_via real,
  geom geometry(Point, 9377) not null
);

-- Minutos desde cada nodo hasta el hospital con urgencias más cercano. evento_id 0 = vías abiertas.
create table acceso (
  escenario smallint not null,
  nodo_id bigint not null,
  minutos real not null,
  hospital text not null references hospital,
  primary key (escenario, nodo_id)
);

-- El mismo cálculo con otros márgenes de error (en metros). Ver docs/metodo.md.
create table sensibilidad (
  margen real primary key,
  sin_camino double precision not null,
  demora_5 double precision not null,
  demora_15 double precision not null
);
