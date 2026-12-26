-- Los números que se publican.
set search_path = creciente, public;

drop table if exists gente, exposicion, alguna_vez, exposicion_margen, demora, hexagono cascade;

-- Una fila por celda habitada, con todo lo que se sabe de ella.
create table gente as
select c.id, c.municipio, c.habitantes, c.geom, c.nodo_id,
       coalesce((select array_agg(distinct m.evento_id order by m.evento_id) from mancha m where st_intersects(m.geom, c.geom)), '{}') as eventos,
       a.minutos + c.metros_a_via / 66.7 as normal,       -- 66,7 metros por minuto: 4 km/h a pie hasta la vía
       b.minutos + c.metros_a_via / 66.7 as con_agua
from celda c
left join acceso a on a.nodo_id = c.nodo_id and a.escenario = 0
left join acceso b on b.nodo_id = c.nodo_id and b.escenario = :escenario;
create index on gente (municipio);
create index on gente using gist (geom);

-- Qué quedaría bajo el agua en cada municipio si se repite cada evento.
create table exposicion as
with par as (select e.id as evento_id, m.codigo from evento e cross join municipio m),
tierra as (
  select r.evento_id, p.codigo, sum(st_area(st_intersection(r.geom, p.geom))) / 10000 as hectareas
  from mancha r join municipio_pedazo p on st_intersects(r.geom, p.geom) group by 1, 2
),
personas as (select e as evento_id, municipio as codigo, sum(habitantes) as habitantes from gente, unnest(eventos) e group by 1, 2),
escuelas as (
  select m.evento_id, s.municipio as codigo, count(distinct s.codigo) as sedes
  from sede s join mancha m on st_intersects(m.geom, s.geom) group by 1, 2
),
caminos as (
  select w.evento_id, p.codigo, sum(w.metros) / 1000 as km
  from via_mojada w join via v on v.id = w.via_id
  join municipio_pedazo p on st_intersects(p.geom, st_lineinterpolatepoint(v.geom, 0.5))
  where not v.puente group by 1, 2
)
select evento_id, codigo as municipio, coalesce(hectareas, 0) as hectareas, coalesce(habitantes, 0) as habitantes,
       coalesce(sedes, 0) as sedes, coalesce(km, 0) as km_vias
from par left join tierra using (evento_id, codigo) left join personas using (evento_id, codigo)
left join escuelas using (evento_id, codigo) left join caminos using (evento_id, codigo);
alter table exposicion add primary key (evento_id, municipio);

-- Tierra que se inundó al menos una vez, y al menos dos.
create table alguna_vez as
select m.codigo as municipio,
       (select coalesce(sum(st_area(st_intersection(r.geom, p.geom))), 0) / 10000
        from recurrencia r join municipio_pedazo p on st_intersects(r.geom, p.geom) where p.codigo = m.codigo) as hectareas,
       (select coalesce(sum(st_area(st_intersection(r.geom, p.geom))), 0) / 10000
        from recurrencia r join municipio_pedazo p on st_intersects(r.geom, p.geom)
        where p.codigo = m.codigo and r.veces >= 2) as repetidas,
       (select coalesce(sum(habitantes), 0) from gente g where g.municipio = m.codigo and g.eventos <> '{}') as habitantes,
       (select count(distinct s.codigo) from sede s join mancha a on st_intersects(a.geom, s.geom)
        where s.municipio = m.codigo) as sedes
from municipio m;

-- La misma cuenta si el borde del agua estuviera corrido unos metros hacia afuera o hacia adentro.
-- Va sin Buenaventura (76109): allá el satélite ve la marea y los esteros, no solo la inundación.
drop table if exists corrida;
create temp table corrida as
select k as margen, st_subdivide((st_dump(st_buffer(geom, k))).geom, 200) as geom
from (select (st_dump(st_union(geom))).geom from mancha where evento_id = :escenario) entera,
     unnest(array[-100, -50, 0, 50, 100]) k;
create index on corrida using gist (geom);
analyze corrida;

create table exposicion_margen as
with gente_mojada as (
  select margen, sum(habitantes) as habitantes from (
    select distinct a.margen, c.id, c.habitantes from celda c join corrida a on st_intersects(a.geom, c.geom)
    where c.municipio <> '76109') t group by 1
),
sedes_mojadas as (
  select a.margen, count(distinct s.codigo) as sedes from sede s join corrida a on st_intersects(a.geom, s.geom)
  where s.municipio <> '76109' group by 1
)
select * from gente_mojada join sedes_mojadas using (margen);

-- Cuánto cambia el viaje a urgencias. «sin_camino» son los que hoy llegan y con el agua no podrían.
create table demora as
select municipio, sum(habitantes) as habitantes,
       sum(habitantes) filter (where nodo_id is null or normal is null) as lejos_de_via,
       sum(normal * habitantes) / nullif(sum(habitantes) filter (where normal is not null), 0) as minutos_normal,
       coalesce(sum(habitantes) filter (where normal > 60), 0) as mas_de_una_hora,
       coalesce(sum(habitantes) filter (where normal is not null and con_agua is null), 0) as sin_camino,
       coalesce(sum(habitantes) filter (where con_agua - normal >= 5), 0) as demora_5,
       coalesce(sum(habitantes) filter (where con_agua - normal >= 15), 0) as demora_15
from gente group by municipio;
alter table demora add primary key (municipio);

-- Para el mapa: hexágonos de 600 metros de lado con gente adentro.
create table hexagono as
select row_number() over () as id, h.geom, sum(g.habitantes) as habitantes,
       sum(g.normal * g.habitantes) / nullif(sum(g.habitantes) filter (where g.normal is not null), 0) as normal,
       sum((g.con_agua - g.normal) * g.habitantes) / nullif(sum(g.habitantes) filter (where g.con_agua is not null), 0) as demora,
       coalesce(sum(g.habitantes) filter (where g.normal is not null and g.con_agua is null), 0) / sum(g.habitantes) as sin_camino
from gente g
join lateral st_hexagongrid(600, g.geom) h on st_intersects(h.geom, g.geom)
group by h.geom;
create index on hexagono using gist (geom);

-- Las vías cerradas del escenario, guardadas para no recalcularlas en cada consulta de la API.
drop table if exists cerrada;
create table cerrada as select via_id from vias_cerradas(:escenario, :margen) as via_id;
alter table cerrada add primary key (via_id);
