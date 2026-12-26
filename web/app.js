import * as maplibregl from './lib/maplibre-gl.mjs';
import { COLOR, estilo } from './mapa-base.js';
import { abrirRed } from './red.js';
import { actual, cambiar, cerca, cifra, t } from './idiomas.js';

const $ = id => document.getElementById(id);
const nodo = (tipo, clase, contenido) => { const e = document.createElement(tipo); if (clase) e.className = clase; if (contenido != null) e.textContent = contenido; return e; };
const BUENAVENTURA = '76109';
const RIO = [[-76.62, 3.2], [-75.88, 4.93]]; // el valle del río Cauca, que es donde pasa casi todo
const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches, celular = matchMedia('(max-width: 800px)');

const cifras = await (await fetch('datos/cifras.json')).json();
const municipios = new Map(cifras.municipios.map(m => [m.codigo, m]));
const orden = new Intl.Collator('es');
cifras.municipios.sort((a, b) => orden.compare(a.nombre, b.nombre));
const nombre = m => m.nombre.replace(/ De /g, ' de ').replace(/ Del /g, ' del ');

const estado = { vista: 'agua', evento: '3', escenario: 1, municipio: '', punto: null };
{
  const u = new URLSearchParams(location.search);
  if (u.get('vista') === 'viaje') estado.vista = 'viaje';
  if (/^[0-6]$/.test(u.get('evento') ?? '')) estado.evento = u.get('evento');
  if (u.get('escenario') === '0') estado.escenario = 0;
  if (municipios.has(u.get('municipio'))) estado.municipio = u.get('municipio');
  const p = (u.get('punto') ?? '').split(',').map(Number);
  if (p.length === 2 && p.every(Number.isFinite) && Math.abs(p[1]) <= 90) estado.punto = p;
}
function direccion() {
  const u = new URL(location.href);
  u.search = '';
  if (actual() !== 'es') u.searchParams.set('lang', actual());
  if (estado.vista !== 'agua') u.searchParams.set('vista', estado.vista);
  if (estado.vista === 'agua' && estado.evento !== '3') u.searchParams.set('evento', estado.evento);
  if (estado.vista === 'viaje' && !estado.escenario) u.searchParams.set('escenario', '0');
  if (estado.municipio) u.searchParams.set('municipio', estado.municipio);
  if (estado.punto) u.searchParams.set('punto', estado.punto.map(x => x.toFixed(5)).join(','));
  return u.href;
}

/* ---------- cifras ---------- */

const elegidos = () => (estado.municipio ? [municipios.get(estado.municipio)] : cifras.municipios.filter(m => m.codigo !== BUENAVENTURA));
const suma = (lista, f) => lista.reduce((s, m) => s + (f(m) ?? 0), 0);
const ano = id => cifras.eventos.find(e => e.id === +id).nombre;

function dato(valor, texto) { const d = nodo('div'); d.append(nodo('dt', '', valor), nodo('dd', '', texto)); return d; }

function lista(destino, filas, formato) {
  const mayor = Math.max(...filas.map(f => f[1]), 1);
  destino.replaceChildren(...filas.map(([m, valor]) => {
    const li = nodo('li'), b = nodo('button');
    b.type = 'button';
    b.append(nodo('span', 'nombre', nombre(m)), nodo('span', 'valor', formato(valor)));
    b.style.setProperty('--largo', `${100 * valor / mayor}%`);
    b.onclick = () => elegirMunicipio(m.codigo);
    li.append(b);
    return li;
  }));
}

