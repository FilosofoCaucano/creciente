// El mapa de fondo: papel, relieve callado y calles tenues, para que el azul del agua sea lo único que grite.
export const COLOR = {
  papel: '#F4EFE2', tierra: '#EFE9D9', verde: '#E0E3CB', ciudad: '#E9E0CC', rio: '#B9CBD6', via: '#FFFFFF', viaBorde: '#D8CDB4',
  tinta: '#16233F', suave: '#5D6474', azul: '#1747D6', teja: '#C9562F', oro: '#E2B23C',
  veces: ['#A9C6F5', '#6FA0EE', '#3B74E4', '#1747D6', '#0C2A86'],
  minutos: ['#DDE8C9', '#B9D69B', '#E8D08A', '#DD9A4A', '#C9562F'],
  demora: ['#F3E3B4', '#E2B23C', '#D9822B', '#C9562F'],
  sinCamino: '#6E1B2C',
};
const letra = (tamano, color = COLOR.suave) => ({ size: tamano, color });
const texto = (id, fuente, filtro, desde, { size, color }, extra = {}, pintura = {}) => ({
  id, type: 'symbol', source: 'base', 'source-layer': fuente, filter: filtro, minzoom: desde,
  layout: { 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Regular'], 'text-size': size, 'text-max-width': 8, ...extra },
  paint: { 'text-color': color, 'text-halo-color': COLOR.papel, 'text-halo-width': 1.4, ...pintura },
});
const via = (id, clases, color, ancho, desde = 5) => ({
  id, type: 'line', source: 'base', 'source-layer': 'roads', minzoom: desde, filter: ['in', ['get', 'kind'], ['literal', clases]],
  layout: { 'line-cap': 'round', 'line-join': 'round' },
  paint: { 'line-color': color, 'line-width': ['interpolate', ['exponential', 1.5], ['zoom'], ...ancho] },
});

export function estilo(raiz) {
  return {
    version: 8,
    glyphs: `${raiz}lib/glifos/{fontstack}/{range}.pbf`,
    sources: {
      base: { type: 'vector', url: `pmtiles://${raiz}datos/base.pmtiles`, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>, Protomaps' },
      creciente: { type: 'vector', url: `pmtiles://${raiz}datos/creciente.pmtiles`, attribution: 'IDEAM, DANE, WorldPop' },
      ruta: { type: 'geojson', data: { type: 'FeatureCollection', features: [] } },
    },
    layers: [
      { id: 'fondo', type: 'background', paint: { 'background-color': COLOR.rio } },
      { id: 'tierra', type: 'fill', source: 'base', 'source-layer': 'earth', paint: { 'fill-color': COLOR.tierra } },
      { id: 'cobertura', type: 'fill', source: 'base', 'source-layer': 'landcover', maxzoom: 10, filter: ['in', ['get', 'kind'], ['literal', ['forest', 'scrub', 'grassland']]], paint: { 'fill-color': COLOR.verde, 'fill-opacity': 0.55 } },
      { id: 'verde', type: 'fill', source: 'base', 'source-layer': 'landuse', filter: ['in', ['get', 'kind'], ['literal', ['national_park', 'park', 'forest', 'wood', 'nature_reserve', 'protected_area']]], paint: { 'fill-color': COLOR.verde, 'fill-opacity': 0.6 } },
      { id: 'ciudad', type: 'fill', source: 'base', 'source-layer': 'landuse', filter: ['in', ['get', 'kind'], ['literal', ['residential', 'urban_area', 'commercial', 'industrial']]], paint: { 'fill-color': COLOR.ciudad } },
      { id: 'rio', type: 'fill', source: 'base', 'source-layer': 'water', filter: ['==', ['geometry-type'], 'Polygon'], paint: { 'fill-color': COLOR.rio } },
      { id: 'quebrada', type: 'line', source: 'base', 'source-layer': 'water', filter: ['==', ['geometry-type'], 'LineString'], paint: { 'line-color': COLOR.rio, 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.5, 14, 2] } },
      { id: 'casas', type: 'fill', source: 'base', 'source-layer': 'buildings', minzoom: 14, paint: { 'fill-color': '#DED3BA' } },
      via('calle-borde', ['minor_road'], COLOR.viaBorde, [12, 0.6, 15, 6, 18, 20], 12),
      via('calle', ['minor_road'], COLOR.via, [13, 0.4, 15, 4.5, 18, 17], 13),
      via('principal-borde', ['major_road', 'highway'], COLOR.viaBorde, [7, 0.8, 12, 3.2, 15, 9, 18, 26]),
      via('principal', ['major_road', 'highway'], COLOR.via, [8, 0.3, 12, 1.8, 15, 7, 18, 23], 8),

      { id: 'gente', type: 'fill', source: 'creciente', 'source-layer': 'gente', layout: { visibility: 'none' }, paint: { 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 9, 0.95, 13, 0.6], 'fill-color': COLOR.oro } },
      { id: 'agua', type: 'fill', source: 'creciente', 'source-layer': 'agua', paint: { 'fill-color': COLOR.azul, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 8, 0.92, 14, 0.62] } },
      { id: 'consulta', type: 'fill', source: 'creciente', 'source-layer': 'agua', paint: { 'fill-color': COLOR.azul, 'fill-opacity': 0 } },
      { id: 'dentro', type: 'fill', source: 'creciente', 'source-layer': 'municipios', paint: { 'fill-opacity': 0 } },
      { id: 'cerradas', type: 'line', source: 'creciente', 'source-layer': 'vias', layout: { visibility: 'none', 'line-cap': 'round' }, paint: { 'line-color': COLOR.teja, 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.6, 12, 1.8, 16, 5] } },
      { id: 'limite', type: 'line', source: 'creciente', 'source-layer': 'municipios', paint: { 'line-color': COLOR.tinta, 'line-opacity': 0.28, 'line-width': ['interpolate', ['linear'], ['zoom'], 7, 0.5, 12, 1.2] } },
      { id: 'elegido', type: 'line', source: 'creciente', 'source-layer': 'municipios', filter: ['==', ['get', 'codigo'], ''], paint: { 'line-color': COLOR.tinta, 'line-width': 2.4 } },
      { id: 'ruta-borde', type: 'line', source: 'ruta', layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': '#FFFFFF', 'line-width': 8 } },
      { id: 'ruta-normal', type: 'line', source: 'ruta', filter: ['==', ['get', 'cual'], 'normal'], layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': '#2F6E43', 'line-width': 4.5 } },
      { id: 'ruta-agua', type: 'line', source: 'ruta', filter: ['==', ['get', 'cual'], 'agua'], layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': COLOR.teja, 'line-width': 4.5, 'line-dasharray': [0.1, 1.7] } },

      { id: 'sedes', type: 'circle', source: 'creciente', 'source-layer': 'sedes', minzoom: 9, paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 9, 2.4, 14, 6], 'circle-color': COLOR.oro, 'circle-stroke-color': COLOR.tinta, 'circle-stroke-width': 1 } },
      texto('barrio', 'places', ['==', ['get', 'kind'], 'neighbourhood'], 13, letra(11)),
      texto('calle-nombre', 'roads', ['in', ['get', 'kind'], ['literal', ['minor_road', 'major_road', 'highway']]], 14, letra(11), { 'symbol-placement': 'line' }),
      texto('rio-nombre', 'water', ['has', 'name'], 9, letra(11, '#5E7F95'), { 'symbol-placement': 'line', 'text-font': ['Noto Sans Italic'] }),
      texto('pueblo', 'places', ['==', ['get', 'kind'], 'locality'], 6,
        letra(['interpolate', ['linear'], ['zoom'], 7, ['interpolate', ['linear'], ['coalesce', ['get', 'population_rank'], 4], 4, 9, 12, 14], 13, ['interpolate', ['linear'], ['coalesce', ['get', 'population_rank'], 4], 4, 13, 12, 22]], COLOR.tinta),
        { 'text-font': ['Noto Sans Medium'], 'text-variable-anchor': ['bottom', 'top', 'left', 'right', 'center'], 'text-radial-offset': 0.95, 'text-justify': 'auto', 'symbol-sort-key': ['-', 0, ['coalesce', ['get', 'population_rank'], 0]] }),
      { id: 'hospitales', type: 'symbol', source: 'creciente', 'source-layer': 'hospitales', layout: { 'icon-image': 'cruz', 'icon-size': ['interpolate', ['linear'], ['zoom'], 7, 0.34, 12, 0.62], 'icon-allow-overlap': true, 'icon-ignore-placement': true, 'text-field': ['step', ['zoom'], '', 13, ['get', 'nombre']], 'text-font': ['Noto Sans Medium'], 'text-size': 12, 'text-offset': [0, 1.2], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 9 }, paint: { 'text-color': COLOR.tinta, 'text-halo-color': COLOR.papel, 'text-halo-width': 1.6 } },
    ],
  };
}
