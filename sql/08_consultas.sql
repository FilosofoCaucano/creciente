-- Lo que usa la API. Las preguntas viven aquí, en la base, y no regadas por el código.
set search_path = creciente, public;

-- Todo lo que se sabe de un punto (en grados): si llegó el agua, en qué municipio está y qué tan
-- lejos queda de urgencias, en un día normal y con el agua del escenario.
create or replace function consultar_punto(lon double precision, lat double precision) returns jsonb
language sql stable set search_path = creciente, public as $$
  with p as (select st_transform(st_setsrid(st_point(lon, lat), 4326), 9377) as g),
  cruce as (
    select n.id, n.geom <-> p.g as metros
    from p, lateral (select n.id, n.geom from nodo n join acceso a on a.nodo_id = n.id and a.escenario = 0
                     order by n.geom <-> p.g limit 1) n
  )
  select jsonb_build_object(
    'municipio', (select jsonb_build_object('codigo', m.codigo, 'nombre', m.nombre)
                  from municipio_pedazo z join municipio m using (codigo), p where st_intersects(z.geom, p.g) limit 1),
    'inundado_en', coalesce((select jsonb_agg(e.nombre order by e.id) from evento e, p
                    where exists (select 1 from mancha a where a.evento_id = e.id and st_intersects(a.geom, p.g))), '[]'),
    'metros_a_la_via', (select round(metros::numeric) from cruce),
    'urgencias', (select jsonb_object_agg(case a.escenario when 0 then 'normal' else 'con_agua' end, jsonb_build_object(
                    'minutos', round((a.minutos + c.metros / 66.7)::numeric, 1), 'hospital', h.nombre))
                  from cruce c join acceso a on a.nodo_id = c.id join hospital h on h.codigo = a.hospital
                  where c.metros <= 2000)
  )
$$;

-- La ruta de un punto al hospital más cercano, como GeoJSON. escenario 0 = un día normal.
create or replace function trazar_ruta(lon double precision, lat double precision, escenario_ integer)
returns jsonb language plpgsql stable set search_path = creciente, public as $$
declare
  p geometry := st_transform(st_setsrid(st_point(lon, lat), 4326), 9377);
  salida bigint; llegada_ bigint; hospital_ text; minutos_ real;
  directo geometry; ancho double precision; linea geometry; hallados double precision;
begin
  select n.id into salida from nodo n join acceso a on a.nodo_id = n.id and a.escenario = 0
  where n.geom && st_expand(p, 2000) order by n.geom <-> p limit 1;
  select l.nodo, h.nombre, a.minutos into llegada_, hospital_, minutos_
  from acceso a join hospital h on h.codigo = a.hospital join llegada l on l.codigo = h.codigo
  where a.nodo_id = salida and a.escenario = escenario_;
  if llegada_ is null then return null; end if;

  -- pgRouting carga en memoria las vías que se le den, así que primero solo van las de alrededor. Si el
  -- desvío da una vuelta más ancha, el tiempo no cuadra con el de «acceso» y se busca más lejos.
  select st_makeline(a.geom, b.geom) into directo from nodo a, nodo b where a.id = salida and b.id = llegada_;
  ancho := greatest(5000, st_length(directo) / 2);
  loop
    select st_linemerge(st_collect(v.geom order by r.seq)), sum(r.cost) into linea, hallados
    from pgr_dijkstra(format(
      'select id, origen as source, destino as target, minutos as cost,
              case when sentido = 0 then minutos else -1 end as reverse_cost
       from creciente.via v where geom && %L::geometry and (%s = 0 or not exists (
         select 1 from creciente.cerrada c where c.via_id = v.id))', st_expand(directo, ancho), escenario_),
      salida, llegada_, true) r
    join via v on v.id = r.edge;
    exit when hallados <= minutos_ + 0.05 or salida = llegada_ or ancho > 500000;
    ancho := ancho * 4;
  end loop;
  return jsonb_build_object('type', 'Feature', 'geometry', st_asgeojson(st_transform(linea, 4326), 5)::jsonb,
    'properties', jsonb_build_object('hospital', hospital_, 'minutos', round(minutos_::numeric, 1)));
end $$;

-- Tesela vectorial de una capa, hecha al vuelo.
create or replace function tesela(z integer, x integer, y integer) returns bytea
language sql stable set search_path = creciente, public as $$
  with b as (select st_tileenvelope(z, x, y) as t, st_transform(st_tileenvelope(z, x, y), 9377) as g),
  agua as (
    select r.veces, array_to_string(r.eventos, '') as eventos,
           st_asmvtgeom(st_transform(r.geom, 3857), b.t) as geom
    from recurrencia r, b where r.geom && b.g
      and st_area(r.geom) > power(156543.03 / power(2, z), 2) * 4  -- lo que no llega a dos pixeles no se ve
  ),
  sedes as (
    select s.nombre, s.rural, st_asmvtgeom(st_transform(s.geom, 3857), b.t) as geom
    from sede s, b where s.geom && b.g and z >= 9
  )
  select (select coalesce(st_asmvt(agua, 'agua'), '') from agua) || (select coalesce(st_asmvt(sedes, 'sedes'), '') from sedes)
$$;