function pintarBarras() {
  const filas = cifras.eventos.map(e => [e, suma(elegidos(), m => m.eventos[e.id].ha)]);
  const mayor = Math.max(...filas.map(f => f[1]), 1);
  $('barras').replaceChildren(...filas.map(([e, ha]) => {
    const b = nodo('button');
    b.type = 'button';
    b.setAttribute('aria-pressed', String(estado.evento === String(e.id)));
    b.setAttribute('aria-label', `${e.nombre}: ${cifra(ha)} ha`);
    const barra = nodo('i'); barra.style.height = `${Math.max(2, 66 * ha / mayor)}px`;
    b.append(nodo('span', 'ha', ha >= 1000 ? `${cifra(ha / 1000, ha < 10000 ? 1 : 0)}k` : cifra(ha)), barra, nodo('span', 'ano', e.nombre.replace('-20', '-')));
    b.onclick = () => { estado.evento = String(e.id); pintar(); };
    return b;
  }));
  const todas = nodo('button', 'todas', t('Todas'));
  todas.type = 'button';
  todas.setAttribute('aria-pressed', String(estado.evento === '0'));
  todas.onclick = () => { estado.evento = '0'; pintar(); };
  $('barras').append(todas);
  $('nota-barras').textContent = t('Hectáreas inundadas por temporada. Elige una.') + (estado.municipio ? '' : ' ' + t('Sin contar Buenaventura, donde el satélite ve también la marea.'));
}

function pintarAgua() {
  pintarBarras();
  const uno = estado.evento !== '0', ms = elegidos(), de = m => m.eventos[estado.evento];
  $('cifras-agua').replaceChildren(...(uno ? [
    dato(cifra(suma(ms, m => de(m).ha)), t('hectáreas quedaron bajo el agua')),
    dato(cerca(suma(ms, m => de(m).gente)), t('personas viven hoy en esa tierra')),
    dato(cifra(suma(ms, m => de(m).sedes)), t('sedes educativas están ahí')),
    dato(cifra(suma(ms, m => de(m).km)), t('km de vías la cruzan, sin contar puentes')),
  ] : [
    dato(cifra(suma(ms, m => de(m).ha)), t('hectáreas se inundaron al menos una vez')),
    dato(cifra(suma(ms, m => de(m).repetidas)), t('hectáreas se inundaron dos veces o más')),
    dato(cerca(suma(ms, m => de(m).gente)), t('personas viven hoy en esa tierra')),
    dato(cifra(suma(ms, m => de(m).sedes)), t('sedes educativas están ahí')),
  ]));
  const filas = !estado.municipio ? cifras.municipios.filter(m => m.codigo !== BUENAVENTURA && de(m).gente > 0).map(m => [m, de(m).gente]).sort((a, b) => b[1] - a[1]).slice(0, 7) : [];
  $('titulo-lista').hidden = !filas.length;
  $('titulo-lista').textContent = t('Dónde vive más gente en esa tierra');
  lista($('lista-agua'), filas, cerca);
}

const complicado = f => f.sin_camino + f.demora_5;
function pintarViaje() {
  for (const b of $('escenario').children) b.setAttribute('aria-pressed', String(+b.dataset.escenario === estado.escenario));
  const ms = estado.municipio ? elegidos() : cifras.municipios;
  const gente = suma(ms, m => m.habitantes - m.lejos_de_via), minutos = suma(ms, m => m.minutos * (m.habitantes - m.lejos_de_via)) / gente;
  let filas, titulo, formato, datos, resumen;
  if (estado.escenario) {
    const n = suma(ms, complicado), s = Object.fromEntries(cifras.sensibilidad.map(f => [f.margen, complicado(f)]));
    resumen = n < 1 ? t('Con el agua de 2011, aquí nadie tardaría más en llegar.')
      : t('Con el agua de 2011 en las vías de hoy, {n} personas tardarían al menos 5 minutos más o no tendrían por dónde pasar.', { n: cerca(n) })
        + (estado.municipio ? '' : ' ' + t('Según el margen de error del mapa, pueden ser entre {a} y {b}.', { a: cerca(s[100]), b: cerca(s[25]) }));
    datos = [dato(cerca(suma(ms, m => m.demora_15)), t('personas tardarían 15 minutos más, o más')), dato(cerca(suma(ms, m => m.sin_camino)), t('personas no tendrían camino en carro'))];
    titulo = t('A quién le cambia más el viaje (personas)'); formato = cerca;
    filas = cifras.municipios.map(m => [m, complicado(m)]);
  } else {
    const n = cifra(minutos, 0);
    resumen = estado.municipio ? t('En promedio son {n} minutos.', { n }) : t('Casi todo el mundo llega rápido: el promedio es de {n} minutos. Pero hay veredas a más de una hora.', { n });
    datos = [dato(cerca(suma(ms, m => m.mas_de_una_hora)), t('personas viven a más de una hora')), dato(cerca(suma(ms, m => m.lejos_de_via)), t('personas viven a más de 2 km de una vía del mapa'))];
    titulo = t('Dónde se tarda más en promedio (minutos)'); formato = v => cifra(v, 0);
    filas = cifras.municipios.map(m => [m, m.minutos]);
  }
  $('resumen-viaje').textContent = resumen;
  $('cifras-viaje').replaceChildren(...datos);
  filas = estado.municipio ? [] : filas.filter(f => f[1] >= 1).sort((a, b) => b[1] - a[1]).slice(0, 7);
  $('titulo-viaje').hidden = !filas.length;
  $('titulo-viaje').textContent = titulo;
  lista($('lista-viaje'), filas, formato);
}

