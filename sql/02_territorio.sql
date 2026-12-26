-- Pasa todo al sistema oficial, repara figuras rotas y recorta el agua al marco de trabajo.
set search_path = creciente, public;

truncate municipio, mancha, agua_base cascade;  -- para poder repetir el análisis sin volver a cargar

insert into municipio
select codigo, nombre, st_area(g) / 10000, g
from (select codigo, nombre, st_multi(st_transform(st_makevalid(geom), 9377)) g from crudo_municipio) t;
create index if not exists municipio_geom on municipio using gist (geom);

insert into municipio_pedazo
select codigo, (st_dump(st_subdivide(geom, 200))).geom from municipio;
create index if not exists municipio_pedazo_geom on municipio_pedazo using gist (geom);
analyze municipio_pedazo;

create temp table marco as
select st_expand(st_extent(geom)::geometry, 12000)::geometry(Polygon, 9377) as geom
from (select st_setsrid(geom, 9377) as geom from municipio) m;

-- Hay figuras de medio millón de vértices que cruzan medio país. Primero se recortan con la caja
-- (rápido) y después se reparan y se parten en pedazos de 200 vértices, para que el índice sirva.
create temp table pedazo as
select c.evento_id, c.permanente, (st_dump(st_collectionextract(st_makevalid(
         st_clipbybox2d(st_transform(c.geom, 9377), m.geom::box2d)), 3))).geom as geom
from crudo_mancha c, marco m
where st_transform(st_envelope(c.geom), 9377) && m.geom;

insert into agua_base (permanente, geom)
select permanente, st_subdivide(geom, 200) from pedazo where evento_id is null;
create index if not exists agua_base_geom on agua_base using gist (geom);
analyze agua_base;

-- El IDEAM dibuja toda el agua que se ve en la imagen, y eso incluye ríos y embalses. Sin restarlos,
-- el lago Calima saldría «inundado» en los seis eventos.
create temp table entero as
select evento_id, st_subdivide(geom, 200) as geom from pedazo where evento_id is not null;

insert into mancha (evento_id, geom)
select e.evento_id, (st_dump(st_collectionextract(
         case when a.geom is null then e.geom else st_difference(e.geom, a.geom) end, 3))).geom
from entero e
left join lateral (
  select st_union(geom) as geom from agua_base where permanente and st_intersects(agua_base.geom, e.geom)
) a on true;
delete from mancha where st_area(geom) < 100;  -- astillas de menos de 10 x 10 metros

create index if not exists mancha_geom on mancha using gist (geom);
create index if not exists mancha_evento on mancha (evento_id);
analyze municipio; analyze mancha; analyze agua_base;
