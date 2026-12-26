-- La red de vías y cuánto de cada una queda bajo el agua en cada evento.
set search_path = creciente, public;

truncate via cascade; truncate nodo;

insert into via
select id, origen, destino, clase, nombre, puente, sentido, metros, metros / (velocidad * 1000 / 60), g
from (select *, st_transform(geom, 9377) as g from crudo_via) v,
     lateral (select st_length(st_transform(v.geom, 4326)::geography) as metros) l
where metros > 0;
create index if not exists via_geom on via using gist (geom);

insert into nodo
select distinct on (id) id, geom
from (select origen as id, st_startpoint(geom) as geom from via
      union all select destino, st_endpoint(geom) from via) n;
create index if not exists nodo_geom on nodo using gist (geom);

insert into via_mojada
select v.id, m.evento_id, sum(st_length(st_intersection(v.geom, m.geom)))
from via v join mancha m on st_intersects(m.geom, v.geom)
group by 1, 2;

-- Vías cerradas por un evento. El agua se encoge «margen» metros antes de cruzarla, para no cerrar
-- una vía que apenas roza el borde de un dibujo a escala 1:100.000. Los puentes nunca se cierran.
create or replace function vias_cerradas(evento integer, margen double precision) returns setof bigint
language sql stable as $$
  with entera as (select (st_dump(st_union(m.geom))).geom from mancha m where m.evento_id = evento),
  adentro as materialized (
    select st_subdivide((st_dump(st_buffer(e.geom, -margen))).geom, 200) as geom from entera e
  )
  select distinct v.id from adentro a join via v on st_intersects(v.geom, a.geom) where not v.puente
$$;

analyze via; analyze nodo; analyze via_mojada;