/* ---------- leyenda ---------- */

function pintarLeyenda() {
  const fila = (color, texto, clase = '') => { const d = nodo('div', 'item ' + clase); const c = nodo('i'); c.style.setProperty('--c', color); d.append(c, nodo('span', '', texto)); return d; };
  const L = [];
  if (estado.vista === 'agua') {
    if (estado.evento === '0') {
      L.push(nodo('b', '', t('Veces que se inundó')));
      COLOR.veces.forEach((c, i) => L.push(fila(c, String(i + 1))));
    } else L.push(fila(COLOR.azul, t('Se inundó en {anio}', { anio: ano(estado.evento) })));
    L.push(fila(COLOR.oro, t('Colegio en esa tierra'), 'punto'));
  } else if (estado.escenario) {
    L.push(nodo('b', '', t('Minutos de más')));
    ['1-5', '5-15', '15-30', t('Más de {n}', { n: 30 })].forEach((x, i) => L.push(fila(COLOR.demora[i], x)));
    L.push(fila(COLOR.sinCamino, t('Sin camino')), fila(COLOR.teja, t('Vía cerrada'), 'linea'));
  } else {
    L.push(nodo('b', '', t('Minutos hasta urgencias')));
    ['0-10', '10-20', '20-40', '40-60', t('Más de {n}', { n: 60 })].forEach((x, i) => L.push(fila(COLOR.minutos[i], x)));
  }
  L.push(fila('', t('Hospital con urgencias'), 'cruz'));
  $('leyenda').replaceChildren(...L);
}

/* ---------- mapa ---------- */

const raiz = new URL('.', location.href).href.split('?')[0];
let mapa = null, listo = false, marca = null, red = null;
const TEXTO_MAPA = {
  es: { 'NavigationControl.ZoomIn': 'Acercar', 'NavigationControl.ZoomOut': 'Alejar', 'AttributionControl.ToggleAttribution': 'Ver fuentes', 'Map.Title': 'Mapa' },
  en: {}, pt: { 'NavigationControl.ZoomIn': 'Aproximar', 'NavigationControl.ZoomOut': 'Afastar', 'AttributionControl.ToggleAttribution': 'Ver fontes', 'Map.Title': 'Mapa' },
};

function cruz() {
  const s = 64, c = document.createElement('canvas'); c.width = c.height = s;
  const g = c.getContext('2d');
  g.fillStyle = '#fff'; g.strokeStyle = COLOR.tinta; g.lineWidth = 5;
  g.beginPath(); g.arc(32, 32, 27, 0, 7); g.fill(); g.stroke();
  g.fillStyle = '#B3261E'; g.fillRect(26, 14, 12, 36); g.fillRect(14, 26, 36, 12);
  return g.getImageData(0, 0, s, s);
}

