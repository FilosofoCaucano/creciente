-- ¿Cuántas veces se inundó cada pedazo de tierra?
-- Superponer seis capas enteras no cabe en memoria. Se hace por cuadros de 4 km: en cada uno se juntan
-- todos los bordes, se arman los polígonos que forman y se mira en qué eventos cae cada uno.
set search_path = creciente, public;

truncate recurrencia;
insert into recurrencia (veces, eventos, geom)
with cuadro as (  -- los del borde se recortan con el límite del departamento
  select st_union(st_collectionextract(st_intersection(c.geom, m.geom), 3), 0.1) as geom
  from municipio_pedazo m, st_squaregrid(4000, m.geom) c
  where st_intersects(c.geom, m.geom) group by c.i, c.j
),
agua as (  -- cada evento, unido y recortado al cuadro
  select c.geom as cuadro, m.evento_id,
         st_collectionextract(st_union(st_collectionextract(st_makevalid(st_intersection(m.geom, c.geom)), 3), 0.1), 3) as geom
  from cuadro c join mancha m on st_intersects(m.geom, c.geom)
  group by 1, 2
),
bordes as (select cuadro, st_union(st_boundary(geom), 0.1) as lineas from agua group by 1),
trozos as (select cuadro, (st_dump(st_polygonize(lineas))).geom as geom from bordes group by 1),
contado as (
  select t.geom, array_agg(a.evento_id order by a.evento_id) as eventos
  from trozos t join agua a on a.cuadro = t.cuadro and st_intersects(a.geom, st_pointonsurface(t.geom))
  where st_area(t.geom) >= 100
  group by t.geom
)
select cardinality(eventos), eventos, geom from contado;

create index if not exists recurrencia_geom on recurrencia using gist (geom);
analyze recurrencia;
