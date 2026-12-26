// Servidor mínimo para probar la página. PMTiles pide pedazos de archivo (Range), y el de Python no sabe darlos.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };
export function servir(raiz, puerto = 0) {
  const servidor = http.createServer((pedido, r) => {
    const ruta = path.normalize(decodeURIComponent(new URL(pedido.url, 'http://x').pathname));
    let archivo = path.join(raiz, ruta);
    if (archivo.endsWith(path.sep)) archivo += 'index.html';
    if (!archivo.startsWith(path.resolve(raiz)) || !fs.existsSync(archivo)) return r.writeHead(404).end();
    const largo = fs.statSync(archivo).size, cabeza = { 'content-type': TIPOS[path.extname(archivo)] ?? 'application/octet-stream', 'accept-ranges': 'bytes' };
    const m = /^bytes=(\d+)-(\d*)$/.exec(pedido.headers.range ?? '');
    if (!m) { r.writeHead(200, { ...cabeza, 'content-length': largo }); return fs.createReadStream(archivo).pipe(r); }
    const desde = +m[1], hasta = Math.min(m[2] ? +m[2] : largo - 1, largo - 1);
    r.writeHead(206, { ...cabeza, 'content-range': `bytes ${desde}-${hasta}/${largo}`, 'content-length': hasta - desde + 1 });
    fs.createReadStream(archivo, { start: desde, end: hasta }).pipe(r);
  });
  return new Promise(ok => servidor.listen(puerto, '127.0.0.1', () => ok(servidor)));
}
if (process.argv[1]?.endsWith('servidor.mjs')) {
  const s = await servir(path.resolve(process.argv[2] ?? 'web'), +(process.argv[3] ?? 8080));
  console.log(`http://localhost:${s.address().port}/`);
}