function abrirMapa() {
  maplibregl.addProtocol('pmtiles', new pmtiles.Protocol().tile);
  mapa = new maplibregl.Map({
    container: 'mapa', style: estilo(raiz), bounds: RIO, fitBoundsOptions: { padding: 24 }, minZoom: 6, maxZoom: 18,
    maxBounds: [[-79.4, 1.9], [-73.9, 6.2]], attributionControl: { compact: true }, dragRotate: false, pitchWithRotate: false, locale: TEXTO_MAPA[actual()],
  });
  mapa.touchZoomRotate.disableRotation();
  mapa.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
  mapa.on('style.load', () => mapa.addImage('cruz', cruz(), { pixelRatio: 2 }));
  mapa.on('load', () => {
    listo = true;
    // En un celular los créditos abiertos tapan la leyenda: quedan en el botón (i).
    if (celular.matches) document.querySelector('.maplibregl-ctrl-attrib')?.classList.remove('maplibregl-compact-show');
    pintarMapa();
    if (estado.punto) mirarPunto(estado.punto);
    else if (estado.municipio) volar();
  });
  mapa.on('click', e => mirarPunto([e.lngLat.lng, e.lngLat.lat]));
}

function pintarMapa() {
  if (!listo) return;
  const agua = estado.vista === 'agua', todas = estado.evento === '0', ver = (id, si) => mapa.setLayoutProperty(id, 'visibility', si ? 'visible' : 'none');
  const enEvento = ['in', agua ? estado.evento : String(cifras.escenario), ['get', 'eventos']];
  ver('agua', agua || estado.escenario === 1);
  mapa.setFilter('agua', agua && todas ? null : enEvento);
  mapa.setPaintProperty('agua', 'fill-color', agua && todas ? ['match', ['get', 'veces'], 1, COLOR.veces[0], 2, COLOR.veces[1], 3, COLOR.veces[2], 4, COLOR.veces[3], COLOR.veces[4]] : agua ? COLOR.azul : '#9DB7EE');
  ver('sedes', agua);
  mapa.setFilter('sedes', todas ? ['!=', ['get', 'eventos'], ''] : enEvento);
  ver('gente', !agua);
  ver('cerradas', !agua && estado.escenario === 1);
  const sinCamino = ['>=', ['get', 'sin_camino'], 0.5], demora = ['coalesce', ['get', 'demora'], 0];
  mapa.setFilter('gente', estado.escenario ? ['any', sinCamino, ['>=', demora, 1]] : ['has', 'normal']);
  mapa.setPaintProperty('gente', 'fill-color', estado.escenario
    ? ['case', sinCamino, COLOR.sinCamino, ['step', demora, COLOR.demora[0], 5, COLOR.demora[1], 15, COLOR.demora[2], 30, COLOR.demora[3]]]
    : ['step', ['get', 'normal'], COLOR.minutos[0], 10, COLOR.minutos[1], 20, COLOR.minutos[2], 40, COLOR.minutos[3], 60, COLOR.minutos[4]]);
  mapa.setFilter('elegido', ['==', ['get', 'codigo'], estado.municipio]);
}

function volar() {
  if (!listo) return;
  const c = estado.municipio && municipios.get(estado.municipio).caja;
  mapa.fitBounds(c ? [[c[0], c[1]], [c[2], c[3]]] : RIO, { padding: 28, duration: quieto ? 0 : 900 });
}

const alQuedarQuieto = () => new Promise(r => (mapa.loaded() && !mapa.isMoving() ? r() : mapa.once('idle', r)));

