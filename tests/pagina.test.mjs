// node --test tests/
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { abrirRed } from '../web/red.js';
import { TEXTOS, cambiar, cerca, cifra, t } from '../web/idiomas.js';

const leer = ruta => fs.readFileSync(new URL(ruta, import.meta.url), 'utf8');
const html = leer('../web/index.html'), codigo = leer('../web/app.js');

const usados = new Set([
  ...[...html.matchAll(/<[^>]*\sdata-t[^>]*>([^<]+)</g)].map(m => m[1].trim()),
  ...[...codigo.matchAll(/\bt\('([^']+)'/g)].map(m => m[1]),
  ...[...codigo.matchAll(/viaje\([\w.]+, '([^']+)'/g)].map(m => m[1]),
]);

test('todo lo que se lee está en los tres idiomas', () => {
  assert.ok(usados.size > 50);
  assert.deepEqual([...usados].filter(k => !TEXTOS[k]?.en || !TEXTOS[k]?.pt), []);
});

test('no sobran traducciones', () => assert.deepEqual(Object.keys(TEXTOS).filter(k => !usados.has(k)), []));

test('las traducciones conservan los huecos para los números', () => {
  const huecos = s => (s.match(/\{\w+\}/g) ?? []).sort().join();
  for (const [es, { en, pt }] of Object.entries(TEXTOS)) for (const x of [en, pt]) assert.equal(huecos(x), huecos(es), x);
});

test('cada idioma escribe los números a su manera', () => {
  cambiar('en');
  assert.equal(cifra(16974), '16,974');
  assert.equal(t('En promedio son {n} minutos.', { n: 7 }), 'The average is 7 minutes.');
  cambiar('es');
  assert.equal(cifra(16974), '16.974');
  assert.equal(cerca(16974), '17.000');
  assert.equal(cerca(64), '64');
  cambiar('xx');
  assert.equal(t('y'), 'y');
});

test('la página tiene todo lo que el código busca', () => {
  const ids = [...codigo.matchAll(/\$\('([\w-]+)'\)/g)].map(m => m[1]);
  assert.deepEqual([...new Set(ids)].filter(id => !html.includes(`id="${id}"`)), []);
});

const ejemplo = fs.readFileSync(new URL('red_de_juguete.bin.gz', import.meta.url));
const respuestas = JSON.parse(leer('red_de_juguete.json'));
const abrir = b => abrirRed(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));

test('traza las mismas rutas que se calcularon en la base', async () => {
  const red = await abrir(ejemplo);
  for (const [nombre, { en, minutos }] of Object.entries(respuestas)) {
    const { cruce, metros } = red.cercano(...en);
    assert.ok(Math.abs(metros - 100) < 2, `${nombre}: ${metros} m`);
    minutos.forEach((esperado, escenario) => {
      const r = red.ruta(cruce, escenario);
      if (esperado === null) assert.equal(r, null);
      else assert.ok(Math.abs(r.minutos - esperado) < 0.11, `${nombre}: ${r.minutos}`);
    });
  }
});

test('la ruta es una línea seguida que llega al hospital', async () => {
  const red = await abrir(ejemplo), { cruce } = red.cercano(...respuestas.orilla.en);
  assert.deepEqual([0, 1].map(e => red.ruta(cruce, e).puntos.length), [4, 4]); // 1-2-8-3 y 1-4-5-3
  const final = red.ruta(cruce, 0).puntos.at(-1), { hospital } = red.ruta(cruce, 1);
  assert.deepEqual(red.ruta(cruce, 1).puntos.at(-1), final);
  assert.equal(hospital.nombre, 'Hospital de Arriba');
  assert.ok(Math.hypot(final[0] - hospital.lon, final[1] - hospital.lat) < 0.001);
});

test('las cifras publicadas cuadran entre sí', () => {
  const c = JSON.parse(leer('../web/datos/cifras.json'));
  assert.equal(c.municipios.length, 42);
  const suma = f => c.municipios.reduce((s, m) => s + f(m), 0);
  for (const e of c.eventos) assert.ok(Math.abs(suma(m => m.eventos[e.id].gente) - c.totales[e.id].gente) < 42);
  const publicada = c.sensibilidad.find(f => f.margen === c.margen); // lo que calcula Python
  for (const k of ['sin_camino', 'demora_5', 'demora_15']) assert.ok(Math.abs(suma(m => m[k]) - publicada[k]) < 42, k); // lo que calcula SQL
  for (const m of c.municipios) {
    const todas = m.eventos[0], mayor = Math.max(...c.eventos.map(e => m.eventos[e.id].ha));
    assert.ok(todas.ha >= mayor - 25 && todas.repetidas <= todas.ha, m.nombre);
  }
});
