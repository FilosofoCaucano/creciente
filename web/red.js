// Lee la red de vías comprimida y traza el camino al hospital sin preguntarle a ningún servidor.
// El formato lo escribe creciente/exportar.py: ahí está explicado cada pedazo.

const zigzag = v => (v >>> 1) ^ -(v & 1);

async function descomprimir(datos) {
  const b = new Uint8Array(datos);
  if (b[0] !== 0x1f || b[1] !== 0x8b) return datos; // el servidor ya lo entregó abierto
  return new Response(new Blob([datos]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

export async function abrirRed(comprimido) {
  const datos = await descomprimir(comprimido);
  const largo = new DataView(datos).getUint32(0, true);
  const cabeza = JSON.parse(new TextDecoder().decode(new Uint8Array(datos, 4, largo)));
  const bytes = new Uint8Array(datos, 4 + largo);
  const n = cabeza.cruces;
  let p = 0;
  const numero = () => {
    let v = 0, corrido = 0, b;
    do { b = bytes[p++]; v |= (b & 0x7f) << corrido; corrido += 7; } while (b & 0x80);
    return v >>> 0;
  };
  const lista = (Tipo, f) => { const a = new Tipo(n); for (let i = 0; i < n; i++) a[i] = f(numero(), i); return a; };
  const acumulada = () => { let s = 0; return lista(Int32Array, v => (s += zigzag(v))); };
  const x = acumulada(), y = acumulada();
  const escenarios = [0, 1].map(() => ({
    // -1: no hay camino. Igual a sí mismo: aquí está el hospital.
    sigue: lista(Int32Array, (v, i) => (v === 0 ? -1 : v === 1 ? i : i + zigzag(v - 2))),
    decimas: lista(Uint32Array, v => v),
    hospital: lista(Uint16Array, v => v),
  }));
  // Las formas vienen ordenadas por cruce y luego por destino: se anota dónde empieza cada una.
  const inicio = new Int32Array(2 * n).fill(-1);
  const destinos = i => [...new Set(escenarios.map(e => e.sigue[i]).filter(j => j >= 0 && j !== i))].sort((a, b) => a - b);
  for (let i = 0; i < n; i++) destinos(i).forEach((_, k) => {
    inicio[2 * i + k] = p;
    for (let q = 2 * numero(); q > 0; q--) numero();
  });

  function cercano(lon, lat) {
    const cx = lon * 1e5, cy = lat * 1e5, kx = Math.cos(lat * Math.PI / 180);
    let mejor = -1, d = Infinity;
    for (let i = 0; i < n; i++) {
      if (escenarios[0].sigue[i] < 0) continue; // calles sueltas que no llevan a ningún lado
      const dx = (x[i] - cx) * kx, dy = y[i] - cy, q = dx * dx + dy * dy;
      if (q < d) { d = q; mejor = i; }
    }
    return { cruce: mejor, metros: Math.sqrt(d) * 1.11195 };
  }

  function ruta(cruce, escenario) {
    const e = escenarios[escenario];
    if (e.sigue[cruce] < 0) return null;
    const puntos = [[x[cruce] / 1e5, y[cruce] / 1e5]];
    let i = cruce;
    while (e.sigue[i] !== i) {
      const j = e.sigue[i];
      p = inicio[2 * i + destinos(i).indexOf(j)];
      let px = x[i], py = y[i];
      for (let q = numero(); q > 0; q--) { px += zigzag(numero()); py += zigzag(numero()); puntos.push([px / 1e5, py / 1e5]); }
      puntos.push([x[j] / 1e5, y[j] / 1e5]);
      i = j;
    }
    const [nombre, municipio, lon, lat] = cabeza.hospitales[e.hospital[cruce]];
    return { puntos, minutos: e.decimas[cruce] / 10, hospital: { nombre, municipio, lon, lat } };
  }
  return { cercano, ruta, cruces: n };
}