let turno = 0;
async function mirarPunto(punto) {
  const mio = ++turno;
  estado.punto = punto;
  $('pista').hidden = true;
  marca ??= new maplibregl.Marker({ color: COLOR.tinta });
  marca.setLngLat(punto).addTo(mapa);
  red ??= abrirRed(await (await fetch('datos/red.bin.gz')).arrayBuffer());
  const caminos = await red;
  if (mio !== turno) return;
  const { cruce, metros } = caminos.cercano(...punto);
  const normal = metros <= 2000 ? caminos.ruta(cruce, 0) : null, agua = metros <= 2000 ? caminos.ruta(cruce, 1) : null;
  if (normal) for (const r of [normal, agua]) if (r) r.minutos += metros / 66.7; // a pie hasta la vía, a 4 km/h
  const cambia = normal && (!agua || agua.minutos - normal.minutos >= 0.5 || agua.hospital.nombre !== normal.hospital.nombre);
  const linea = (r, cual) => ({ type: 'Feature', properties: { cual }, geometry: { type: 'LineString', coordinates: [punto, ...r.puntos, [r.hospital.lon, r.hospital.lat]] } });
  mapa.getSource('ruta').setData({ type: 'FeatureCollection', features: [normal && linea(normal, 'normal'), cambia && agua && linea(agua, 'agua')].filter(Boolean) });
  // Las teselas de lejos vienen simplificadas: para decir si el agua llegó hay que mirar de cerca.
  if (mapa.getZoom() < 12) mapa.jumpTo({ center: punto, zoom: 12 });
  else if (!mapa.getBounds().contains(punto)) mapa.jumpTo({ center: punto });
  await alQuedarQuieto();
  if (mio !== turno) return;
  const pixel = mapa.project(punto);
  const adentro = mapa.queryRenderedFeatures(pixel, { layers: ['consulta'] })[0]?.properties.eventos ?? '';
  const fuera = !mapa.queryRenderedFeatures(pixel, { layers: ['dentro'] }).length;
  estado.hallazgo = { adentro, normal, agua, cambia, fuera, lejos: metros > 2000 };
  pintarPunto();
  history.replaceState(null, '', direccion());
  let tapado = 0; // en un celular la ficha sube y cubre la parte de abajo del mapa
  if (celular.matches) {
    $('aqui').scrollIntoView({ block: 'nearest' });
    tapado = Math.max(0, $('mapa').getBoundingClientRect().bottom - $('panel').getBoundingClientRect().top);
  }
  if (fuera) return mapa.getSource('ruta').setData({ type: 'FeatureCollection', features: [] });
  if (!normal) return;
  const caja = new maplibregl.LngLatBounds(punto, punto);
  for (const r of [normal, cambia ? agua : null]) r?.puntos.forEach(p => caja.extend(p));
  mapa.fitBounds(caja, { padding: { top: 60, left: 50, right: 60, bottom: 50 + tapado }, maxZoom: 15, duration: quieto ? 0 : 900 });
}

function pintarPunto() {
  const h = estado.hallazgo, caja = $('aqui');
  caja.hidden = !h;
  if (!h) return;
  const anios = [...h.adentro].map(ano);
  const puntos = nodo('div', 'temporadas');
  for (const e of cifras.eventos) { const s = nodo('span', h.adentro.includes(e.id) ? 'si' : '', e.nombre.replace('-20', '-')); puntos.append(s); }
  const juntos = anios.length > 1 ? `${anios.slice(0, -1).join(', ')} ${t('y')} ${anios.at(-1)}` : anios[0];
  const viaje = (r, clave, clase) => nodo('p', clase, t(clave, { n: cifra(Math.max(1, Math.round(r.minutos))), hospital: r.hospital.nombre, municipio: r.hospital.municipio }));
  const quitar = nodo('button', 'enlace', t('Quitar el punto')), copiar = nodo('button', 'enlace', t('Copiar enlace')), pie = nodo('div', 'acciones');
  quitar.onclick = () => { estado.punto = estado.hallazgo = null; turno++; marca?.remove(); mapa.getSource('ruta').setData({ type: 'FeatureCollection', features: [] }); pintarPunto(); history.replaceState(null, '', direccion()); };
  copiar.onclick = async () => { try { await navigator.clipboard.writeText(direccion()); copiar.textContent = t('Copiado'); } catch { prompt('', direccion()); } };
  quitar.type = copiar.type = 'button';
  pie.append(copiar, quitar);
  if (h.fuera) return caja.replaceChildren(nodo('p', 'llego', t('Este punto queda fuera del Valle del Cauca.')), pie);
  caja.replaceChildren(
    nodo('p', 'llego', anios.length ? t('Aquí llegó el agua en {anios}.', { anios: juntos }) : t('Aquí no llegó el agua en ninguna de las seis temporadas.')), puntos,
    ...(h.lejos || !h.normal ? [nodo('p', '', t('Este punto queda a más de 2 km de una vía del mapa.'))] : [
      viaje(h.normal, 'Un día normal: {n} min hasta {hospital}, {municipio}.', 'normal'),
      !h.agua ? nodo('p', 'agua', t('Con el agua de 2011 no habría camino en carro.')) : h.cambia ? viaje(h.agua, 'Con el agua de 2011: {n} min hasta {hospital}, {municipio}.', 'agua') : nodo('p', '', t('Con el agua de 2011 el viaje no cambia.')),
    ]), pie);
}

