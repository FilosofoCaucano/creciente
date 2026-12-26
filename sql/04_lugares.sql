-- Colegios, hospitales y gente, cada uno en su municipio.
set search_path = creciente, public;

truncate sede, celda;
delete from acceso; delete from hospital;

insert into sede
select s.codigo, s.nombre, s.municipio, s.rural, s.oficial,
       st_dwithin(st_transform(s.geom, 9377), st_transform(c.geom, 9377), 500),
       st_transform(s.geom, 9377)
from crudo_sede s
left join crudo_contraste c using (codigo);
create index if not exists sede_geom on sede using gist (geom);

insert into hospital
select codigo, nombre, municipio, nivel, camas, publico, osm, st_transform(geom, 9377) from crudo_hospital;

insert into celda (id, municipio, habitantes, geom)
select distinct on (c.id) c.id, m.codigo, c.habitantes, c.g
from (select id, habitantes, st_transform(geom, 9377) as g from crudo_celda) c
join municipio_pedazo m on st_intersects(m.geom, c.g)
order by c.id, m.codigo;  -- una celda justo en el límite cae en dos municipios: se queda siempre en el mismo
create index if not exists celda_geom on celda using gist (geom);
analyze sede; analyze hospital; analyze celda;
