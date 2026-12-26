-- Conecta a la gente y a los hospitales con la red de vías.
set search_path = creciente, public;

-- En OpenStreetMap hay calles sueltas que no conectan con nada. Solo sirve la red grande.
create temp table red as
with comp as (
  select component, node from pgr_connectedcomponents('select id, origen as source, destino as target, 1 as cost from creciente.via')
)
select n.id, n.geom from nodo n join comp on comp.node = n.id
where comp.component = (select component from comp group by 1 order by count(*) desc limit 1);
create index on red using gist (geom);
analyze red;

-- Cada celda sale por el cruce más cercano. A más de 2 km de una vía ya no se puede hablar de carro.
update celda c set nodo_id = r.id, metros_a_via = r.d
from (
  select c.id as celda, n.id, n.d
  from celda c cross join lateral (
    select r.id, r.geom <-> c.geom as d from red r
    where r.geom && st_expand(c.geom, 2000) order by r.geom <-> c.geom limit 1) n
) r
where r.celda = c.id and r.d <= 2000;
create index if not exists celda_nodo on celda (nodo_id);

drop table if exists llegada;
create table llegada as
select -row_number() over (order by h.codigo) as id, h.codigo, n.id as nodo
from hospital h cross join lateral (select id from red r order by r.geom <-> h.geom limit 1) n;
analyze celda;