/* ---------- todo junto ---------- */

function elegirMunicipio(codigo) { estado.municipio = codigo; $('municipio').value = codigo; pintar(); volar(); }

function pintar() {
  const agua = estado.vista === 'agua';
  for (const v of ['agua', 'viaje']) { $('tab-' + v).setAttribute('aria-selected', String(v === estado.vista)); $('tab-' + v).tabIndex = v === estado.vista ? 0 : -1; $('vista-' + v).hidden = v !== estado.vista; }
  agua ? pintarAgua() : pintarViaje();
  pintarLeyenda();
  pintarMapa();
  history.replaceState(null, '', direccion());
}

function traducir() {
  document.documentElement.lang = actual();
  document.querySelectorAll('[data-t]').forEach(e => { e.dataset.t ||= e.textContent.trim(); e.textContent = t(e.dataset.t); });
  document.querySelectorAll('[data-idioma]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.idioma === actual())));
  const o = [new Option(t('Todo el departamento'), ''), ...cifras.municipios.map(m => new Option(nombre(m), m.codigo))];
  $('municipio').replaceChildren(...o);
  $('municipio').value = estado.municipio;
  const borde = Object.fromEntries(cifras.borde.map(f => [f.margen, f.gente])), s = Object.fromEntries(cifras.sensibilidad.map(f => [f.margen, complicado(f)]));
  $('margen-gente').textContent = t('En la tierra que se inundó en 2011 viven hoy unas {n} personas. Si el borde estuviera corrido 50 metros, serían entre {a} y {b}.', { n: cerca(borde[0]), a: cerca(borde[-50]), b: cerca(borde[50]) });
  $('margen-vias').textContent = t('Una vía se cierra solo si entra en el agua más de 50 metros. Con ese margen, el viaje se complica para {n} personas; con 25 y con 100 metros serían {b} y {a}. El resultado depende de unas pocas vías clave.', { n: cerca(s[50]), a: cerca(s[100]), b: cerca(s[25]) });
  $('falla').textContent = t('Este navegador no pudo abrir el mapa. Las cifras de al lado sí funcionan.');
  pintar();
  pintarPunto();
}

for (const v of ['agua', 'viaje']) $('tab-' + v).onclick = () => { estado.vista = v; pintar(); };
document.querySelector('.vistas').onkeydown = e => { if (/^Arrow(Left|Right)$/.test(e.key)) { estado.vista = estado.vista === 'agua' ? 'viaje' : 'agua'; pintar(); $('tab-' + estado.vista).focus(); } };
$('escenario').onclick = e => { const b = e.target.closest('button'); if (b) { estado.escenario = +b.dataset.escenario; pintar(); } };
$('municipio').onchange = e => elegirMunicipio(e.target.value);
document.querySelectorAll('[data-idioma]').forEach(b => (b.onclick = () => { cambiar(b.dataset.idioma); traducir(); }));
$('abrir-metodo').onclick = () => $('metodo').showModal();
$('metodo').onclick = e => { if (e.target === $('metodo')) $('metodo').close(); };

traducir();
try { abrirMapa(); } catch (e) { console.error(e); $('falla').hidden = false; $('pista').hidden = true; }
globalThis.creciente = { get mapa() { return mapa; }, estado, mirarPunto }; // para las pruebas
